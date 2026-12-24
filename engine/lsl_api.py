from __future__ import annotations

import asyncio
import copy
import json
import uuid

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect

import labrecorder_app
import lsl_support
from labrecorder import LabRecorderClient, LabRecorderError, free_bytes, recorder, space_check
from live import hub
from sources import LOAD_ERRORS, REGISTRY, SourceError
from sources.manager import SourceManager
from sources.smartwatch import PING_INTERVAL_S, bridge, now_ms, parse_items
from sources.unicorn import UnicornSource
from stimuli_player_sync import TRIGGER_LSL, _is_allowed, _may_view, open_marker_outlet, open_udp_markers

router = APIRouter()
manager = SourceManager(hub)


def require_control(request: Request) -> None:
    if not _is_allowed(request):
        raise HTTPException(status_code=403, detail="only the EEG framework frontend on this computer")


def require_view(request: Request) -> bool:
    if not _may_view(request):
        raise HTTPException(status_code=403, detail="only the EEG framework frontend on this computer "
                                                    "(status pages: also in the lab network, start.bat lan)")
    return _is_allowed(request)


def without_secrets(items: list[dict]) -> list[dict]:
    items = copy.deepcopy(items)
    for item in items:
        pairing = ((item.get("status") or {}).get("info") or {}).get("pairing")
        if isinstance(pairing, dict) and pairing.get("code"):
            pairing["code"] = None
    return items


async def body_of(request: Request) -> dict:
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def lab_client(settings: dict | None = None, timeout: float = 2.0) -> LabRecorderClient:
    settings = settings or lsl_support.load_settings()
    return LabRecorderClient(settings["labrecorder_host"], settings["labrecorder_port"], timeout=timeout)


async def startup() -> None:
    open_marker_outlet()
    await asyncio.to_thread(open_udp_markers)
    if LOAD_ERRORS:
        print(f"[SOURCES] not loaded: {LOAD_ERRORS}")
    print(f"[SOURCES] available: {', '.join(sorted(REGISTRY)) or '-'}"
          f" | LSL {'on (' + lsl_support.STARTUP_MODE + ')' if lsl_support.LSL_AVAILABLE else 'off: ' + str(lsl_support.LSL_IMPORT_ERROR)}")


async def shutdown() -> None:
    await manager.stop_all()
    lsl_support.markers.close()


@router.get("/lsl/status")
async def lsl_status(request: Request):
    control = require_view(request)
    settings = lsl_support.load_settings()
    client = lab_client(settings, timeout=0.5)
    reachable, error = await asyncio.to_thread(client.reachable)
    return {
        **lsl_support.status(),
        "labrecorder": {"host": client.host, "port": client.port, "reachable": reachable, "error": error,
                        **labrecorder_app.info(settings)},
        "recording": recorder.status(),
        "trigger_lsl": TRIGGER_LSL,
        "control": control,
    }


@router.get("/lsl/streams")
async def lsl_streams(request: Request, wait: float = 1.0):
    require_view(request)
    if not lsl_support.LSL_AVAILABLE:
        return {"available": False, "error": lsl_support.LSL_IMPORT_ERROR, "streams": []}
    streams = await asyncio.to_thread(lsl_support.resolve_streams, wait)
    return {"available": True, "streams": streams}


@router.put("/lsl/settings")
async def lsl_settings(request: Request):
    require_control(request)
    data = await body_of(request)
    before = lsl_support.load_settings()
    settings, errors = lsl_support.clean_settings(data, before)
    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    lsl_support.save_settings(settings)
    written = lsl_support.write_cfg(settings)
    if (settings["markers"], settings["marker_stream_name"]) != (before["markers"], before["marker_stream_name"]):
        open_marker_outlet()
    if any(settings[key] != before[key] for key in ("udp_markers", "udp_host", "udp_port")):
        await asyncio.to_thread(open_udp_markers)
    return {**lsl_support.status(), "written": written}


def _check(checks: list, key: str, level: str, detail: str = "", **params) -> None:
    checks.append({"key": key, "level": level, "detail": detail, "params": params})


