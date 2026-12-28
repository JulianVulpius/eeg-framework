from __future__ import annotations

import json
import os
import re
import shutil
import socket
import threading
import time
from datetime import datetime
from pathlib import Path

import access
import awake
import lsl_support

DEFAULT_PORT = 22345
SPACE_WARN_BYTES = 1024 ** 3
SPACE_ERROR_BYTES = 100 * 1024 ** 2
EEG_BYTES_PER_HOUR = 17 * 4 * 250 * 3600


class LabRecorderError(Exception):
    pass


def safe_part(value, fallback: str = "") -> str:
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value or "")).strip("._")
    return text[:60] or fallback


def make_filename(participant="", session_id=None, task="", now: datetime | None = None) -> str:
    now = now or datetime.now()
    parts = [safe_part(participant, "unknown")]
    if session_id not in (None, ""):
        parts.append(f"session{safe_part(session_id)}")
    if task:
        parts.append(safe_part(task))
    parts.append(now.strftime("%Y%m%d-%H%M%S"))
    return "_".join(parts) + ".xdf"


class LabRecorderClient:
    def __init__(self, host: str = "127.0.0.1", port: int = DEFAULT_PORT, timeout: float = 2.0):
        self.host = host
        self.port = int(port)
        self.timeout = timeout

    @classmethod
    def of(cls, settings: dict, timeout: float = 2.0) -> LabRecorderClient:
        return cls(settings["labrecorder_host"], settings["labrecorder_port"], timeout)

    def reachable(self) -> tuple[bool, str | None]:
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout):
                return True, None
        except OSError as exc:
            return False, str(exc)

    def send(self, commands: list[str], pause_after_update: float = 1.5) -> list[str]:
        replies: list[str] = []
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as conn:
                for command in commands:
                    if "\n" in command or "\r" in command:
                        raise LabRecorderError("a command must be one line")
                    conn.sendall(command.encode("utf-8") + b"\n")
                    if command == "update" and pause_after_update:
                        time.sleep(pause_after_update)
                    replies.extend(self._read_available(conn))
        except OSError as exc:
            raise LabRecorderError(
                f"LabRecorder not reachable on {self.host}:{self.port} ({exc}). "
                "Is it running with 'EnableRCS' ticked?") from exc
        return replies

    @staticmethod
    def _read_available(conn: socket.socket, wait: float = 0.15) -> list[str]:
        conn.settimeout(wait)
        chunks = []
        try:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                chunks.append(data)
        except (socket.timeout, BlockingIOError):
            pass
        except OSError:
            pass
        text = b"".join(chunks).decode("utf-8", errors="replace")
        return [line for line in re.split(r"[\r\n]+", text) if line.strip()]

    def filename_command(self, root: str, filename: str, participant="", session="", task="") -> str:
        for value in (root, filename):
            if "{" in value or "}" in value:
                raise LabRecorderError("folder and file name must not contain { or }")
        parts = [f"{{root:{root}}}", f"{{template:{filename}}}"]
        if participant:
            parts.append(f"{{participant:{safe_part(participant)}}}")
        if session:
            parts.append(f"{{session:{safe_part(session)}}}")
        if task:
            parts.append(f"{{task:{safe_part(task)}}}")
        return "filename " + " ".join(parts)


def free_bytes(folder) -> int | None:
    path = Path(folder).absolute()
    while not path.exists() and path.parent != path:
        path = path.parent
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def size_text(size: int) -> str:
    return f"{size // 1024 ** 3} GB" if size >= 1024 ** 3 else f"{size // 1024 ** 2} MB"


