import asyncio
import unittest
from unittest import mock

import engine_test_env  # noqa: F401
import fake_pylsl
import lsl_support
from live import LiveHub, LiveStream
from sources import LOAD_ERRORS, REGISTRY, SourceError, load_sources
from sources.base import BiomarkerSource, StreamSpec
from sources.manager import SourceManager
from sources.smartwatch import ClockSync, WatchBridge, now_ms, parse_items, to_ms
from sources.unicorn import UNICORN_EEG, UnicornSource


class LiveTests(unittest.TestCase):

    def test_fast_streams_are_reduced_to_min_max_per_bucket(self):
        stream = LiveStream("eeg", "EEG", ["a", "b"], 250)
        samples = [[i, -i] for i in range(25)]
        stream.add(samples, [i / 250 for i in range(25)])
        chunk = stream.drain()
        self.assertEqual(len(chunk["t"]), 4)
        self.assertEqual(chunk["min"][0], [0, -4])
        self.assertEqual(chunk["max"][0], [4, 0])
        self.assertIsNone(stream.drain())

    def test_slow_streams_are_sent_unreduced_and_bounded(self):
        stream = LiveStream("hr", "HR", ["bpm"], 0)
        stream.add([[70], [71], [float("nan")]], [1.0, 2.0, 3.0])
        chunk = stream.drain()
        self.assertEqual(chunk["min"], [[70.0], [71.0], [None]])
        many = LiveStream("x", "x", ["v"], 10)
        many.add([[i] for i in range(2000)], [i * 0.1 for i in range(2000)])
        self.assertEqual(len(many.drain()["t"]), 1500)
        self.assertEqual(many.dropped, 500)

    def test_hub_version_changes_with_streams(self):
        hub = LiveHub()
        v0 = hub.version
        hub.add_stream(LiveStream("k", "n", ["c"], 0))
        self.assertEqual([m["key"] for m in hub.meta()], ["k"])
        hub.remove_stream("k")
        self.assertEqual(hub.version, v0 + 2)


class RegistryTests(unittest.TestCase):

    def test_sources_are_found_and_the_template_is_not(self):
        load_sources()
        self.assertEqual(LOAD_ERRORS, {})
        for kind in ("test_signal", "smartwatch", "unicorn"):
            self.assertIn(kind, REGISTRY)
        self.assertNotIn("my_device", REGISTRY)
        self.assertNotIn(None, REGISTRY)

    def test_config_defaults_and_validation(self):
        cls = REGISTRY["test_signal"]
        self.assertEqual(cls.clean_config({}), {"rate": 250, "channels": 4})
        watch = REGISTRY["smartwatch"]
        self.assertEqual(watch.clean_config({"channels": " a, b ,"})["channels"], "a,b")
        for source, config in ((cls, {"rate": 5000}), (cls, {"rate": 0}), (cls, {"channels": "many"}),
                               (watch, {"lsl_type": "Nonsense"}), (watch, {"channels": ","}), (watch, {"channels": "a," * 17})):
            with self.subTest(config), self.assertRaises(SourceError):
                source.clean_config(config)


class EchoSource(BiomarkerSource):
    kind = "echo"
    label = "Echo"
    config_fields = []

    def stream_spec(self):
        return StreamSpec("Echo", "Test", [{"label": "a"}, {"label": "b"}], 100.0, source_id="echo-1")

    async def run(self, emit):
        self.accepted = emit([[1, 2], [3, 4], [5]])
        await asyncio.sleep(3600)


class FailingSource(EchoSource):
    kind = "fail"
    problem = RuntimeError("device unplugged")

    async def run(self, emit):
        raise self.problem


class ManagerTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.hub = LiveHub()
        self.manager = SourceManager(self.hub, {"echo": EchoSource, "fail": FailingSource,
                                                "test_signal": REGISTRY["test_signal"]})

    async def asyncTearDown(self):
        await self.manager.stop_all()

    async def test_start_emit_stop(self):
        info = await self.manager.start("echo")
        self.assertEqual(info["state"], "running")
        self.assertTrue(info["lsl_outlet"])
        await asyncio.sleep(0.05)
        run = self.manager.running["echo"]
        self.assertEqual(run.source.accepted, 2)
        self.assertEqual(run.rejected, 1)
        pushed = run.outlet.samples
        self.assertEqual([s for s, _ in pushed], [[1.0, 2.0], [3.0, 4.0]])
        self.assertAlmostEqual(pushed[1][1] - pushed[0][1], 0.01, places=6)
        self.assertEqual(self.hub.meta()[0]["channels"], ["a", "b"])
        with self.assertRaises(SourceError):
            await self.manager.start("echo")
        stopped = await self.manager.stop("echo")
        self.assertEqual(stopped["samples"], 2)
        self.assertEqual(self.hub.meta(), [])
        with self.assertRaises(SourceError):
            await self.manager.stop("echo")

    async def test_failing_source_shows_its_error_and_can_be_restarted(self):
        await self.manager.start("fail")
        await asyncio.sleep(0.05)
        listed = {s["kind"]: s for s in self.manager.list()}["fail"]
        self.assertEqual(listed["status"]["state"], "error")
        self.assertIn("device unplugged", listed["status"]["error"])
        self.assertEqual(self.hub.meta(), [])
        with mock.patch.object(FailingSource, "problem", SourceError("COM3 nicht gefunden")):
            await self.manager.start("fail")
            await asyncio.sleep(0.05)
        self.assertEqual(self.manager.describe_running("fail")["error"], "COM3 nicht gefunden")

    async def test_test_signal_delivers_at_its_rate(self):
        await self.manager.start("test_signal", {"rate": 200, "channels": 2})
        await asyncio.sleep(0.5)
        run = self.manager.running["test_signal"]
        self.assertGreater(run.samples, 60)
        self.assertLess(run.samples, 140)
        self.assertEqual(len(run.last_values), 2)
        data = self.hub.drain_all()["test_signal"]
        self.assertGreater(len(data["t"]), 10)

    async def test_unknown_source(self):
        with self.assertRaises(SourceError):
            await self.manager.start("nope")


class ClockAndProtocolTests(unittest.TestCase):

    def test_device_time_in_seconds_or_milliseconds(self):
        self.assertEqual(to_ms(1731650000.5), 1731650000500.0)
        self.assertEqual(to_ms("1731650000123"), 1731650000123.0)
        self.assertIsNone(to_ms(None))
        self.assertIsNone(to_ms("x"))
        self.assertIsNone(to_ms(True))

    def test_clock_offset_from_the_shortest_round_trip(self):
        clock = ClockSync()
        self.assertTrue(clock.add(t0=1000, t1=6020, t2=1040))
        self.assertTrue(clock.add(t0=2000, t1=7150, t2=2300))
        self.assertFalse(clock.add(t0=3000, t1=0, t2=2000))
        self.assertEqual(clock.offset_ms, 5000)
        self.assertEqual(clock.rtt_ms, 40)
        self.assertEqual(clock.to_engine_ms(9000), 4000)

    def test_a_new_time_on_the_watch_counts_from_the_next_comparison(self):
        for jump in (300, -300, 30000):
            with self.subTest(jump=jump):
                clock = ClockSync()
                clock.add(t0=1000, t1=6020, t2=1040)
                clock.add(t0=6000, t1=11050 + jump, t2=6100)
                self.assertEqual(clock.offset_ms, 5000 + jump)

    def test_a_slow_answer_is_not_a_new_time(self):
        clock = ClockSync()
        clock.add(t0=1000, t1=6020, t2=1040)
        clock.add(t0=6000, t1=11290, t2=6300)
        self.assertEqual(clock.offset_ms, 5000)

    def test_a_new_time_on_the_laptop_does_not_move_the_values(self):
        before = now_ms()
        with mock.patch("sources.smartwatch.time.time", return_value=before / 1000 + 3600):
            self.assertLess(now_ms() - before, 60_000)

    def test_message_formats(self):
        self.assertEqual(parse_items({"type": "sample", "value": 72, "ts": 1731650000}),
                         [([72], 1731650000000.0)])
        self.assertEqual(parse_items({"bpm": 80}), [([80], None)])
        self.assertEqual(parse_items({"type": "samples", "items": [{"values": [1, 2]}, {"hr": 3}, "x"]}),
                         [([1, 2], None), ([3], None)])
        self.assertEqual(parse_items({"type": "sample"}), [])


class SmartwatchBridgeTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        import sources.smartwatch as smartwatch
        self.bridge = WatchBridge()
        self._old = smartwatch.bridge
        smartwatch.bridge = self.bridge
        self.hub = LiveHub()
        self.manager = SourceManager(self.hub, {"smartwatch": REGISTRY["smartwatch"]})

    async def asyncTearDown(self):
        import sources.smartwatch as smartwatch
        await self.manager.stop_all()
        smartwatch.bridge = self._old

    async def test_values_are_only_recorded_while_the_bridge_runs(self):
        conn = self.bridge.connect("192.168.1.50")
        replies, accepted = self.bridge.handle(conn, {"type": "hello", "device": "Watch 6"})
        self.assertFalse(replies[0]["bridge_active"])
        _, accepted = self.bridge.handle(conn, {"type": "sample", "value": 70})
        self.assertEqual(accepted, [])

        await self.manager.start("smartwatch")
        await asyncio.sleep(0.01)
        self.assertTrue(self.bridge.active)
        _, accepted = self.bridge.handle(conn, {"type": "sample", "value": 71})
        self.assertEqual(len(accepted), 1)
        run = self.manager.running["smartwatch"]
        self.assertEqual(run.outlet.samples[-1][0], [71.0])
        self.assertEqual(run.source.spec.type, "HeartRate")
        self.assertEqual(conn.status()["device"], "Watch 6")

        replies, _ = self.bridge.handle(conn, {"type": "sample", "values": [1, 2]})
        self.assertEqual(replies[0]["type"], "error")
        self.assertEqual(conn.rejected, 1)

        await self.manager.stop("smartwatch")
        self.assertFalse(self.bridge.active)

    async def test_device_times_are_converted_with_the_clock_offset(self):
        await self.manager.start("smartwatch")
        await asyncio.sleep(0.01)
        conn = self.bridge.connect("x")
        base = 1_731_650_000_000.0
        conn.clock.add(base, base + 3010.0, base + 20.0)
        watch = base + 3000.0
        for name, sent, stored, timing in (
                ("on its way", watch + 120.0, 499.6, "device"), ("a little ahead", watch + 620.0, 500.0, "device"),
                ("far ahead", watch + 5520.0, 499.99, "arrival"), ("long ago", 1, 499.99, "arrival")):
            with self.subTest(name):
                _, accepted = self.bridge.handle(conn, {"type": "sample", "value": 75, "ts": sent},
                                                 arrival_ms=base + 520.0, arrival_lsl=500.0)
                self.assertAlmostEqual(accepted[0][1], stored, places=6)
                self.assertEqual(conn.timing, timing)
        self.bridge.handle(conn, {"type": "pong", "t0": base + 9000.0, "t1": base + 12002.0}, arrival_ms=base + 9004.0)
        self.assertEqual(conn.clock.rtt_ms, 4.0)

    async def test_values_sent_late_after_a_lost_connection_keep_their_time(self):
        await self.manager.start("smartwatch")
        await asyncio.sleep(0.01)
        base = 1_731_650_000_000.0

        def connect():
            conn = self.bridge.connect("192.168.1.50")
            self.bridge.handle(conn, {"type": "hello", "device": "Watch 6"}, arrival_ms=base + 10_000)
            return conn

        def seconds_off(conn, clock_ahead_ms):
            _, accepted = self.bridge.handle(conn, {"type": "sample", "value": 75, "ts": base + 2000 + clock_ahead_ms},
                                             arrival_ms=base + 10_000, arrival_lsl=500.0)
            return round(accepted[0][1] - 492.0, 3)
        lost = connect()
        self.bridge.handle(lost, {"type": "pong", "t0": base, "t1": base + 60_010}, arrival_ms=base + 20)
        again, twin = connect(), connect()
        self.assertEqual(seconds_off(again, 60_000), 0)
        self.bridge.handle(twin, {"type": "pong", "t0": base, "t1": base + 63_010}, arrival_ms=base + 20)
        self.assertEqual((seconds_off(twin, 63_000), seconds_off(again, 60_000)), (0, 0), "a second watch of this name has its own clock")

    async def test_stored_values_keep_their_time_for_ten_minutes_and_are_rejected_after_that(self):
        await self.manager.start("smartwatch")
        await asyncio.sleep(0.01)
        base = 1_731_650_000_000.0
        ages = [660, 601, 600, 180, 121, 0]
        stored = {"type": "samples", "items": [{"value": 70, "ts": base - age * 1000} for age in ages]}
        compared, plain = self.bridge.connect("x"), self.bridge.connect("y")
        compared.clock.add(base, base, base)
        for conn, times in ((compared, [400.0, 820.0, 879.0, 1000.0]), (plain, [1000.0] * len(ages))):
            replies, accepted = self.bridge.handle(conn, stored, arrival_ms=base, arrival_lsl=1000.0)
            self.assertEqual([time for _values, time in accepted], times)
            self.assertEqual((conn.samples, conn.rejected), (len(times), len(ages) - len(times)))
            self.assertEqual([reply["code"] for reply in replies], ["TOO_OLD"] if conn is compared else [])

    async def test_pairing_code(self):
        await self.manager.start("smartwatch", {"pairing": "code"})
        await asyncio.sleep(0.01)
        code = self.bridge.pairing_code
        self.assertRegex(code, r"^\d{6}$")
        self.assertEqual(self.manager.describe_running("smartwatch")["info"]["pairing"],
                         {"required": True, "code": code})
        wrong = "000000" if code != "000000" else "111111"

        conn = self.bridge.connect("10.0.0.7")
        replies, _ = self.bridge.handle(conn, {"type": "hello", "device": "Watch"})
        self.assertEqual((replies[0]["pairing_required"], replies[0]["paired"]), (True, False))
        replies, accepted = self.bridge.handle(conn, {"type": "sample", "value": 70})
        self.assertEqual((replies[0]["code"], accepted, conn.rejected), ("PAIRING_REQUIRED", [], 1))
        replies, _ = self.bridge.handle(conn, {"type": "hello", "code": wrong})
        self.assertEqual(replies[0]["code"], "WRONG_CODE")
        replies, _ = self.bridge.handle(conn, {"type": "hello", "device": "Watch", "code": code})
        self.assertTrue(replies[0]["paired"])
        _, accepted = self.bridge.handle(conn, {"type": "sample", "value": 71})
        self.assertEqual(len(accepted), 1)
        self.assertTrue(self.bridge.status()[0]["paired"])

        other = self.bridge.connect("10.0.0.8")
        for _ in range(5):
            self.bridge.handle(other, {"type": "hello", "code": wrong})
        replies, _ = self.bridge.handle(other, {"type": "hello", "code": code})
        self.assertEqual(replies[0]["code"], "TOO_MANY_ATTEMPTS")
        new_code = self.bridge.set_pairing(True)
        replies, _ = self.bridge.handle(other, {"type": "hello", "code": new_code})
        self.assertTrue(replies[0]["paired"])
        self.assertTrue(conn.paired)
        self.assertEqual(self.bridge.handle_legacy("10.0.0.9", {"bpm": 60}), [])

        await self.manager.stop("smartwatch")
        self.assertFalse(self.bridge.pairing_required)
        with self.assertRaises(SourceError):
            REGISTRY["smartwatch"]({"pairing": "maybe"})

    async def test_old_heartrate_hub_messages_are_bridged(self):
        await self.manager.start("smartwatch")
        await asyncio.sleep(0.01)
        self.assertEqual(len(self.bridge.handle_legacy("10.0.0.3", {"bpm": 66, "timestamp": 1731650000})), 1)
        self.assertEqual(self.bridge.handle_legacy("10.0.0.3", {"action": "session_start"}), [])
        self.assertEqual(self.bridge.handle_legacy("10.0.0.3", {"bpm": 66, "source": "bridge"}), [])
        self.assertTrue(self.bridge.status()[0]["legacy"])