async def preflight() -> dict:
    checks: list[dict] = []
    settings = lsl_support.load_settings()
    status = lsl_support.status()
    if not lsl_support.LSL_AVAILABLE:
        _check(checks, "lsl", "error", str(lsl_support.LSL_IMPORT_ERROR))
    else:
        _check(checks, "lsl", "ok", "", version=status["versions"]["pylsl"] or "?")
    if status["restart_needed"]:
        _check(checks, "mode", "warn", "", mode=settings["mode"], active=status["active_mode"])
    else:
        _check(checks, "mode", "ok", "", mode=status["active_mode"])

    if not (settings["markers"] and TRIGGER_LSL):
        _check(checks, "markers", "warn", "switched off")
    elif lsl_support.markers.active:
        _check(checks, "markers", "ok", "", name=lsl_support.markers.name)
    else:
        _check(checks, "markers", "error", str(lsl_support.markers.error or ""))

    folder = lsl_support.recording_dir(settings)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / f".write-test-{uuid.uuid4().hex[:6]}"
        probe.write_bytes(b"")
        probe.unlink()
        _check(checks, "folder", "ok", "", folder=str(folder))
        space = space_check(free_bytes(folder))
        if space:
            _check(checks, "space", space[0], "", **space[1])
    except OSError as exc:
        _check(checks, "folder", "error", str(exc), folder=str(folder))

    client = lab_client(settings, timeout=1.0)
    reachable, error = await asyncio.to_thread(client.reachable)
    if reachable:
        _check(checks, "labrecorder", "ok", "", address=f"{client.host}:{client.port}")
    else:
        app = labrecorder_app.info(settings)
        _check(checks, "labrecorder", "error", error or "", address=f"{client.host}:{client.port}",
               can_start=app["can_start"], local=app["local"])
    if recorder.recording:
        _check(checks, "recording", "warn", "", file=recorder.state["filename"])

    streams = await asyncio.to_thread(lsl_support.resolve_streams, 1.5) if lsl_support.LSL_AVAILABLE else []
    if lsl_support.markers.active:
        visible = any(s["source_id"] == lsl_support.markers.source_id for s in streams)
        _check(checks, "markers_visible", "ok" if visible else "error", "", name=lsl_support.markers.name)
    eeg = [s for s in streams if s["type"].upper() == "EEG" or UnicornSource.match(s)]
    real_eeg = [s for s in eeg if not s["source_id"].startswith("eegframework-testsignal")]
    if real_eeg:
        _check(checks, "eeg", "ok", "", names=", ".join(s["name"] for s in real_eeg))
    elif eeg:
        _check(checks, "eeg_test_only", "warn", "only the test signal", names=", ".join(s["name"] for s in eeg))
    elif lsl_support.LSL_AVAILABLE:
        _check(checks, "eeg", "warn", "no EEG stream")
    foreign = sorted({f"{s['name']} ({s['hostname']})" for s in streams
                      if s["hostname"] and s["hostname"].lower() != lsl_support.hostname().lower()})
    if foreign:
        _check(checks, "foreign", "warn", "", names=", ".join(foreign))
    for kind, run in manager.running.items():
        if run.outlet is not None:
            visible = any(s["source_id"] == run.source.spec.source_id for s in streams)
            _check(checks, "source", "ok" if visible else "warn", "", source=kind, name=run.source.spec.name)
        if kind == "smartwatch" and not [c for c in bridge.status() if c["samples"]]:
            _check(checks, "smartwatch_data", "warn", "no values received yet")
    duplicates = sorted({s["name"] for s in streams if s.get("duplicate")})
    if duplicates:
        _check(checks, "duplicates", "warn", "", names=", ".join(duplicates))
    return {"ready": not any(c["level"] == "error" for c in checks), "checks": checks, "streams": streams}


@router.post("/lsl/preflight")
async def lsl_preflight(request: Request):
    require_control(request)
    return await preflight()


@router.post("/lsl/recording/start")
async def recording_start(request: Request):
    require_control(request)
    data = await body_of(request)
    settings = lsl_support.load_settings()
    session_id = data.get("session_id")
    try:
        result = await asyncio.to_thread(
            recorder.start, lab_client(settings), lsl_support.recording_dir(settings),
            str(data.get("participant") or ""), session_id, str(data.get("task") or ""))
    except LabRecorderError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"recording folder: {exc}")
    print(f"[LABRECORDER] started {result['filename']} (file seen: {result['file_seen']})")
    return result


@router.post("/lsl/recording/stop")
async def recording_stop(request: Request):
    require_control(request)
    try:
        result = await asyncio.to_thread(recorder.stop, lab_client())
    except LabRecorderError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    print(f"[LABRECORDER] stopped {result.get('filename', '(not started by the engine)')} size={result.get('size')}")
    return result


@router.post("/lsl/labrecorder/start")
async def labrecorder_start(request: Request):
    require_control(request)
    settings = lsl_support.load_settings()
    try:
        result = await asyncio.to_thread(labrecorder_app.start, lab_client(settings, timeout=0.8), settings)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"LabRecorder could not be started: {exc}")
    print(f"[LABRECORDER] start requested: {result}")
    return result


@router.post("/lsl/recording/forget")
async def recording_forget(request: Request):
    require_control(request)
    recorder.forget()
    return recorder.status()


