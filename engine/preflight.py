from __future__ import annotations

import asyncio
import uuid

import labrecorder_app
import lsl_support
from labrecorder import LabRecorderClient, free_bytes, recorder, space_check
from sources.smartwatch import bridge
from sources.unicorn import UnicornSource
from stimuli_player_sync import TRIGGER_LSL

SEARCH_S = 1.5
SENDING_S = 10.0


async def preflight(running: dict) -> dict:
    settings = lsl_support.load_settings()
    checks = _Checks()
    checks.lsl(settings)
    checks.markers(settings)
    checks.folder(lsl_support.recording_dir(settings))
    await checks.labrecorder(settings)
    streams = await asyncio.to_thread(lsl_support.resolve_streams, SEARCH_S) if lsl_support.LSL_AVAILABLE else []
    checks.own_markers_in(streams)
    checks.eeg_in(streams)
    checks.other_computers_in(streams)
    checks.sources_in(streams, running)
    checks.watch_without_source(running)
    checks.duplicates_in(streams)
    return {"ready": not any(entry["level"] == "error" for entry in checks.entries), "checks": checks.entries, "streams": streams}


class _Checks:

    def __init__(self):
        self.entries: list[dict] = []

    def add(self, key: str, level: str, detail: str = "", **params) -> None:
        self.entries.append({"key": key, "level": level, "detail": detail, "params": params})

    def lsl(self, settings: dict) -> None:
        status = lsl_support.status()
        if lsl_support.LSL_AVAILABLE:
            self.add("lsl", "ok", version=status["versions"]["pylsl"] or "?")
        else:
            self.add("lsl", "error", str(lsl_support.LSL_IMPORT_ERROR))
        if status["restart_needed"]:
            self.add("mode", "warn", mode=settings["mode"], active=status["active_mode"])
        else:
            self.add("mode", "ok", mode=status["active_mode"])

    def markers(self, settings: dict) -> None:
        markers = lsl_support.markers
        if not (settings["markers"] and TRIGGER_LSL):
            self.add("markers", "warn", "switched off")
        elif markers.active:
            self.add("markers", "ok", name=markers.name)
        else:
            self.add("markers", "error", str(markers.error or ""))

    def folder(self, folder) -> None:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / f".write-test-{uuid.uuid4().hex[:6]}"
            probe.write_bytes(b"")
            probe.unlink()
            self.add("folder", "ok", folder=str(folder))
            space = space_check(free_bytes(folder))
            if space:
                level, params = space
                self.add("space", level, **params)
        except OSError as exc:
            self.add("folder", "error", str(exc), folder=str(folder))

    async def labrecorder(self, settings: dict) -> None:
        client = LabRecorderClient.of(settings, timeout=1.0)
        address = f"{client.host}:{client.port}"
        reachable, error = await asyncio.to_thread(client.reachable)
        if reachable:
            self.add("labrecorder", "ok", address=address)
        else:
            app = labrecorder_app.info(settings)
            self.add("labrecorder", "error", error or "", address=address, can_start=app["can_start"], local=app["local"])
        if recorder.recording:
            self.add("recording", "warn", file=recorder.state["filename"])

    def own_markers_in(self, streams: list[dict]) -> None:
        markers = lsl_support.markers
        if markers.active:
            self.add("markers_visible", "ok" if _is_there(markers.source_id, streams) else "error", name=markers.name)

    def eeg_in(self, streams: list[dict]) -> None:
        eeg = [stream for stream in streams if stream["type"].upper() == "EEG" or UnicornSource.match(stream)]
        real = [stream for stream in eeg if not stream["source_id"].startswith("eegframework-testsignal")]
        if real:
            self.add("eeg", "ok", names=_names(real))
        elif eeg:
            self.add("eeg_test_only", "warn", "only the test signal", names=_names(eeg))
        elif lsl_support.LSL_AVAILABLE:
            self.add("eeg", "warn", "no EEG stream")

    def other_computers_in(self, streams: list[dict]) -> None:
        own = lsl_support.hostname().lower()
        foreign = sorted({f"{stream['name']} ({stream['hostname']})" for stream in streams
                          if stream["hostname"] and stream["hostname"].lower() != own})
        if foreign:
            self.add("foreign", "warn", names=", ".join(foreign))

    def sources_in(self, streams: list[dict], running: dict) -> None:
        for kind, run in running.items():
            spec = run.source.spec
            if run.outlet is not None:
                self.add("source", "ok" if _is_there(spec.source_id, streams) else "warn", source=kind, name=spec.name)
            if kind == "smartwatch" and not any(device["samples"] for device in bridge.status()):
                self.add("smartwatch_data", "warn", "no values received yet")

    def watch_without_source(self, running: dict) -> None:
        if "smartwatch" not in running and any(_is_sending(device) for device in bridge.status()):
            self.add("smartwatch_off", "warn", "a watch sends, but the source Smartwatch is not running")

    def duplicates_in(self, streams: list[dict]) -> None:
        twice = sorted({stream["name"] for stream in streams if stream.get("duplicate")})
        if twice:
            self.add("duplicates", "warn", names=", ".join(twice))


def _is_sending(device: dict) -> bool:
    silent_s = device["seconds_since_last"]
    return silent_s is not None and silent_s < SENDING_S


def _is_there(source_id: str, streams: list[dict]) -> bool:
    return any(stream["source_id"] == source_id for stream in streams)


def _names(streams: list[dict]) -> str:
    return ", ".join(stream["name"] for stream in streams)
