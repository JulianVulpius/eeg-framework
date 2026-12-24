import asyncio
import csv
import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import access
import lsl_support
from access import ALLOW_REMOTE as ALLOW_REMOTE_TRIGGERS, ALLOWED_ORIGINS, LOOPBACK_HOSTS  # noqa: F401
from udp_markers import udp_markers

router = APIRouter()


LOG_DIR = Path(os.environ.get("TRIGGER_LOG_DIR", Path(__file__).resolve().parent / "logs"))
TRIGGER_LSL = os.environ.get("TRIGGER_LSL", "1") != "0"

LOG_COLUMNS = [
    "engine_time_iso", "engine_wall_ns", "engine_mono_ns", "lsl_time", "client_ts_ms",
    "trigger_id", "trigger_value", "description", "session_id", "run_id", "udp_ok", "error",
]
_log_lock = threading.Lock()


def _log_path() -> Path:
    header = ",".join(LOG_COLUMNS)
    base = f"triggers_{datetime.now():%Y-%m-%d}"
    candidate, number = LOG_DIR / f"{base}.csv", 1
    while candidate.exists():
        with open(candidate, encoding="utf-8", errors="replace") as handle:
            if handle.readline().strip() == header:
                return candidate
        number += 1
        candidate = LOG_DIR / f"{base}_{number}.csv"
    return candidate


def _log_trigger(row: dict) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with _log_lock:
        path = _log_path()
        is_new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=LOG_COLUMNS)
            if is_new:
                writer.writeheader()
            writer.writerow(row)


def open_udp_markers() -> bool:
    settings = lsl_support.load_settings()
    ok = udp_markers.configure(settings["udp_markers"], settings["udp_host"], settings["udp_port"])
    print("[UDP] markers " + (f"to {udp_markers.target}" if udp_markers.enabled else "off")
          + (f" failed: {udp_markers.error}" if udp_markers.error else ""))
    return ok


def marker_result(udp_ok: bool, udp_error: str | None, lsl_time: float | None) -> tuple[bool, str | None]:
    problems = []
    if udp_markers.enabled and not udp_ok:
        problems.append(udp_error or "UDP: not sent")
    if lsl_support.markers.active and lsl_time is None:
        problems.append(f"LSL: {lsl_support.markers.error or 'not sent'}")
    return not problems, " · ".join(problems) or None


def open_marker_outlet() -> bool:
    settings = lsl_support.load_settings()
    if not (TRIGGER_LSL and settings["markers"] and lsl_support.LSL_AVAILABLE):
        lsl_support.markers.close()
        return False
    ok = lsl_support.markers.open(settings["marker_stream_name"])
    print(f"[LSL] marker stream '{settings['marker_stream_name']}' " + ("open" if ok else f"failed: {lsl_support.markers.error}"))
    return ok


def _client_host(connection):
    return connection.client.host if connection.client else None


def _is_allowed(connection) -> bool:
    return access.may_control(connection.headers.get("origin"), _client_host(connection))


def _may_view(connection) -> bool:
    return access.may_view(connection.headers.get("origin"), _client_host(connection))


@router.websocket("/ws")
async def trigger_socket(websocket: WebSocket):
    if not _is_allowed(websocket):
        await websocket.close(code=1008)
        print(f"[TRIGGER] Rejected connection from {websocket.client} origin={websocket.headers.get('origin')}")
        return

    await websocket.accept()
    if udp_markers.enabled and udp_markers.error:
        await asyncio.to_thread(open_udp_markers)
    print(f"[TRIGGER] Frontend connected. UDP target {udp_markers.target or 'off'}")
    await websocket.send_json({
        "type": "hello",
        "udp_target": udp_markers.target,
        "udp": udp_markers.status(),
        "lsl_markers": lsl_support.markers.active,
        "engine_wall_ns": str(time.time_ns()),
    })

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except ValueError:
                data = None
            if not isinstance(data, dict):
                await websocket.send_json({"type": "error", "error": "expected a JSON object"})
                continue

            msg_type = data.get("type", "trigger" if "trigger_value" in data else None)

            if msg_type == "ping":
                await websocket.send_json({
                    "type": "pong",
                    "client_ts": data.get("client_ts"),
                    "engine_wall_ns": str(time.time_ns()),
                })
                continue

            if msg_type != "trigger" or "trigger_value" not in data:
                await websocket.send_json({"type": "error", "id": data.get("id"), "error": "unknown message"})
                continue

            wall_ns = time.time_ns()
            mono_ns = time.perf_counter_ns()
            udp_ok, udp_error = udp_markers.send(data["trigger_value"])
            udp_send_us = (time.perf_counter_ns() - mono_ns) / 1000
            lsl_time = lsl_support.markers.push(data["trigger_value"])
            ok, error = marker_result(udp_ok, udp_error, lsl_time)

            log_error = None
            try:
                _log_trigger({
                    "engine_time_iso": datetime.fromtimestamp(wall_ns / 1e9).isoformat(timespec="microseconds"),
                    "engine_wall_ns": wall_ns,
                    "engine_mono_ns": mono_ns,
                    "lsl_time": "" if lsl_time is None else f"{lsl_time:.6f}",
                    "client_ts_ms": data.get("client_ts", ""),
                    "trigger_id": data.get("id", ""),
                    "trigger_value": data["trigger_value"],
                    "description": data.get("description", ""),
                    "session_id": data.get("session_id", ""),
                    "run_id": data.get("run_id", ""),
                    "udp_ok": udp_ok if udp_markers.enabled else "off",
                    "error": error or "",
                })
            except (OSError, ValueError) as exc:
                log_error = f"trigger log not written: {exc}"
                print(f"[TRIGGER LOG ERROR] {exc}")
            status = "SENT" if ok else f"FAILED ({error})"
            print(f"[TRIGGER {status}] value={data['trigger_value']} desc={data.get('description', '')}"
                  + (f" lsl={lsl_time:.4f}" if lsl_time is not None else ""))

            await websocket.send_json({
                "type": "ack",
                "id": data.get("id"),
                "ok": ok,
                "error": error,
                "engine_wall_ns": str(wall_ns),
                "udp_send_us": round(udp_send_us, 1),
                "udp": ("sent" if udp_ok else "failed") if udp_markers.enabled else "off",
                "lsl_time": lsl_time,
                "log_error": log_error,
            })
    except WebSocketDisconnect:
        print("[TRIGGER] Frontend disconnected.")


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "udp_target": udp_markers.target,
        "engine_wall_ns": time.time_ns(),
        "lsl": {"available": lsl_support.LSL_AVAILABLE, "markers": lsl_support.markers.active},
    }
