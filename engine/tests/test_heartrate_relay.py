import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest import mock

from fastapi import WebSocketDisconnect

import engine_test_env  # noqa: F401
import heartrate_relay
import lsl_api
import lsl_support
import preflight
from sources.smartwatch import bridge
from test_access import APP, TABLET, lan_mode
from test_udp_markers import FakeSocket


class Device(FakeSocket):

    def __init__(self, *messages, host="192.168.1.77", origin=None):
        super().__init__(messages)
        self.client = SimpleNamespace(host=host)
        self.headers = {"origin": origin} if origin else {}

    async def send_text(self, text):
        self.sent.append(json.loads(text))

    def errors(self):
        return [message.get("code") for message in self.sent if message["type"] == "error"]


class GoneDevice(Device):

    async def send_json(self, data):
        if data["type"] == "welcome" and self.sent:
            raise WebSocketDisconnect(1006)
        await super().send_json(data)


class StuckPage(Device):

    async def send_text(self, text):
        await asyncio.sleep(3600)


class CountingPage(Device):

    async def send_text(self, text):
        self.sent.append(lsl_api.manager.running["smartwatch"].samples)


def without_sender(messages):
    return [{key: value for key, value in message.items() if key != "sender"} for message in messages]


class HeartratePageTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        bridge.connections.clear()
        self.page = Device(host="127.0.0.1")
        await heartrate_relay.manager.connect(self.page)
        self.addCleanup(heartrate_relay.manager.disconnect, self.page)
        self.addAsyncCleanup(lsl_api.manager.stop_all)

    async def bridge(self, **config):
        await lsl_api.manager.start("smartwatch", config)
        await asyncio.sleep(0)
        self.assertTrue(bridge.active)

    async def watch(self, *messages):
        device = Device(*messages)
        await lsl_api.biomarker_socket(device)
        return device

    async def test_a_device_without_the_code_never_reaches_the_page(self):
        await self.bridge(pairing="code")
        stranger = await self.watch({"type": "sample", "value": 187}, {"value": 188}, {"type": "samples", "items": [{"value": 189}]})
        self.assertEqual(stranger.errors(), ["PAIRING_REQUIRED"] * 3)
        guesser = await self.watch({"type": "hello", "code": "wrong"}, {"type": "sample", "value": 190})
        self.assertEqual(guesser.errors(), ["WRONG_CODE", "PAIRING_REQUIRED"])
        await heartrate_relay.websocket_endpoint(Device({"bpm": 199}))
        self.assertEqual(self.page.sent, [])
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 0)

    async def warnings(self):
        with mock.patch.object(lsl_support, "resolve_streams", return_value=[]):
            return [check["key"] for check in (await preflight.preflight(lsl_api.manager.running))["checks"] if check["level"] == "warn"]

    async def test_a_watch_that_sends_while_its_source_is_off_is_named_before_the_recording(self):
        watch = bridge.connect("192.168.1.77")
        self.assertNotIn("smartwatch_off", await self.warnings())
        bridge.handle(watch, {"type": "sample", "value": 61})
        self.assertIn("smartwatch_off", await self.warnings())
        await self.bridge()
        self.assertNotIn("smartwatch_off", await self.warnings())

    async def test_a_page_that_no_longer_reads_does_not_hold_up_the_values(self):
        await self.bridge()
        stuck, healthy = StuckPage(host="127.0.0.1"), CountingPage(host="127.0.0.1")
        for page in (stuck, healthy):
            await heartrate_relay.manager.connect(page)
            self.addCleanup(heartrate_relay.manager.disconnect, page)
        with mock.patch.object(heartrate_relay, "SLOW_PAGE_S", 0.01):
            await asyncio.wait_for(heartrate_relay.websocket_endpoint(Device({"bpm": 70}, {"bpm": 71})), 1)
            await asyncio.wait_for(self.watch({"type": "sample", "value": 72}), 1)
        self.assertEqual(healthy.sent, [1, 2, 3], "a value is in the stream before a page hears of it")
        self.assertNotIn(stuck, heartrate_relay.manager.active_connections)

    async def test_values_of_a_watch_that_hangs_up_at_once_are_kept(self):
        await self.bridge()
        await lsl_api.biomarker_socket(GoneDevice({"type": "hello", "device": "Watch"}, {"type": "sample", "value": 61},
                                                  {"type": "samples", "items": [{"value": 62}, {"value": 63}]}))
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 3)
        staying = await self.watch(lambda: asyncio.sleep(0))
        self.assertEqual([message["type"] for message in staying.sent], ["welcome", "ping"], "the clocks are compared at once")

    async def test_the_paired_watch_reaches_the_page_and_the_source(self):
        await self.bridge(pairing="code")
        watch = await self.watch({"type": "hello", "code": bridge.pairing_code}, {"type": "sample", "value": 61, "ts": 1700000000500},
                                 {"type": "samples", "items": [{"value": 62}, {"value": 63}]})
        self.assertEqual(watch.errors(), [])
        self.assertEqual(without_sender(self.page.sent), [{"bpm": 61, "source": "bridge", "timestamp": 1700000000.5},
                                                          {"bpm": 62, "source": "bridge"}, {"bpm": 63, "source": "bridge"}])
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 3)

    async def test_without_a_code_every_device_of_the_lab_reaches_the_page(self):
        await self.bridge()
        await self.watch({"type": "sample", "value": 70})
        await heartrate_relay.websocket_endpoint(Device({"bpm": 71}))
        self.assertEqual(without_sender(self.page.sent), [{"bpm": 70, "source": "bridge"}, {"bpm": 71}])

    async def test_the_page_can_tell_two_devices_apart(self):
        await self.watch({"type": "samples", "items": [{"value": 61}, {"value": 62}]})
        await heartrate_relay.websocket_endpoint(Device({"bpm": 118}, "no json", {"bpm": 119}))
        first, second, third, unreadable, fourth = self.page.sent
        self.assertEqual((first["sender"], third["sender"]), (second["sender"], fourth["sender"]))
        self.assertNotEqual(first["sender"], third["sender"])
        self.assertEqual(unreadable, "no json")

    async def test_only_a_heart_rate_is_called_bpm(self):
        await self.bridge(lsl_type="EDA", unit="uS", channels="eda")
        await self.watch({"type": "sample", "value": 0.42})
        self.assertEqual(without_sender(self.page.sent), [{"kind": "EDA", "value": 0.42, "source": "bridge"}])

    async def test_another_signal_reaches_the_page_but_never_the_pulse_stream(self):
        await self.bridge()
        await heartrate_relay.websocket_endpoint(Device({"kind": "EDA", "value": 3.21}, {"signal": "temp", "value": 36.5}))
        self.assertEqual([message.get("value") for message in self.page.sent], [3.21, 36.5])
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 0)
        self.assertEqual(bridge.status()[0]["rejected"], 2)
        await heartrate_relay.websocket_endpoint(Device({"value": 70}, {"kind": "hr", "value": 71}, {"kind": "EDA", "bpm": 72}))
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 3)

    async def test_the_stream_of_another_signal_takes_only_its_own_kind(self):
        await self.bridge(lsl_type="EDA", unit="uS", channels="eda")
        await heartrate_relay.websocket_endpoint(Device({"kind": "EDA", "value": 3.21}, {"value": 3.3}, {"kind": "HR", "value": 70}))
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 2)

    async def test_the_stream_other_takes_every_kind(self):
        await self.bridge(lsl_type="Other", unit="C", channels="temperature")
        await heartrate_relay.websocket_endpoint(Device({"kind": "TEMP", "value": 36.5}, {"kind": "RESP", "value": 14}))
        self.assertEqual(lsl_api.manager.running["smartwatch"].samples, 2)

    async def test_a_foreign_page_cannot_read_the_pulse(self):
        with lan_mode():
            tablet, visitor, script = (Device(host=TABLET, origin=origin) for origin in (APP, "https://evil.example", None))
            for reader in (tablet, visitor, script):
                await heartrate_relay.manager.connect(reader)
                self.addCleanup(heartrate_relay.manager.disconnect, reader)
            await heartrate_relay.manager.broadcast('{"bpm": 64}')
        self.assertEqual([len(reader.sent) for reader in (tablet, visitor, script)], [1, 0, 0])


if __name__ == "__main__":
    unittest.main()
