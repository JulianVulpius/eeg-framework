from __future__ import annotations

import asyncio
import math
import time

import lsl_support

from .base import BiomarkerSource, SourceError, StreamSpec

HR_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"
HR_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL = "00002a19-0000-1000-8000-00805f9b34fb"
SCAN_SECONDS = 6.0
RECONNECT_SECONDS = 3.0
MAX_LISTED = 30

try:
    import bleak                       # type: ignore
    BLEAK_ERROR = None
except Exception as exc:
    bleak = None
    BLEAK_ERROR = f"{type(exc).__name__}: {exc}"


def parse_measurement(data: bytes) -> dict:
    data = bytes(data)
    if len(data) < 2:
        raise ValueError("heart rate measurement too short")
    flags = data[0]
    pos = 1
    if flags & 0x01:
        if len(data) < 3:
            raise ValueError("heart rate measurement too short")
        heart_rate = int.from_bytes(data[1:3], "little")
        pos = 3
    else:
        heart_rate = data[1]
        pos = 2
    contact = bool(flags & 0x02) if flags & 0x04 else None
    energy = None
    if flags & 0x08:
        if len(data) >= pos + 2:
            energy = int.from_bytes(data[pos:pos + 2], "little")
        pos += 2
    rr_ms = []
    if flags & 0x10:
        while pos + 1 < len(data):
            rr_ms.append(round(int.from_bytes(data[pos:pos + 2], "little") * 1000.0 / 1024.0, 3))
            pos += 2
    return {"heart_rate": heart_rate, "contact": contact, "energy_kj": energy, "rr_ms": rr_ms}


def to_samples(measurement: dict, received: float, with_rr: bool) -> tuple[list, list]:
    hr = float(measurement["heart_rate"])
    rr = measurement.get("rr_ms") or []
    if not with_rr:
        return [[hr]], [received]
    if not rr:
        return [[hr, math.nan]], [received]
    stamps = []
    t = received
    for value in reversed(rr):
        stamps.append(t)
        t -= value / 1000.0
    stamps.reverse()
    return [[hr, value] for value in rr], stamps


def _clock() -> float:
    return lsl_support.local_clock() if lsl_support.LSL_AVAILABLE else time.monotonic()


