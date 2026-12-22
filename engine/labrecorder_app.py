from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import lsl_support

EXE = "LabRecorder.exe" if sys.platform.startswith("win") else "LabRecorder"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
CONFIG_MARKER = "; Written by the EEG framework engine (iteration 29)"
BUNDLED = (lambda: lsl_support.PROJECT_DIR / "tools" / "LabRecorder", lambda: lsl_support.PROJECT_DIR / "LabRecorder")


def candidates(settings: dict | None = None) -> list[Path]:
    settings = settings or lsl_support.load_settings()
    places: list[Path] = []
    for value in (settings.get("labrecorder_path") or "", os.environ.get("ENGINE_LABRECORDER", ""),
                  os.environ.get("LABRECORDER_EXE", "")):
        if value:
            path = Path(value)
            places.append(path / EXE if path.suffix.lower() != ".exe" and not path.name == EXE else path)
    for bundled in BUNDLED:
        places += [bundled() / EXE, bundled() / "LabRecorder" / EXE]
    if sys.platform.startswith("win"):
        for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                     os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs") if os.environ.get("LOCALAPPDATA") else ""):
            if base:
                places += [Path(base) / "LabRecorder" / EXE, Path(base) / "LabRecorder" / "LabRecorder" / EXE]
        home = Path.home()
        for folder in (home / "Desktop", home / "Downloads", home / "Documents"):
            places += [folder / "LabRecorder" / EXE, folder / "LabRecorder" / "LabRecorder" / EXE]
    return places


def find(settings: dict | None = None) -> Path | None:
    for place in candidates(settings):
        try:
            if place.is_file():
                return place
        except OSError:
            continue
    for bundled in BUNDLED:
        if bundled().is_dir():
            for found in sorted(bundled().glob(f"*/{EXE}")):
                return found
    return None


def config_file() -> Path:
    return lsl_support.SETTINGS_FILE.parent / "labrecorder.cfg"


def build_config(settings: dict) -> str:
    root = str(lsl_support.recording_dir(settings)).replace("\\", "/")
    return "\n".join([
        CONFIG_MARKER,
        "; LabRecorder reads this file when the EEG framework starts it (page 'Geraete & Aufnahme').",
        "; Changes made here are overwritten - change the settings of the EEG framework instead.",
        "",
        f'StudyRoot="{root}"',
        "RCSEnabled=1",
        f"RCSPort={int(settings['labrecorder_port'])}",
        "",
    ])


def write_config(settings: dict) -> Path:
    path = config_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    lsl_support.recording_dir(settings).mkdir(parents=True, exist_ok=True)
    path.write_text(build_config(settings), encoding="utf-8")
    return path


def can_start(settings: dict | None = None) -> bool:
    settings = settings or lsl_support.load_settings()
    return settings.get("labrecorder_host") in LOCAL_HOSTS and find(settings) is not None


def info(settings: dict | None = None) -> dict:
    settings = settings or lsl_support.load_settings()
    app = find(settings)
    return {"app": str(app) if app else None, "can_start": bool(app) and settings.get("labrecorder_host") in LOCAL_HOSTS,
            "local": settings.get("labrecorder_host") in LOCAL_HOSTS}


def start(client, settings: dict | None = None, wait_s: float = 12.0, popen=subprocess.Popen, sleep=time.sleep) -> dict:
    settings = settings or lsl_support.load_settings()
    reachable, _error = client.reachable()
    if reachable:
        return {"started": False, "already": True, "reachable": True, "app": None}
    if settings.get("labrecorder_host") not in LOCAL_HOSTS:
        raise RuntimeError("LabRecorder runs on another computer - start it there")
    app = find(settings)
    if app is None:
        raise RuntimeError("LabRecorder was not found on this computer")
    cfg = write_config(settings)
    flags = 0
    if sys.platform.startswith("win"):
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x08) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
    popen([str(app), "-c", str(cfg)], cwd=str(app.parent), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    until = time.monotonic() + wait_s
    while time.monotonic() < until:
        reachable, _error = client.reachable()
        if reachable:
            return {"started": True, "already": False, "reachable": True, "app": str(app)}
        sleep(0.4)
    return {"started": True, "already": False, "reachable": False, "app": str(app)}
