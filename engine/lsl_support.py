from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import threading
import time
from pathlib import Path

from udp_markers import env_host, env_port, udp_markers

ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = ENGINE_DIR.parent
SETTINGS_FILE = Path(os.environ.get("ENGINE_LSL_SETTINGS", ENGINE_DIR / "lsl_settings.json"))
CFG_FILE = Path(os.environ.get("ENGINE_LSL_CFG", ENGINE_DIR / "lsl_api.cfg"))
USER_CFG_FILE = Path.home() / "lsl_api" / "lsl_api.cfg"
CFG_MARKER = "; Written by the EEG framework engine"

MODES = ("local", "lab")
DEFAULT_SETTINGS = {
    "mode": "local",
    "known_peers": [],
    "markers": True,
    "marker_stream_name": "EEGFramework-Markers",
    "labrecorder_host": "127.0.0.1",
    "labrecorder_port": 22345,
    "recording_dir": "",
    "labrecorder_path": "",
    "user_cfg": False,
    "udp_markers": True,
    "udp_host": env_host(),
    "udp_port": env_port(),
}
MAX_PEERS = 50
_PEER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.\-]{0,252}$")

_settings_lock = threading.Lock()


def default_recording_dir() -> Path:
    return Path(os.environ.get("LSL_RECORDING_DIR", "") or PROJECT_DIR / "lsl_recordings")


def valid_peer(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return bool(_PEER_RE.match(value)) and ".." not in value


def clean_settings(data: dict, base: dict | None = None) -> tuple[dict, dict]:
    result = dict(DEFAULT_SETTINGS)
    result.update(base or {})
    errors: dict[str, str] = {}
    if "mode" in data:
        if data["mode"] in MODES:
            result["mode"] = data["mode"]
        else:
            errors["mode"] = "mode must be 'local' or 'lab'"
    if "known_peers" in data:
        raw = data["known_peers"]
        if isinstance(raw, str):
            raw = re.split(r"[\s,;]+", raw)
        peers, bad = [], []
        for item in raw or []:
            item = str(item).strip()
            if not item:
                continue
            if valid_peer(item):
                if item not in peers:
                    peers.append(item)
            else:
                bad.append(item)
        if bad:
            errors["known_peers"] = "not an address or host name: " + ", ".join(bad[:5])
        elif len(peers) > MAX_PEERS:
            errors["known_peers"] = f"at most {MAX_PEERS} computers"
        else:
            result["known_peers"] = peers
    for key in ("markers", "user_cfg", "udp_markers"):
        if key in data:
            result[key] = bool(data[key])
    if "marker_stream_name" in data:
        name = str(data["marker_stream_name"] or "").strip()
        if name and len(name) <= 80:
            result["marker_stream_name"] = name
        else:
            errors["marker_stream_name"] = "1-80 characters"
    for key in ("labrecorder_host", "udp_host"):
        if key in data:
            host = str(data[key] or "").strip()
            if host and valid_peer(host):
                result[key] = host
            else:
                errors[key] = "not an address or host name"
    for key in ("labrecorder_port", "udp_port"):
        if key in data:
            try:
                port = int(data[key])
                if not 1 <= port <= 65535:
                    raise ValueError
                result[key] = port
            except (TypeError, ValueError):
                errors[key] = "port 1-65535"
    if "recording_dir" in data:
        result["recording_dir"] = str(data["recording_dir"] or "").strip()
    if "labrecorder_path" in data:
        path = str(data["labrecorder_path"] or "").strip().strip('"')
        if len(path) <= 400 and "\n" not in path:
            result["labrecorder_path"] = path
        else:
            errors["labrecorder_path"] = "not a path"
    return result, errors


def load_settings() -> dict:
    with _settings_lock:
        try:
            stored = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if not isinstance(stored, dict):
                stored = {}
        except (OSError, ValueError):
            stored = {}
    settings, _errors = clean_settings(stored)
    return settings


def save_settings(settings: dict) -> None:
    with _settings_lock:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, SETTINGS_FILE)


def recording_dir(settings: dict | None = None) -> Path:
    settings = settings or load_settings()
    return Path(settings.get("recording_dir") or default_recording_dir())