class BleHeartRateSource(BiomarkerSource):
    kind = "ble_heartrate"
    label = "Herzfrequenz über Bluetooth (Uhr / Brustgurt)"
    modality = "HR"
    description = ("Verbindet sich direkt mit einer Uhr oder einem Brustgurt, die die Herzfrequenz über das "
                   "Bluetooth-Standardprofil senden (z. B. Garmin „Herzfrequenz senden“, Polar, Brustgurte). "
                   "Mit RR-Intervallen für die Herzratenvariabilität, falls das Gerät sie sendet.")
    publishes_lsl = True
    needs_lsl = False
    config_fields = [
        {"key": "device", "label": "Gerät", "type": "device", "default": ""},
        {"key": "rr", "label": "RR-Intervalle", "type": "select", "default": "on", "options": [
            {"value": "on", "label": "aufzeichnen (falls das Gerät sie sendet)"},
            {"value": "off", "label": "nur Herzfrequenz"},
        ]},
    ]

    def __init__(self, config=None):
        super().__init__(config)
        self.state = "idle"
        self.device_name = ""
        self.address = str(self.config.get("device") or "").strip()
        self.battery = None
        self.contact = None
        self.reconnects = 0
        self.last_rr = None
        self.error_text = None

    @classmethod
    def requirement_error(cls) -> str | None:
        if bleak is None:
            return f"Paket „bleak“ fehlt (im Ordner engine: venv\\Scripts\\python.exe -m pip install bleak): {BLEAK_ERROR}"
        return None

    @classmethod
    async def discover_async(cls) -> list[dict]:
        if bleak is None:
            raise SourceError(cls.requirement_error())
        found = await bleak.BleakScanner.discover(timeout=SCAN_SECONDS, return_adv=True)
        items = []
        for address, (device, adv) in found.items():
            uuids = [str(uuid).lower() for uuid in (getattr(adv, "service_uuids", None) or [])]
            name = getattr(adv, "local_name", None) or getattr(device, "name", None) or ""
            suggested = HR_SERVICE in uuids
            if not suggested and not name:
                continue
            items.append({"uid": str(address), "name": name or "(ohne Namen)", "rssi": getattr(adv, "rssi", None),
                          "suggested": suggested})
        items.sort(key=lambda item: (not item["suggested"], -(item["rssi"] if item["rssi"] is not None else -999)))
        return items[:MAX_LISTED]

    def stream_spec(self) -> StreamSpec:
        channels = [{"label": "heart_rate", "unit": "bpm"}]
        if self.config.get("rr") != "off":
            channels.append({"label": "rr_interval", "unit": "ms"})
        suffix = (self.address or "auto").replace(":", "").lower()
        return StreamSpec(name="BLE-HeartRate", type="HeartRate", channels=channels, nominal_srate=0.0,
                          channel_format="float32", source_id=f"eegframework-ble-hr-{suffix}",
                          manufacturer="Bluetooth Heart Rate Profile")

    async def prepare(self) -> None:
        if bleak is None:
            raise SourceError(self.requirement_error())
        await super().prepare()

    async def _find(self):
        if self.address:
            device = await bleak.BleakScanner.find_device_by_address(self.address, timeout=SCAN_SECONDS * 2)
            if device is None:
                raise SourceError(f"Gerät {self.address} nicht gefunden. Ist „Herzfrequenz senden“ "
                                  "eingeschaltet und das Gerät in der Nähe?")
            return device
        found = await bleak.BleakScanner.discover(timeout=SCAN_SECONDS, return_adv=True)
        for _address, (device, adv) in found.items():
            if HR_SERVICE in [str(uuid).lower() for uuid in (getattr(adv, "service_uuids", None) or [])]:
                return device
        raise SourceError("kein Gerät mit Herzfrequenzprofil gefunden. Bitte an der Uhr „Herzfrequenz senden“ "
                          "einschalten oder das Gerät in der Liste wählen")

    async def run(self, emit) -> None:
        with_rr = self.config.get("rr") != "off"
        connected_once = False
        while True:
            try:
                await self._session(emit, with_rr)
                connected_once = True
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if not connected_once:
                    raise exc if isinstance(exc, SourceError) else SourceError(f"{type(exc).__name__}: {exc}")
                self.error_text = f"{type(exc).__name__}: {exc}"
            self.state = "reconnecting"
            self.reconnects += 1
            await asyncio.sleep(RECONNECT_SECONDS)

    async def _session(self, emit, with_rr: bool) -> None:
        loop = asyncio.get_running_loop()
        self.state = "searching"
        device = await self._find()
        self.device_name = getattr(device, "name", None) or ""
        self.address = str(getattr(device, "address", self.address))
        queue: asyncio.Queue = asyncio.Queue()

        def on_notify(_characteristic, data):
            received = _clock()
            loop.call_soon_threadsafe(queue.put_nowait, (received, bytes(data)))

        def on_disconnect(_client):
            loop.call_soon_threadsafe(queue.put_nowait, None)

        client = bleak.BleakClient(device, disconnected_callback=on_disconnect)
        self.state = "connecting"
        await client.connect()
        try:
            self.battery = await self._read_battery(client)
            await client.start_notify(HR_MEASUREMENT, on_notify)
            self.state = "connected"
            self.error_text = None
            await self._pass_on(client, queue, emit, with_rr)
        finally:
            try:
                await client.disconnect()
            except Exception:
                pass

    async def _read_battery(self, client) -> int | None:
        try:
            raw = await client.read_gatt_char(BATTERY_LEVEL)
            return int(raw[0]) if raw else None
        except Exception:
            return None

    async def _pass_on(self, client, queue: asyncio.Queue, emit, with_rr: bool) -> None:
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=5.0)
            except asyncio.TimeoutError:
                if getattr(client, "is_connected", True):
                    continue
                return
            if item is None:
                return
            received, data = item
            try:
                measurement = parse_measurement(data)
            except ValueError:
                continue
            self.contact = measurement["contact"]
            if measurement["rr_ms"]:
                self.last_rr = measurement["rr_ms"][-1]
            samples, stamps = to_samples(measurement, received, with_rr)
            emit(samples, stamps)

    def info(self) -> dict:
        return {"ble": {"state": self.state, "device": self.device_name, "address": self.address,
                        "battery": self.battery, "contact": self.contact, "reconnects": self.reconnects,
                        "last_rr_ms": self.last_rr, "last_error": self.error_text}}
