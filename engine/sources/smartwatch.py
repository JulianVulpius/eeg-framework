from __future__ import annotations

import asyncio
import collections
import hmac
import itertools
import math
import secrets
import socket
import time

import lsl_support

from .base import BiomarkerSource, SourceError, StreamSpec

PING_INTERVAL_S = 5.0
KEEP_CLOCK_S = 600.0
NO_CLOCK_S = 86_400.0
MAX_ROUND_TRIP_MS = 10000
SECONDS_BELOW = 1e11
MAX_WRONG_CODES = 5
CLOCK_JUMP_MS = 20.0
PULSE = "HR"
PAIRING_TEXT = 'pairing required: send {"type": "hello", "code": ...} with the code shown on the recording laptop'

STARTED_AT = time.time() - time.perf_counter()


def now_ms() -> float:
    return (STARTED_AT + time.perf_counter()) * 1000.0


def to_ms(raw) -> float | None:
    if raw is None or raw == "" or isinstance(raw, bool):
        return None
    try:
        number = float(raw)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or number <= 0:
        return None
    return number if number > SECONDS_BELOW else number * 1000.0


def _problem(text: str, code: str = "") -> dict:
    return {"type": "error", "code": code, "error": text} if code else {"type": "error", "error": text}


class ClockSync:

    def __init__(self, keep: int = 8):
        self.measurements: collections.deque = collections.deque(maxlen=keep)

    def add(self, t0: float, t1: float, t2: float) -> bool:
        rtt = t2 - t0
        if not 0 <= rtt <= MAX_ROUND_TRIP_MS:
            return False
        offset = t1 - (t0 + t2) / 2.0
        if self._clock_jumped(rtt, offset):
            self.measurements.clear()
        self.measurements.append((rtt, offset))
        return True

    def _clock_jumped(self, rtt: float, offset: float) -> bool:
        if not self.synced:
            return False
        uncertainty = (rtt + self.rtt_ms) / 2.0
        return abs(offset - self.offset_ms) > uncertainty + CLOCK_JUMP_MS

    @property
    def synced(self) -> bool:
        return bool(self.measurements)

    def best(self) -> tuple[float, float] | None:
        return min(self.measurements) if self.measurements else None

    @property
    def offset_ms(self) -> float | None:
        best = self.best()
        return best[1] if best else None

    @property
    def rtt_ms(self) -> float | None:
        best = self.best()
        return best[0] if best else None

    def to_engine_ms(self, device_ms: float) -> float:
        return device_ms - (self.offset_ms or 0.0)


def parse_items(msg: dict) -> list[tuple[list, float | None]]:
    items = msg.get("items") if msg.get("type") == "samples" else [msg]
    result = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        values = item.get("values")
        if values is None:
            for key in ("value", "bpm", "heart_rate", "hr"):
                if item.get(key) is not None:
                    values = [item[key]]
                    break
        if not isinstance(values, (list, tuple)) or not values:
            continue
        device = None
        for key in ("ts", "timestamp", "time"):
            if item.get(key) is not None:
                device = to_ms(item[key])
                break
        result.append((list(values), device))
    return result


connection_numbers = itertools.count(1)


class WatchConnection:

    def __init__(self, address: str = "", legacy: bool = False):
        self.id = next(connection_numbers)
        self.address = address
        self.legacy = legacy
        self.device = ""
        self.connected_at = time.time()
        self.last_seen: float | None = None
        self.samples = 0
        self.rejected = 0
        self.clock = ClockSync()
        self.timing = "arrival"
        self.paired = False

    def lsl_time(self, device_ms: float | None, arrival_ms: float, arrival_lsl: float) -> float | None:
        if device_ms is not None and self.clock.synced:
            engine_ms = self.clock.to_engine_ms(device_ms)
            age_s = (arrival_ms - engine_ms) / 1000.0
            if -0.5 <= age_s <= KEEP_CLOCK_S:
                self.timing = "device"
                return arrival_lsl - max(age_s, 0.0)
            if KEEP_CLOCK_S < age_s < NO_CLOCK_S:
                return None
        self.timing = "arrival"
        delay = (self.clock.rtt_ms or 0.0) / 2000.0
        return arrival_lsl - delay

    def status(self) -> dict:
        return {
            "id": self.id, "address": self.address, "device": self.device, "legacy": self.legacy,
            "connected_s": round(time.time() - self.connected_at),
            "seconds_since_last": round(time.time() - self.last_seen, 1) if self.last_seen else None,
            "samples": self.samples, "rejected": self.rejected, "timing": self.timing,
            "offset_ms": round(self.clock.offset_ms, 1) if self.clock.synced else None,
            "rtt_ms": round(self.clock.rtt_ms, 1) if self.clock.synced else None,
            "paired": self.paired,
        }


