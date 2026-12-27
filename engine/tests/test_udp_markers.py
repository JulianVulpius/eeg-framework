import asyncio
import json
import os
import socket
import unittest
from unittest import mock

import engine_test_env  # noqa: F401
import lsl_api
import preflight
import lsl_support
import stimuli_player_sync
import udp_markers


class FakeClient:
    host = "127.0.0.1"


class FakeRequest:
    client = FakeClient()
    headers = {"origin": "http://localhost:5173"}

    def __init__(self, body=None):
        self.body = body or {}

    async def json(self):
        return self.body


class FakeSocket(FakeRequest):

    def __init__(self, messages):
        super().__init__()
        self.messages = list(messages)
        self.sent = []

    async def accept(self):
        pass

    async def receive(self):
        if not self.messages:
            return {"type": "websocket.disconnect", "code": 1000}
        message = self.messages.pop(0)
        if callable(message):
            await message()
            return await self.receive()
        return {"type": "websocket.receive", "text": json.dumps(message)}

    async def send_json(self, data):
        self.sent.append(data)


class Receiver:

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(2.0)
        self.port = self.sock.getsockname()[1]

    def read(self):
        return self.sock.recv(1024).decode("utf-8")

    def close(self):
        self.sock.close()


class MarkerTargetTests(unittest.TestCase):

    def setUp(self):
        self.receiver = Receiver()
        self.addCleanup(self.receiver.close)
        self.addCleanup(self.reset)

    def reset(self):
        lsl_support.save_settings(lsl_support.clean_settings({})[0])
        stimuli_player_sync.open_udp_markers()

    def test_the_standard_stays_the_unicorn_recorder_on_this_computer(self):
        settings, errors = lsl_support.clean_settings({})
        self.assertEqual(errors, {})
        self.assertEqual((settings["udp_markers"], settings["udp_host"], settings["udp_port"]), (True, "127.0.0.1", 1000))
        self.assertEqual(udp_markers.UdpMarkers().target, "127.0.0.1:1000")

    def test_the_environment_variables_of_version_1_still_set_the_standard(self):
        with mock.patch.dict(os.environ, {"TRIGGER_UDP_HOST": "192.168.1.30", "TRIGGER_UDP_PORT": "5005"}):
            self.assertEqual((udp_markers.env_host(), udp_markers.env_port()), ("192.168.1.30", 5005))
        with mock.patch.dict(os.environ, {"TRIGGER_UDP_PORT": "not a number"}):
            self.assertEqual(udp_markers.env_port(), 1000)

    def test_nonsense_is_refused_with_the_field(self):
        _settings, errors = lsl_support.clean_settings({"udp_host": "a b;", "udp_port": 70000})
        self.assertEqual(set(errors), {"udp_host", "udp_port"})

    def test_markers_arrive_at_the_chosen_port_and_stop_when_switched_off(self):
        sender = udp_markers.UdpMarkers()
        self.assertTrue(sender.configure(True, "127.0.0.1", self.receiver.port))
        self.assertEqual(sender.send("S7"), (True, None))
        self.assertEqual(self.receiver.read(), "S7")
        sender.configure(False, "127.0.0.1", self.receiver.port)
        self.assertEqual(sender.target, "")
        self.assertEqual(sender.send("S8"), (True, None))
        self.receiver.sock.settimeout(0.2)
        with self.assertRaises(TimeoutError):
            self.receiver.read()

    def test_an_unknown_computer_is_an_error_and_not_a_silent_loss(self):
        sender = udp_markers.UdpMarkers()
        with mock.patch.object(udp_markers.socket, "getaddrinfo", side_effect=OSError("unknown host")):
            self.assertFalse(sender.configure(True, "labpc-9", 1000))
        ok, error = sender.send("1")
        self.assertFalse(ok)
        self.assertIn("labpc-9", error)

    def test_saving_in_the_app_changes_the_running_engine(self):
        target = f"127.0.0.1:{self.receiver.port}"

        async def switch_off():
            await lsl_api.lsl_settings(FakeRequest({"udp_markers": False}))

        async def scenario():
            saved = await lsl_api.lsl_settings(FakeRequest({"udp_host": "127.0.0.1", "udp_port": self.receiver.port}))
            self.assertEqual(saved["udp"]["target"], target)
            ws = FakeSocket([{"type": "trigger", "id": "a", "trigger_value": "42", "description": "Test"}, switch_off,
                             {"type": "trigger", "id": "b", "trigger_value": "43"}])
            await stimuli_player_sync.trigger_socket(ws)
            return ws.sent, await lsl_api.lsl_status(FakeRequest())

        with mock.patch.object(stimuli_player_sync, "_log_trigger") as log:
            (hello, first, second), status = asyncio.run(scenario())
        self.assertEqual(hello["udp_target"], target)
        self.assertEqual((first["ok"], first["udp"]), (True, "sent"))
        self.assertEqual(self.receiver.read(), "42")
        self.assertEqual((second["ok"], second["udp"], second["error"]), (True, "off", None))
        self.assertEqual([call.args[0]["udp_ok"] for call in log.call_args_list], [True, "off"])
        self.assertFalse(status["settings"]["udp_markers"])

    def test_without_udp_a_lost_lsl_marker_is_reported(self):
        udp_markers.udp_markers.configure(False, "127.0.0.1", 1000)
        with mock.patch.object(type(lsl_support.markers), "active", new_callable=mock.PropertyMock, return_value=True):
            ok, error = stimuli_player_sync.marker_result(True, None, None)
            self.assertFalse(ok)
            self.assertIn("LSL", error)
            self.assertEqual(stimuli_player_sync.marker_result(True, None, 12.5), (True, None))


class ForeignStreamTests(unittest.TestCase):

    def checks_of(self, streams):
        with mock.patch.object(lsl_support, "resolve_streams", return_value=streams), \
                mock.patch.object(lsl_support, "hostname", return_value="LAB-A"):
            return asyncio.run(preflight.preflight({}))["checks"]

    def check(self, hosts):
        streams = [{"name": f"S{i}", "type": "EEG", "source_id": f"s{i}", "hostname": host} for i, host in enumerate(hosts)]
        return [c for c in self.checks_of(streams) if c["key"] == "foreign"]

    def test_a_test_signal_is_no_eeg_of_a_person(self):
        stream = {"name": "S", "type": "EEG", "hostname": "LAB-A"}
        test, cap = {**stream, "source_id": "eegframework-testsignal-x"}, {**stream, "source_id": "UN-2021"}
        for streams, expected in (([test], ("eeg_test_only", "warn")), ([test, cap], ("eeg", "ok")), ([], ("eeg", "warn"))):
            with self.subTest(expected):
                self.assertEqual([(c["key"], c["level"]) for c in self.checks_of(streams) if c["key"].startswith("eeg")], [expected])

    def test_streams_of_another_computer_are_named_before_the_recording(self):
        found = self.check(["lab-a", "LAB-B"])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["level"], "warn")
        self.assertEqual(found[0]["params"]["names"], "S1 (LAB-B)")

    def test_own_streams_give_no_warning(self):
        self.assertEqual(self.check(["LAB-A", "lab-a", ""]), [])


if __name__ == "__main__":
    unittest.main()
