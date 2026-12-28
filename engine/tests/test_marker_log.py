import asyncio
import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import lsl_support
import stimuli_player_sync
from fake_pylsl import StreamInlet
from labrecorder import recorder
from test_udp_markers import FakeSocket
from udp_markers import udp_markers

START = {"type": "trigger", "id": "m1", "trigger_value": "11", "description": "Start: Gesicht, links",
         "client_ts": 1700000000123.5, "session_id": 7, "run_id": 42}
END = {"type": "trigger", "id": "m2", "trigger_value": "12", "description": "End: Gesicht, links",
       "client_ts": 1700000001623.5, "session_id": 7, "run_id": 42}


def send(*messages):
    ws = FakeSocket(messages)
    asyncio.run(stimuli_player_sync.trigger_socket(ws))
    return ws.sent[1:]


class MarkerLogTests(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="engine_log_")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "logs"
        patcher = mock.patch.object(stimuli_player_sync, "LOG_DIR", self.folder)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(stimuli_player_sync.open_udp_markers)
        self.addCleanup(lsl_support.markers.close)
        lsl_support.markers.close()
        udp_markers.configure(True, "127.0.0.1", 9)
        udp = mock.patch.object(udp_markers, "send", return_value=(True, None))
        udp.start()
        self.addCleanup(udp.stop)

    def rows(self, name=None):
        path = self.folder / name if name else next(self.folder.glob("*.csv"))
        with open(path, newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    def test_every_sent_marker_is_a_full_line_of_the_log(self):
        first, second = send(START, END)
        self.assertEqual((first["ok"], second["ok"]), (True, True))
        self.assertEqual(len(list(self.folder.iterdir())), 1)
        lines = self.rows()
        self.assertEqual([line["engine_wall_ns"] for line in lines], [first["engine_wall_ns"], second["engine_wall_ns"]])
        self.assertLess(int(lines[0]["engine_mono_ns"]), int(lines[1]["engine_mono_ns"]))
        kept = ("trigger_id", "trigger_value", "description", "session_id", "run_id", "client_ts_ms", "udp_ok", "lsl_time", "error")
        self.assertEqual([[line[key] for key in kept] for line in lines], [
            ["m1", "11", "Start: Gesicht, links", "7", "42", "1700000000123.5", "True", "", ""],
            ["m2", "12", "End: Gesicht, links", "7", "42", "1700000001623.5", "True", "", ""]])

    def test_only_a_marker_is_sent_whatever_else_comes_in(self):
        answers = send({"type": "ping", "client_ts": 5}, {"type": "trigger", "id": "x"}, {"type": "stop", "trigger_value": "9"}, ["11"],
                       {"id": "m3", "trigger_value": "13"})
        self.assertEqual([answer["type"] for answer in answers[:4]], ["pong", "error", "error", "error"])
        self.assertEqual((answers[4]["ok"], [line["trigger_value"] for line in self.rows()]), (True, ["13"]))

    def test_a_udp_failure_is_told_and_logged(self):
        with mock.patch.object(udp_markers, "send", return_value=(False, "network is down")):
            ack, = send(START)
        self.assertEqual((ack["id"], ack["ok"], ack["udp"], ack["error"]), ("m1", False, "failed", "network is down"))
        line, = self.rows()
        self.assertEqual((line["trigger_value"], line["udp_ok"], line["error"]), ("11", "False", "network is down"))

    def test_the_answer_and_the_log_carry_the_time_of_the_lsl_sample(self):
        self.assertTrue(lsl_support.markers.open("Test-Marker"))
        first, second = send(START, END)
        samples = lsl_support.markers.outlet.samples
        self.assertEqual([value for value, _time in samples], [["11"], ["12"]])
        self.assertEqual([first["lsl_time"], second["lsl_time"]], [time for _value, time in samples])
        self.assertEqual([line["lsl_time"] for line in self.rows()], [f"{time:.6f}" for _value, time in samples])

    def test_a_lost_lsl_marker_is_reported_although_udp_went_out(self):
        self.assertTrue(lsl_support.markers.open("Test-Marker"))
        with mock.patch.object(lsl_support.markers.outlet, "push_sample", side_effect=RuntimeError("stream gone")):
            ack, = send(START)
        self.assertEqual((ack["ok"], ack["udp"], ack["lsl_time"]), (False, "sent", None))
        self.assertIn("stream gone", ack["error"])
        line, = self.rows()
        self.assertEqual((line["udp_ok"], line["lsl_time"]), ("True", ""))
        self.assertIn("LSL", line["error"])

    def test_a_marker_nobody_records_is_reported_only_while_a_recording_runs(self):
        self.assertTrue(lsl_support.markers.open("Test-Marker"))
        self.assertTrue(send(START)[0]["ok"])
        self.assertIs(lsl_support.status()["markers"]["heard"], False)
        with mock.patch.object(recorder, "state", {"filename": "P1.xdf"}):
            unheard, = send(START)
            inlet = StreamInlet(lsl_support.markers.outlet.info_obj)
            heard, = send(END)
            lsl_support.markers.close()
            without_lsl, = send(END)
        self.assertEqual((unheard["ok"], unheard["udp"], unheard["error"]), (False, "sent", "LSL: nobody records the marker stream"))
        self.assertIsNotNone(unheard["lsl_time"])
        self.assertEqual((heard["ok"], heard["error"], inlet.pull_chunk()[0]), (True, None, [["12"]]))
        self.assertTrue(without_lsl["ok"])
        self.assertEqual([line["error"] for line in self.rows()], ["", "LSL: nobody records the marker stream", "", ""])

    def test_a_file_with_an_older_header_stays_as_it_is(self):
        old = stimuli_player_sync._log_path()
        self.folder.mkdir(parents=True)
        content = b"engine_time_iso,trigger_value,description\r\n2026-01-02T08:00:00,1,Start\r\n"
        old.write_bytes(content)
        send(START)
        send(END)
        self.assertEqual(old.read_bytes(), content)
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()), sorted([old.name, f"{old.stem}_2.csv"]))
        self.assertEqual([line["trigger_value"] for line in self.rows(f"{old.stem}_2.csv")], ["11", "12"])

    def test_a_marker_goes_out_even_if_the_log_cannot_be_written(self):
        self.folder.write_bytes(b"a file instead of the folder")
        ack, = send(START)
        self.assertTrue(ack["ok"])
        self.assertIn("trigger log not written", ack["log_error"])


if __name__ == "__main__":
    unittest.main()