class WatchBridge:

    def __init__(self):
        self.connections: dict[int, WatchConnection] = {}
        self.source: SmartwatchSource | None = None
        self.legacy_connection: WatchConnection | None = None
        self.pairing_code: str | None = None
        self.wrong_codes: dict[str, int] = {}
        self.last_clocks: dict[tuple[str, str], tuple[float, tuple[float, float]]] = {}

    @property
    def active(self) -> bool:
        return self.source is not None and self.source.emit_fn is not None

    @property
    def pairing_required(self) -> bool:
        return self.pairing_code is not None

    def set_pairing(self, required: bool) -> str | None:
        self.pairing_code = f"{secrets.randbelow(10 ** 6):06d}" if required else None
        self.wrong_codes = {}
        return self.pairing_code

    def pairing_status(self) -> dict:
        return {"required": self.pairing_required, "code": self.pairing_code}

    def _check_code(self, conn: WatchConnection, code: str) -> dict | None:
        if self.wrong_codes.get(conn.address, 0) >= MAX_WRONG_CODES:
            return _problem("too many wrong pairing codes from this address; generate a new code", "TOO_MANY_ATTEMPTS")
        if hmac.compare_digest(code, self.pairing_code or ""):
            conn.paired = True
            return None
        self.wrong_codes[conn.address] = self.wrong_codes.get(conn.address, 0) + 1
        return _problem("wrong pairing code", "WRONG_CODE")

    def connect(self, address: str = "") -> WatchConnection:
        conn = WatchConnection(address)
        self.connections[conn.id] = conn
        return conn

    def disconnect(self, conn: WatchConnection) -> None:
        self.connections.pop(conn.id, None)

    def _hello(self, conn: WatchConnection, msg: dict, arrival_ms: float) -> dict:
        conn.device = str(msg.get("device") or "")[:80]
        self._start_with_last_clock(conn, arrival_ms)
        code = str(msg.get("code") or msg.get("pairing_code") or "").strip()
        problem = self._check_code(conn, code) if self.pairing_required and code and not conn.paired else None
        return problem or {"type": "welcome", "bridge_active": self.active, "engine_ms": now_ms(),
                           "pairing_required": self.pairing_required, "paired": conn.paired}

    def _start_with_last_clock(self, conn: WatchConnection, arrival_ms: float) -> None:
        measured_ms, measurement = self.last_clocks.get((conn.address, conn.device), (-math.inf, None))
        if not conn.clock.synced and arrival_ms - measured_ms < KEEP_CLOCK_S * 1000:
            conn.clock.measurements.append(measurement)

    def _pong(self, conn: WatchConnection, msg: dict, arrival_ms: float) -> None:
        sent, answered = msg.get("t0"), to_ms(msg.get("t1"))
        if isinstance(sent, (int, float)) and answered is not None and conn.clock.add(float(sent), answered, arrival_ms):
            self.last_clocks[conn.address, conn.device] = arrival_ms, conn.clock.best()

    def _refuse_old(self, conn: WatchConnection, count: int) -> list[dict]:
        conn.rejected += count
        return [_problem(f"{count} value(s) older than {KEEP_CLOCK_S / 60:.0f} minutes", "TOO_OLD")] if count else []

    def _take(self, conn: WatchConnection, accepted: list[tuple[list, float]]) -> list[dict]:
        count = self.source.accept(accepted)
        conn.samples += count
        conn.rejected += len(accepted) - count
        if count == len(accepted):
            return []
        expected = self.source.spec.channel_count if self.source.spec else "?"
        return [_problem(f"expected {expected} value(s) per sample")]

    def handle(self, conn: WatchConnection, msg: dict, arrival_ms: float | None = None,
               arrival_lsl: float | None = None) -> tuple[list[dict], list[tuple[list, float]]]:
        arrival_ms = now_ms() if arrival_ms is None else arrival_ms
        arrival_lsl = lsl_support.local_clock() if arrival_lsl is None else arrival_lsl
        conn.last_seen = time.time()
        kind = msg.get("type")
        if kind == "hello":
            return [self._hello(conn, msg, arrival_ms)], []
        if kind == "pong":
            self._pong(conn, msg, arrival_ms)
            return [], []
        if kind == "ping":
            return [{"type": "pong", "t0": msg.get("t0"), "t1": arrival_ms, "t2": now_ms()}], []
        if kind not in ("sample", "samples", None):
            return [_problem(f"unknown message type '{kind}'")], []
        items = parse_items(msg)
        if not items:
            return ([_problem("no value in message")] if kind else []), []
        if self.pairing_required and not conn.paired:
            conn.rejected += len(items)
            return [_problem(PAIRING_TEXT, "PAIRING_REQUIRED")], []
        if not self.active:
            return [], []
        timed = [(values, conn.lsl_time(device_ms, arrival_ms, arrival_lsl)) for values, device_ms in items]
        accepted = [(values, moment) for values, moment in timed if moment is not None]
        return self._refuse_old(conn, len(timed) - len(accepted)) + self._take(conn, accepted), accepted

    def handle_legacy(self, address: str, msg: dict) -> list[tuple[list, float]]:
        if not isinstance(msg, dict) or msg.get("action") or msg.get("source") == "bridge":
            return []
        if self.legacy_connection is None or self.legacy_connection.id not in self.connections:
            self.legacy_connection = WatchConnection(address, legacy=True)
            self.connections[self.legacy_connection.id] = self.legacy_connection
        if self.source is not None and not self.source.takes(msg):
            self.legacy_connection.last_seen = time.time()
            self.legacy_connection.rejected += 1
            return []
        without_type = {key: value for key, value in msg.items() if key != "type"}
        _replies, accepted = self.handle(self.legacy_connection, without_type)
        return accepted

    def status(self) -> list[dict]:
        now = time.time()
        for conn in list(self.connections.values()):
            if conn.legacy and conn.last_seen and now - conn.last_seen > 60:
                self.connections.pop(conn.id, None)
        return [connection.status() for connection in self.connections.values()]