def _source_class(kind: str):
    cls = REGISTRY.get(kind.split(":", 1)[0])
    if cls is None:
        raise HTTPException(status_code=404, detail=f"unknown source '{kind}'")
    return cls


@router.get("/sources")
async def sources_list(request: Request):
    control = require_view(request)
    items = manager.list()
    return {"sources": items if control else without_secrets(items), "load_errors": LOAD_ERRORS,
            "lsl_available": lsl_support.LSL_AVAILABLE, "control": control}


@router.get("/sources/{kind}/discover")
async def sources_discover(kind: str, request: Request):
    require_control(request)
    cls = _source_class(kind)
    try:
        if hasattr(cls, "discover_async"):
            items = await cls.discover_async()
        else:
            items = await asyncio.to_thread(cls.discover)
    except SourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}")
    return {"kind": kind, "items": items}


@router.post("/sources/{kind}/start")
async def sources_start(kind: str, request: Request):
    require_control(request)
    _source_class(kind)
    data = await body_of(request)
    try:
        result = await manager.start(kind, data.get("config") or {})
    except SourceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}")
    print(f"[SOURCE {kind}] started")
    return result


@router.post("/sources/{kind}/stop")
async def sources_stop(kind: str, request: Request):
    require_control(request)
    _source_class(kind)
    try:
        result = await manager.stop(kind)
    except SourceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    print(f"[SOURCE {kind}] stopped")
    return result


@router.post("/sources/smartwatch/pairing")
async def smartwatch_pairing(request: Request):
    require_control(request)
    if not bridge.active or not bridge.pairing_required:
        raise HTTPException(status_code=409, detail="the smartwatch bridge is not running with a pairing code")
    bridge.set_pairing(True)
    print("[BRIDGE] new pairing code generated")
    return bridge.pairing_status()


live_clients: set[WebSocket] = set()
_live_task: asyncio.Task | None = None


async def _live_loop() -> None:
    version = -1
    while live_clients:
        await asyncio.sleep(0.1)
        message: dict = {"type": "data", "streams": hub.drain_all()}
        if hub.version != version:
            version = hub.version
            message["meta"] = hub.meta()
        if not message["streams"] and "meta" not in message:
            continue
        for client in list(live_clients):
            try:
                await client.send_json(message)
            except Exception:
                live_clients.discard(client)


@router.websocket("/ws/live")
async def live_socket(websocket: WebSocket):
    global _live_task
    if not _may_view(websocket):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    await websocket.send_json({"type": "data", "streams": {}, "meta": hub.meta()})
    live_clients.add(websocket)
    if _live_task is None or _live_task.done():
        _live_task = asyncio.create_task(_live_loop(), name="live-broadcast")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        live_clients.discard(websocket)


async def _ping_loop(websocket: WebSocket) -> None:
    while True:
        await asyncio.sleep(PING_INTERVAL_S)
        await websocket.send_json({"type": "ping", "t0": now_ms()})


async def _relay_to_heartrate_page(msg: dict) -> None:
    from poc_heartrate import manager as heartrate_hub
    if not heartrate_hub.active_connections:
        return
    lsl_type = bridge.source.config["lsl_type"] if bridge.source is not None else "HeartRate"
    for values, device_ms in parse_items(msg):
        if len(values) != 1:
            continue
        payload = {"bpm": values[0]} if lsl_type == "HeartRate" else {"kind": lsl_type.upper(), "value": values[0]}
        payload["source"] = "bridge"
        if device_ms is not None:
            payload["timestamp"] = device_ms / 1000.0
        await heartrate_hub.broadcast(json.dumps(payload))


@router.websocket("/ws/biomarker")
async def biomarker_socket(websocket: WebSocket):
    await websocket.accept()
    conn = bridge.connect(websocket.client.host if websocket.client else "")
    print(f"[BRIDGE] device connected from {conn.address}")
    await websocket.send_json({"type": "welcome", "bridge_active": bridge.active, "engine_ms": now_ms(),
                               "pairing_required": bridge.pairing_required, "paired": False})
    pinger = asyncio.create_task(_ping_loop(websocket))
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except ValueError:
                msg = None
            if not isinstance(msg, dict):
                await websocket.send_json({"type": "error", "error": "expected a JSON object"})
                continue
            replies, _accepted = bridge.handle(conn, msg)
            for reply in replies:
                await websocket.send_json(reply)
            if msg.get("type") in ("sample", "samples", None) and (conn.paired or not bridge.pairing_required):
                await _relay_to_heartrate_page(msg)
    except WebSocketDisconnect:
        pass
    finally:
        pinger.cancel()
        bridge.disconnect(conn)
        print(f"[BRIDGE] device {conn.device or conn.address} disconnected")
