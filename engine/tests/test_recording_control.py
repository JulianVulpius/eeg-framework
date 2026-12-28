import asyncio
import json
import queue
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import awake
import labrecorder
import lsl_api
from labrecorder import LabRecorderClient, LabRecorderError, RecordingController, wait_until_complete


class LabRecorder(LabRecorderClient):

    def __init__(self, root, writes=True, meet=1):
        super().__init__()
        self.root, self.writes = Path(root), writes
        self.meeting = threading.Barrier(meet)
        self.commands = []

    def send(self, commands, pause_after_update=1.5):
        try:
            self.meeting.wait(0.3)
        except threading.BrokenBarrierError:
            pass
        self.commands += commands
        name = next((c.split("{template:")[1].split("}")[0] for c in commands if c.startswith("filename")), None)
        if name and self.writes:
            (self.root / name).write_bytes(b"XDF:")
        return ["OK"]


def together(*calls):
    results = []

    def run(call):
        try:
            results.append(call())
        except LabRecorderError as exc:
            results.append(exc)
    threads = [threading.Thread(target=run, args=(call,)) for call in calls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


class RecordingControlTests(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="engine_rec_")
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.controller = RecordingController()

    def test_a_recording_without_a_file_is_told_at_once(self):
        lab = LabRecorder(self.root, writes=False)
        started = self.controller.start(lab, self.root, "S001", 7, file_timeout=0)
        self.assertIs(started["file_seen"], False)
        self.assertIsNone(self.controller.status()["current"]["size"])
        stopped = self.controller.stop(lab, complete_timeout=0)
        self.assertEqual((stopped["known"], stopped["exists"], stopped["size"]), (True, False, None))

    def test_a_recording_with_a_file_says_so(self):
        started = self.controller.start(LabRecorder(self.root), self.root, "S001", 7, file_timeout=0)
        self.assertIs(started["file_seen"], True)
        self.assertEqual(self.controller.status()["current"]["size"], 4)

    def test_the_end_waits_until_the_file_stops_growing(self):
        path = Path(self.root) / "a.xdf"
        path.write_bytes(b"")
        sizes = iter([b"", b"", b"ab", b"abcd"])

        def grow(_seconds):
            content = next(sizes, None)
            if content is not None:
                path.write_bytes(content)
        with mock.patch("labrecorder.time.sleep", side_effect=grow) as slept:
            self.assertEqual(wait_until_complete(path, timeout=5), 4)
        self.assertEqual(slept.call_count, 6)
        self.assertIsNone(wait_until_complete(Path(self.root) / "weg.xdf", timeout=0))

    def test_the_length_of_the_recording_is_told_at_the_end(self):
        lab = LabRecorder(self.root)
        with mock.patch("labrecorder.time.monotonic", return_value=100.0):
            self.controller.start(lab, self.root, "S001", 7, file_timeout=0)
        with mock.patch("labrecorder.time.monotonic", return_value=161.26):
            stopped = self.controller.stop(lab, complete_timeout=0)
        self.assertEqual((stopped["duration_s"], stopped["size"], stopped["known"]), (61.3, 4, True))

    def test_a_new_engine_still_knows_the_recording(self):
        note, lab = Path(self.root) / "recording.json", LabRecorder(self.root)
        started = RecordingController(note).start(lab, self.root, "S001", 7, file_timeout=0)
        restarted = RecordingController(note)
        with self.assertRaisesRegex(LabRecorderError, started["filename"]):
            restarted.start(lab, self.root, "S002", 8, file_timeout=0)
        stopped = restarted.stop(lab, complete_timeout=0)
        self.assertEqual((stopped["known"], stopped["filename"], stopped["session_id"]), (True, started["filename"], 7))
        self.assertFalse(RecordingController(note).recording)
        for damaged in ("{", '{"started_at": "2026-12-27T10:00:00"}'):
            note.write_text(damaged, encoding="utf-8")
            self.assertFalse(RecordingController(note).recording, "a damaged note never keeps the engine from working")

    def test_an_engine_that_starts_forgets_a_recording_that_cannot_run_any_more(self):
        lab, now = LabRecorder(self.root), time.monotonic()
        started = RecordingController(Path(self.root) / "recording.json").start(lab, self.root, "S001", 7, file_timeout=0)
        long_ago = (datetime.now() - timedelta(hours=20)).isoformat(timespec="seconds")
        held, days = mock.Mock(side_effect=PermissionError), 3 * 86400.0
        for name, there, uptime, change, rename, kept in (
                ("only the engine was gone", True, now, {}, None, True),
                ("LabRecorder is closed", False, now, {}, None, False),
                ("the computer was off", True, 60.0, {"started_at": long_ago}, None, False),
                ("LabRecorder on another computer", False, 60.0, {"started_at": long_ago, "local": False}, None, True),
                ("Windows with fast startup was off", True, days, {"started_at": long_ago}, mock.Mock(), False),
                ("Windows, only the engine was gone", True, days, {"started_at": long_ago}, held, True)):
            with self.subTest(name), mock.patch.object(lab, "reachable", return_value=(there, None)), \
                    mock.patch.object(awake, "WINDOWS", rename is not None), mock.patch.object(labrecorder.os, "rename", rename), \
                    mock.patch.object(awake, "tell_windows"):
                note = Path(self.root) / "again.json"
                note.write_text(json.dumps({**started, **change}), encoding="utf-8")
                with mock.patch.object(labrecorder.time, "monotonic", return_value=uptime):
                    again = RecordingController(note)
                with mock.patch.object(lsl_api, "recorder", again), mock.patch.object(lsl_api, "lab_client", return_value=lab):
                    asyncio.run(lsl_api.startup())
                    asyncio.run(lsl_api.shutdown())
                self.assertEqual((again.recording, note.exists()), (kept, kept))
        self.assertTrue(Path(started["path"]).is_file(), "the file of the recording stays")

    def test_a_recording_that_could_not_be_stopped_stays_known(self):
        lab = LabRecorder(self.root)
        started = self.controller.start(lab, self.root, "S001", 7, file_timeout=0)
        with mock.patch.object(lab, "send", side_effect=LabRecorderError("away")), self.assertRaises(LabRecorderError):
            self.controller.stop(lab, complete_timeout=0)
        self.assertEqual(self.controller.status()["current"]["filename"], started["filename"])
        self.assertIs(self.controller.stop(lab, complete_timeout=0)["known"], True)

    def test_the_computer_stays_awake_as_long_as_a_recording_runs_also_after_a_restart(self):
        told, lab, note = queue.Queue(), LabRecorder(self.root), Path(self.root) / "recording.json"
        hold, free = 0x80000003, 0x80000000
        with mock.patch.object(awake, "tell_windows", lambda state: told.put((state, threading.get_ident()))):
            first = RecordingController(note)
            first.start(lab, self.root, "S001", 7, file_timeout=0)
            state, thread = told.get(timeout=5)
            self.assertEqual(state, hold)
            with mock.patch.object(lab, "send", side_effect=LabRecorderError("away")), self.assertRaises(LabRecorderError):
                first.stop(lab, complete_timeout=0)
            restarted = RecordingController(note)
            self.assertEqual(told.get(timeout=5)[0], hold)
            restarted.forget()
            self.assertEqual(told.get(timeout=5)[0], free)
            self.assertTrue(told.empty(), "a recording that could not be stopped still keeps the computer awake")
            first.stop(lab, complete_timeout=0)
            self.assertEqual(told.get(timeout=5), (free, thread), "Windows takes the wish back only from the same thread")

    def test_only_windows_is_told_to_stay_awake(self):
        with mock.patch.object(awake.ctypes, "windll", create=True) as windll:
            for windows, wishes in ((False, []), (True, [0x80000003])):
                with mock.patch.object(awake, "WINDOWS", windows):
                    awake.tell_windows(0x80000003)
                calls = windll.kernel32.SetThreadExecutionState.call_args_list
                self.assertEqual([call.args[0].value for call in calls], wishes)

    def test_two_starts_at_the_same_time_make_one_recording(self):
        lab = LabRecorder(self.root, meet=2)
        results = together(*(lambda who=who: self.controller.start(lab, self.root, who, 1, file_timeout=0) for who in ("A", "B")))
        started = [r for r in results if isinstance(r, dict)]
        refused = [r for r in results if isinstance(r, LabRecorderError)]
        self.assertEqual((len(started), len(refused)), (1, 1))
        self.assertIn(started[0]["filename"], str(refused[0]))
        self.assertEqual(lab.commands.count("start"), 1)
        self.assertEqual([path.name for path in Path(self.root).iterdir()], [started[0]["filename"]])

    def test_two_stops_at_the_same_time_hand_over_the_file_once(self):
        self.controller.start(LabRecorder(self.root), self.root, "A", 1, file_timeout=0)
        lab = LabRecorder(self.root, meet=2)
        results = together(*(lambda: self.controller.stop(lab, complete_timeout=0) for _ in range(2)))
        self.assertEqual(sorted(r["known"] for r in results), [False, True])


if __name__ == "__main__":
    unittest.main()