def space_check(free: int | None) -> tuple[str, dict] | None:
    if free is None:
        return None
    level = "ok"
    if free < SPACE_WARN_BYTES:
        level = "error" if free < SPACE_ERROR_BYTES else "warn"
    return level, {"free": size_text(free), "hours": int(free // EEG_BYTES_PER_HOUR)}


def wait_for_file(path: Path, timeout: float = 4.0, interval: float = 0.25) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return True
        time.sleep(interval)
    return path.exists()


def wait_until_complete(path: Path, timeout: float = 15.0, interval: float = 0.5) -> int | None:
    deadline = time.monotonic() + timeout
    last = -1
    stable = 0
    while time.monotonic() < deadline:
        try:
            size = path.stat().st_size
        except OSError:
            size = None
        if size is not None and size == last and size > 0:
            stable += 1
            if stable >= 2:
                return size
        else:
            stable = 0
        last = size if size is not None else -1
        time.sleep(interval)
    try:
        return path.stat().st_size
    except OSError:
        return None


def closed_in_windows(path: str) -> bool:
    if not awake.WINDOWS:
        return False
    try:
        os.rename(path, path)
    except OSError:
        return False
    return True


class RecordingController:

    def __init__(self, note: Path | None = None):
        self.note = note
        self.state: dict | None = self._noted()
        self.last: dict | None = None
        self._lock = threading.Lock()
        self._may_sleep = threading.Event()
        self._stay_awake_while_recording()

    def _noted(self) -> dict | None:
        if self.note is None:
            return None
        try:
            state = json.loads(self.note.read_text(encoding="utf-8"))
            running_s = (datetime.now() - datetime.fromisoformat(state["started_at"])).total_seconds()
        except (OSError, ValueError, KeyError, TypeError):
            return None
        if not {"filename", "path", "local"} <= state.keys():
            return None
        return {**state, "started_mono": time.monotonic() - max(running_s, 0.0)}

    def forget_if_over(self, client: LabRecorderClient) -> None:
        if self.state is None or not self.state["local"]:
            return
        started_before_this_boot = self.state["started_mono"] < 0
        if started_before_this_boot or not client.reachable()[0] or closed_in_windows(self.state["path"]):
            print(f"[LABRECORDER] the recording {self.state['filename']} is over, its file stays in the folder")
            self.forget()

    def _set(self, state: dict | None) -> None:
        self.state = state
        self._stay_awake_while_recording()
        if self.note is None:
            return
        try:
            if state is None:
                self.note.unlink(missing_ok=True)
            else:
                self.note.write_text(json.dumps(self.public(state)), encoding="utf-8")
        except OSError as exc:
            print(f"[LABRECORDER] note of the running recording not written: {exc}")

    def _stay_awake_while_recording(self) -> None:
        self._may_sleep.set()
        if self.recording:
            self._may_sleep = awake.stay_awake()

    @property
    def recording(self) -> bool:
        return self.state is not None

    def start(self, client: LabRecorderClient, root: Path, participant="", session_id=None, task="",
              file_timeout: float = 4.0) -> dict:
        with self._lock:
            return self._start(client, root, participant, session_id, task, file_timeout)

    def _start(self, client, root, participant, session_id, task, file_timeout) -> dict:
        if self.state is not None:
            raise LabRecorderError(f"a recording is already running: {self.state['filename']}")
        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
        filename = make_filename(participant, session_id, task)
        commands = ["update", "select all",
                    client.filename_command(str(root), filename, participant,
                                            "" if session_id is None else str(session_id), task),
                    "start"]
        replies = client.send(commands)
        path = root / filename
        local = client.host in access.LOOPBACK_HOSTS
        seen = wait_for_file(path, timeout=file_timeout) if local else None
        self._set({
            "filename": filename, "path": str(path), "root": str(root),
            "session_id": session_id, "participant": participant, "task": task,
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "started_mono": time.monotonic(), "file_seen": seen, "local": local, "replies": replies,
        })
        return self.public(self.state)

    def stop(self, client: LabRecorderClient, complete_timeout: float = 15.0) -> dict:
        with self._lock:
            return self._stop(client, complete_timeout)

    def _stop(self, client, complete_timeout) -> dict:
        state = self.state
        replies = client.send(["stop"])
        if state is None:
            return {"stopped": True, "known": False, "replies": replies}
        self._set(None)
        path = Path(state["path"])
        size = wait_until_complete(path, timeout=complete_timeout) if state["local"] else None
        result = {**self.public(state), "stopped": True, "known": True, "replies": replies,
                  "exists": path.exists() if state["local"] else None, "size": size,
                  "duration_s": round(time.monotonic() - state["started_mono"], 1)}
        self.last = result
        return result

    def forget(self) -> None:
        if self.state is not None:
            self.last = {**self.public(self.state), "stopped": False, "known": True, "forgotten": True}
        self._set(None)

    @staticmethod
    def public(state: dict) -> dict:
        return {k: v for k, v in state.items() if k != "started_mono"}

    def status(self) -> dict:
        state = self.public(self.state) if self.state else None
        if self.state:
            state["elapsed_s"] = round(time.monotonic() - self.state["started_mono"], 1)
            try:
                state["size"] = Path(self.state["path"]).stat().st_size
            except OSError:
                state["size"] = None
        return {"recording": self.recording, "current": state, "last": self.last}


recorder = RecordingController(lsl_support.SETTINGS_FILE.with_name("recording.json"))