def build_cfg(mode: str, peers: list[str]) -> str:
    lines = [
        f'{CFG_MARKER} (page "Geraete & Aufnahme"). Changes made here are overwritten.',
        f"; mode: {mode}",
        "",
        "[multicast]",
    ]
    if mode == "local":
        lines += ["ResolveScope = machine", "", "[lab]", "KnownPeers = {127.0.0.1}"]
    else:
        all_peers = ["127.0.0.1"] + [p for p in peers if p != "127.0.0.1"]
        lines += ["ResolveScope = site", "", "[lab]", "KnownPeers = {" + ", ".join(all_peers) + "}"]
    return "\r\n".join(lines) + "\r\n"


def write_cfg(settings: dict) -> dict:
    text = build_cfg(settings["mode"], settings.get("known_peers", []))
    result = {"cfg_file": str(CFG_FILE), "user_cfg_file": None, "user_cfg_error": None}
    CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CFG_FILE.write_bytes(text.encode("utf-8"))
    try:
        if settings.get("user_cfg"):
            USER_CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
            if USER_CFG_FILE.exists() and not _written_by_us(USER_CFG_FILE):
                USER_CFG_FILE.replace(USER_CFG_FILE.with_name(f"lsl_api.cfg.before-eeg-framework-{int(time.time())}"))
            USER_CFG_FILE.write_bytes(text.encode("utf-8"))
            result["user_cfg_file"] = str(USER_CFG_FILE)
        elif USER_CFG_FILE.exists() and _written_by_us(USER_CFG_FILE):
            USER_CFG_FILE.unlink()
    except OSError as exc:
        result["user_cfg_error"] = str(exc)
    return result


def _written_by_us(path: Path) -> bool:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.readline().startswith(CFG_MARKER)
    except OSError:
        return False


def cfg_mode(path: Path) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            if not handle.readline().startswith(CFG_MARKER):
                return None
            match = re.match(r";\s*mode:\s*(\w+)", handle.readline())
            return match.group(1) if match else None
    except OSError:
        return None


STARTUP_SETTINGS = load_settings()
STARTUP_MODE = STARTUP_SETTINGS["mode"]
CFG_EXTERNAL = bool(os.environ.get("LSLAPICFG")) and Path(os.environ["LSLAPICFG"]).resolve() != CFG_FILE.resolve()
CFG_WRITE_ERROR = None
try:
    write_cfg(STARTUP_SETTINGS)
except OSError as _exc:
    CFG_WRITE_ERROR = str(_exc)
if not CFG_EXTERNAL and CFG_WRITE_ERROR is None:
    os.environ["LSLAPICFG"] = str(CFG_FILE)

LSL_DISABLED = os.environ.get("ENGINE_LSL", "1") == "0"
pylsl = None
LSL_IMPORT_ERROR = None
if LSL_DISABLED:
    LSL_IMPORT_ERROR = "switched off (ENGINE_LSL=0)"
else:
    try:
        import pylsl  # noqa: E402
    except Exception as _exc:
        pylsl = None
        LSL_IMPORT_ERROR = f"{type(_exc).__name__}: {_exc}"
LSL_AVAILABLE = pylsl is not None


def lsl_versions() -> dict:
    if not LSL_AVAILABLE:
        return {"pylsl": None, "liblsl": None}
    library = None
    try:
        library = pylsl.library_version()
    except Exception:
        pass
    return {"pylsl": getattr(pylsl, "__version__", None), "liblsl": library}


def local_clock() -> float:
    if LSL_AVAILABLE:
        return pylsl.local_clock()
    return time.perf_counter()


def hostname() -> str:
    return socket.gethostname()


def lan_addresses() -> list[str]:
    found: list[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = info[4][0]
            if not address.startswith("127.") and address not in found:
                found.append(address)
    except OSError:
        pass
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("10.255.255.255", 1))
            address = probe.getsockname()[0]
            if not address.startswith("127.") and address not in found:
                found.insert(0, address)
        finally:
            probe.close()
    except OSError:
        pass
    return found


FORMAT_NAMES = {1: "float32", 2: "double64", 3: "string", 4: "int32", 5: "int16", 6: "int8", 7: "int64"}


def channel_labels(info) -> list[str]:
    labels: list[str] = []
    try:
        channel = info.desc().child("channels").child("channel")
        while not channel.empty() and len(labels) < 512:
            labels.append(channel.child_value("label") or "")
            channel = channel.next_sibling()
    except Exception:
        return []
    return labels