class UnicornTests(unittest.IsolatedAsyncioTestCase):

    def test_matching_and_default_channel_names(self):
        self.assertTrue(UnicornSource.match({"name": "UN-2021.05.36", "type": "Data", "channel_count": 17}))
        self.assertTrue(UnicornSource.match({"name": "X", "type": "EEG", "channel_count": 8}))
        self.assertFalse(UnicornSource.match({"name": "Smartwatch-HR", "type": "HeartRate", "channel_count": 1}))
        self.assertEqual(UnicornSource.default_labels(8), UNICORN_EEG)
        self.assertEqual(len(UnicornSource.default_labels(17)), 17)
        self.assertEqual(UnicornSource.default_labels(3), ["ch1", "ch2", "ch3"])

    async def test_reads_the_device_stream_for_the_live_view_without_republishing(self):
        info = fake_pylsl.StreamInfo("UN-2021.05.36", "Data", 17, 250.0, "float32", "unicorn-1")
        device = fake_pylsl.StreamOutlet(info)
        hub = LiveHub()
        manager = SourceManager(hub, {"unicorn": UnicornSource})
        try:
            found = UnicornSource.discover()
            self.assertTrue(found[0]["suggested"])
            result = await manager.start("unicorn", {})
            self.assertFalse(result["lsl_outlet"])
            self.assertEqual(result["stream"]["channels"][0]["label"], "Fz")
            for i in range(50):
                device.push_sample([float(i)] * 17, lsl_support.local_clock())
            await asyncio.sleep(0.3)
            self.assertEqual(manager.running["unicorn"].samples, 50)
            with self.assertRaises(SourceError):
                await UnicornSource({"stream": "uid-does-not-exist"}).prepare()
        finally:
            await manager.stop_all()
            del device


if __name__ == "__main__":
    unittest.main()
