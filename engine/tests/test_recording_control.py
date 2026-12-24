import tempfile
import threading
import unittest
from pathlib import Path

import engine_test_env  # noqa: F401
from labrecorder import LabRecorderClient, LabRecorderError, RecordingController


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
