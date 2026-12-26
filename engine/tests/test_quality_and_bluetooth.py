import asyncio
import math
import random
import unittest

import engine_test_env  # noqa: F401
from live import LiveHub, LiveStream, assess, line_share
from sources import REGISTRY, SourceError, load_sources
from sources import ble_heartrate
from sources.ble_heartrate import BleHeartRateSource, HR_MEASUREMENT, HR_SERVICE, parse_measurement, to_samples
from sources.manager import SourceManager
from sources.unicorn import UNICORN_EEG, UNICORN_EXTRA


def unicorn_rows(seconds, rate=250, battery=64.0):
    rng = random.Random(7)
    rows, stamps = [], []
    for n in range(int(seconds * rate)):
        t = n / rate
        row = []
        for c in range(8):
            dc = 15000.0 + 500 * c
            if c == 1:
                value = dc
            elif c == 2:
                value = dc + rng.gauss(0, 160)
            elif c == 3:
                value = dc + 40 * math.sin(2 * math.pi * 50 * t) + rng.gauss(0, 2)
            else:
                value = dc + 10 * math.sin(2 * math.pi * 10 * t + c) + rng.gauss(0, 3)
            row.append(value)
        rows.append(row + [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, battery, float(n), 1.0])
        stamps.append(500.0 + t)
    return rows, stamps


class SignalQualityTests(unittest.TestCase):

    def test_assessment_of_single_channels(self):
        rate = 250
        clean = [10 * math.sin(2 * math.pi * 10 * n / rate) for n in range(500)]
        hum = [30 * math.sin(2 * math.pi * 50 * n / rate) for n in range(500)]
        self.assertEqual(assess(clean, rate)["status"], "good")
        self.assertEqual(assess([0.0] * 500, rate)["reason"], "flat")
        self.assertEqual(assess([v * 20 for v in clean], rate)["reason"], "noisy")
        self.assertEqual(assess([v * 10 for v in clean], rate)["status"], "check")
        self.assertGreater(line_share(hum, rate), 0.95)
        self.assertLess(line_share(clean, rate), 0.05)
        self.assertEqual(assess(hum, rate)["reason"], "line")
        self.assertEqual(assess([], rate)["status"], "unknown")

    def test_the_offset_of_the_cap_does_not_count_and_hum_is_a_share(self):
        rate = 250
        mixed = [180_000 + 10 * math.sin(2 * math.pi * 10 * n / rate) + 20 * math.sin(2 * math.pi * 50 * n / rate) for n in range(500)]
        result = assess(mixed, rate)
        self.assertEqual((result["status"], result["reason"]), ("check", "line"))
        self.assertAlmostEqual(result["line"], 0.8, places=2)
        self.assertAlmostEqual(result["rms"], math.sqrt(250), places=1)
        self.assertEqual(line_share(mixed[::3], rate / 3), 0.0)

    def test_unicorn_stream_reports_quality_and_battery_once_per_second(self):
        stream = LiveStream("unicorn", "UN-2021.05.36", UNICORN_EEG + UNICORN_EXTRA, 250, "microvolts",
                            "unicorn", "EEG")
        self.assertEqual(stream.quality_idx, list(range(8)))
        self.assertTrue(stream.meta()["quality"])
        rows, stamps = unicorn_rows(0.8)
        stream.add(rows, stamps)
        self.assertNotIn("quality", stream.drain())
        rows, stamps = unicorn_rows(3)
        stream.add(rows[200:], stamps[200:])
        quality = stream.drain()["quality"]
        by_label = {c["label"]: c for c in quality["channels"]}
        self.assertEqual(set(by_label), set(UNICORN_EEG))
        self.assertEqual(by_label["Fz"]["status"], "good")
        self.assertEqual(by_label["C3"]["reason"], "flat")
        self.assertEqual(by_label["Cz"]["reason"], "noisy")
        self.assertEqual(by_label["C4"]["reason"], "line")
        self.assertEqual(quality["battery"], 64.0)
        self.assertIsNone(stream.drain())

    def test_other_streams_have_no_quality(self):
        self.assertEqual(LiveStream("hr", "HR", ["heart_rate"], 0, "bpm", "smartwatch", "HR").quality_idx, [])
        self.assertEqual(LiveStream("x", "X", ["a"], 250, "", "test_signal", "OTHER").quality_idx, [])


class HeartRateMeasurementTests(unittest.TestCase):

    def test_parse_the_standard_characteristic(self):
        self.assertEqual(parse_measurement(bytes([0x00, 72])),
                         {"heart_rate": 72, "contact": None, "energy_kj": None, "rr_ms": []})
        data = bytes([0x1F, 0x2C, 0x01, 0x10, 0x00, 0x00, 0x04, 0x00, 0x02])
        self.assertEqual(parse_measurement(data),
                         {"heart_rate": 300, "contact": True, "energy_kj": 16, "rr_ms": [1000.0, 500.0]})
        self.assertFalse(parse_measurement(bytes([0x04, 60]))["contact"])
        with self.assertRaises(ValueError):
            parse_measurement(bytes([0x01, 0x10]))

    def test_one_sample_per_beat_with_estimated_beat_times(self):
        samples, stamps = to_samples({"heart_rate": 70, "rr_ms": [800.0, 900.0]}, 100.0, True)
        self.assertEqual(samples, [[70.0, 800.0], [70.0, 900.0]])
        self.assertEqual(stamps, [99.1, 100.0])
        samples, stamps = to_samples({"heart_rate": 70, "rr_ms": []}, 100.0, True)
        self.assertTrue(math.isnan(samples[0][1]))
        self.assertEqual(to_samples({"heart_rate": 70, "rr_ms": [800.0]}, 5.0, False), ([[70.0]], [5.0]))