def describe(info, with_labels: bool = False) -> dict:
    fmt = info.channel_format()
    item = {
        "name": info.name(),
        "type": info.type(),
        "source_id": info.source_id(),
        "hostname": info.hostname(),
        "channel_count": info.channel_count(),
        "nominal_srate": info.nominal_srate(),
        "channel_format": FORMAT_NAMES.get(fmt, str(fmt)),
        "uid": info.uid(),
        "created_at": info.created_at(),
    }
    if with_labels:
        item["channels"] = channel_labels(info)
    return item


def resolve_streams(wait: float = 1.0) -> list[dict]:
    if not LSL_AVAILABLE:
        return []
    wait = max(0.2, min(float(wait), 5.0))
    infos = pylsl.resolve_streams(wait)
    items = [describe(info) for info in infos]
    names = {}
    for item in items:
        names.setdefault((item["name"], item["type"]), []).append(item)
    for item in items:
        item["duplicate"] = len(names[(item["name"], item["type"])]) > 1
    items.sort(key=lambda s: (s["type"] != "Markers", s["name"].lower(), s["hostname"]))
    return items


def make_outlet(spec):
    if not LSL_AVAILABLE:
        raise RuntimeError(f"LSL is not available: {LSL_IMPORT_ERROR}")
    info = pylsl.StreamInfo(spec.name, spec.type, spec.channel_count, float(spec.nominal_srate),
                            spec.channel_format, spec.source_id or f"{spec.name}-{hostname()}")
    desc = info.desc()
    if spec.manufacturer:
        desc.append_child_value("manufacturer", spec.manufacturer)
    channels = desc.append_child("channels")
    for channel in spec.channels:
        node = channels.append_child("channel")
        node.append_child_value("label", str(channel.get("label", "")))
        if channel.get("unit"):
            node.append_child_value("unit", str(channel["unit"]))
        if channel.get("type"):
            node.append_child_value("type", str(channel["type"]))
    return pylsl.StreamOutlet(info)


class MarkerOutlet:

    def __init__(self):
        self.outlet = None
        self.name = None
        self.source_id = None
        self.pushed = 0
        self.error = None
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return self.outlet is not None

    def open(self, name: str) -> bool:
        with self._lock:
            self.outlet = None
            self.error = None
            if not LSL_AVAILABLE:
                self.error = LSL_IMPORT_ERROR
                return False
            try:
                self.name = name
                self.source_id = f"eegframework-markers-{hostname()}"
                info = pylsl.StreamInfo(name, "Markers", 1, 0.0, "string", self.source_id)
                desc = info.desc()
                desc.append_child_value("manufacturer", "EEG Framework")
                desc.append_child("channels").append_child("channel").append_child_value("label", "trigger")
                self.outlet = pylsl.StreamOutlet(info)
                return True
            except Exception as exc:
                self.error = f"{type(exc).__name__}: {exc}"
                return False

    def close(self) -> None:
        with self._lock:
            self.outlet = None

    def push(self, value) -> float | None:
        outlet = self.outlet
        if outlet is None:
            return None
        try:
            timestamp = pylsl.local_clock()
            outlet.push_sample([str(value)], timestamp)
            self.pushed += 1
            return timestamp
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            return None

    def status(self) -> dict:
        return {"active": self.active, "name": self.name, "source_id": self.source_id,
                "pushed": self.pushed, "error": self.error}


markers = MarkerOutlet()


def status() -> dict:
    settings = load_settings()
    return {
        "available": LSL_AVAILABLE,
        "error": LSL_IMPORT_ERROR,
        "versions": lsl_versions(),
        "mode": settings["mode"],
        "active_mode": STARTUP_MODE,
        "restart_needed": settings["mode"] != STARTUP_MODE or (
            settings["mode"] == "lab" and settings["known_peers"] != STARTUP_SETTINGS["known_peers"]),
        "known_peers": settings["known_peers"],
        "cfg_file": str(CFG_FILE),
        "cfg_external": os.environ.get("LSLAPICFG") if CFG_EXTERNAL else None,
        "cfg_write_error": CFG_WRITE_ERROR,
        "user_cfg": settings["user_cfg"],
        "user_cfg_file": str(USER_CFG_FILE),
        "settings": settings,
        "recording_dir": str(recording_dir(settings)),
        "hostname": hostname(),
        "lan_addresses": lan_addresses(),
        "markers": markers.status(),
        "udp": udp_markers.status(),
        "local_clock": local_clock(),
    }