bridge = WatchBridge()


class SmartwatchSource(BiomarkerSource):
    kind = "smartwatch"
    label = "Smartwatch (through the engine)"
    modality = "HR"
    description = ("A watch or phone app sends values to the engine over WebSocket (/ws/biomarker or /ws/heartrate). "
                   "The engine turns them into an LSL stream that LabRecorder records too.")
    needs_lsl = False
    config_fields = [
        {"key": "stream_name", "label": "Stream name", "type": "text", "default": "Smartwatch-HR"},
        {"key": "channels", "label": "Channels (separated by commas)", "type": "text", "default": "heart_rate"},
        {"key": "unit", "label": "Unit", "type": "text", "default": "bpm"},
        {"key": "lsl_type", "label": "LSL type", "type": "select", "default": "HeartRate",
         "options": [{"value": v, "label": v} for v in ("HeartRate", "PPG", "EDA", "ECG", "Other")]},
        {"key": "pairing", "label": "Require a pairing code", "type": "select", "default": "off",
         "options": [{"value": "off", "label": "No, every device in the network may send"},
                     {"value": "code", "label": "Yes, the device has to send the six-digit code"}]},
    ]

    def __init__(self, config=None):
        super().__init__(config)
        self.emit_fn = None
        self._stopped: asyncio.Event | None = None

    @classmethod
    def clean_config(cls, config):
        result = super().clean_config(config)
        result["stream_name"] = str(result.get("stream_name") or "Smartwatch-HR").strip()[:80]
        labels = [part.strip() for part in str(result.get("channels") or "heart_rate").split(",") if part.strip()]
        if not labels or len(labels) > 16:
            raise SourceError("1-16 channels")
        result["channels"] = ",".join(labels)
        result["unit"] = str(result.get("unit") or "").strip()[:20]
        result["pairing"] = "code" if result.get("pairing") == "code" else "off"
        return result

    @classmethod
    def discover(cls) -> list[dict]:
        return bridge.status()

    @property
    def signal(self) -> str:
        return PULSE if self.config["lsl_type"] == "HeartRate" else self.config["lsl_type"].upper()

    def takes(self, msg: dict) -> bool:
        named = str(msg.get("kind") or msg.get("modality") or msg.get("signal") or "").strip().upper()
        if not named or msg.get("bpm") is not None or self.signal == "OTHER":
            return True
        return named in (self.signal, self.config["lsl_type"].upper())

    def stream_spec(self) -> StreamSpec:
        labels = self.config["channels"].split(",")
        return StreamSpec(
            name=self.config["stream_name"], type=self.config["lsl_type"],
            channels=[{"label": label, "unit": self.config["unit"]} for label in labels],
            nominal_srate=0.0, source_id=f"eegframework-smartwatch-{socket.gethostname()}",
            manufacturer="EEG Framework bridge",
        )

    async def prepare(self) -> None:
        await super().prepare()
        bridge.set_pairing(self.config.get("pairing") == "code")

    async def run(self, emit) -> None:
        self._stopped = asyncio.Event()
        self.emit_fn = emit
        bridge.source = self
        await self._stopped.wait()

    def accept(self, items: list[tuple[list, float]]) -> int:
        if self.emit_fn is None or not items:
            return 0
        return self.emit_fn([values for values, _ in items], [ts for _, ts in items])

    async def close(self) -> None:
        self.emit_fn = None
        if bridge.source is self:
            bridge.source = None
            bridge.set_pairing(False)
        if self._stopped is not None:
            self._stopped.set()

    def info(self) -> dict:
        return {"connections": bridge.status(), "path": "/ws/biomarker", "pairing": bridge.pairing_status()}