class FakeAdv:
    def __init__(self, name, uuids, rssi):
        self.local_name, self.service_uuids, self.rssi = name, uuids, rssi


class FakeDevice:
    def __init__(self, address, name):
        self.address, self.name = address, name


WATCH = FakeDevice("C4:00:00:00:00:01", "Forerunner")
DEVICES = {
    WATCH.address: (WATCH, FakeAdv("Forerunner", [HR_SERVICE], -60)),
    "AA:00:00:00:00:02": (FakeDevice("AA:00:00:00:00:02", "Speaker"), FakeAdv("Speaker", [], -40)),
    "BB:00:00:00:00:03": (FakeDevice("BB:00:00:00:00:03", None), FakeAdv(None, [], -30)),
}


class FakeScanner:
    @staticmethod
    async def discover(timeout=5.0, return_adv=False):
        return dict(DEVICES)

    @staticmethod
    async def find_device_by_address(address, timeout=10.0):
        entry = DEVICES.get(address)
        return entry[0] if entry else None


class FakeClient:
    connections = 0
    notifications = [bytes([0x10, 72, 0x00, 0x04]), bytes([0x16, 70, 0x00, 0x02, 0x00, 0x02]), bytes([0x00, 71])]

    def __init__(self, device, disconnected_callback=None):
        self.device = device
        self.on_disconnect = disconnected_callback

    async def connect(self):
        FakeClient.connections += 1

    async def disconnect(self):
        pass

    async def read_gatt_char(self, uuid):
        return bytearray([88])

    async def start_notify(self, uuid, callback):
        assert uuid == HR_MEASUREMENT

        async def feed():
            for data in FakeClient.notifications:
                await asyncio.sleep(0.005)
                callback(None, bytearray(data))
            await asyncio.sleep(0.01)
            self.on_disconnect(self)
        asyncio.get_running_loop().create_task(feed())


class FakeBleak:
    BleakScanner = FakeScanner
    BleakClient = FakeClient


class BluetoothSourceTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.saved = (ble_heartrate.bleak, ble_heartrate.RECONNECT_SECONDS)
        ble_heartrate.bleak = FakeBleak
        ble_heartrate.RECONNECT_SECONDS = 0.01
        FakeClient.connections = 0
        self.hub = LiveHub()
        self.manager = SourceManager(self.hub, {"ble_heartrate": BleHeartRateSource})

    async def asyncTearDown(self):
        await self.manager.stop_all()
        ble_heartrate.bleak, ble_heartrate.RECONNECT_SECONDS = self.saved

    def test_is_registered(self):
        load_sources()
        self.assertIn("ble_heartrate", REGISTRY)

    async def test_device_list_shows_heart_rate_devices_first(self):
        items = await BleHeartRateSource.discover_async()
        self.assertEqual([d["uid"] for d in items], [WATCH.address, "AA:00:00:00:00:02"])
        self.assertTrue(items[0]["suggested"])

    async def test_records_beats_and_reconnects_after_a_drop(self):
        info = await self.manager.start("ble_heartrate", {"device": WATCH.address})
        self.assertEqual(info["stream"]["channels"], [{"label": "heart_rate", "unit": "bpm"},
                                                      {"label": "rr_interval", "unit": "ms"}])
        await asyncio.sleep(0.25)
        run = self.manager.running["ble_heartrate"]
        values = [s for s, _ts in run.outlet.samples]
        self.assertEqual(values[:3], [[72.0, 1000.0], [70.0, 500.0], [70.0, 500.0]])
        self.assertTrue(math.isnan(values[3][1]))
        self.assertGreaterEqual(FakeClient.connections, 2)
        status = self.manager.describe_running("ble_heartrate")
        self.assertEqual(status["state"], "running")
        self.assertEqual(status["info"]["ble"]["battery"], 88)
        self.assertEqual(status["info"]["ble"]["device"], "Forerunner")
        self.assertGreaterEqual(status["info"]["ble"]["reconnects"], 1)
        for value in status["last_values"]:
            self.assertFalse(isinstance(value, float) and math.isnan(value))

    async def test_unknown_device_is_an_error_at_the_start(self):
        await self.manager.start("ble_heartrate", {"device": "00:11:22:33:44:55", "rr": "off"})
        await asyncio.sleep(0.05)
        status = self.manager.describe_running("ble_heartrate")
        self.assertEqual(status["state"], "error")
        self.assertIn("nicht gefunden", status["error"])

    async def test_without_bleak_the_source_is_not_available(self):
        ble_heartrate.bleak = None
        listed = {s["kind"]: s for s in self.manager.list()}["ble_heartrate"]
        self.assertFalse(listed["available"])
        self.assertIn("bleak", listed["missing"])
        with self.assertRaises(SourceError):
            await self.manager.start("ble_heartrate")


if __name__ == "__main__":
    unittest.main()
