import socket
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path

import engine_test_env  # noqa: F401
from labrecorder import (LabRecorderClient, LabRecorderError, RecordingController, make_filename,
                         safe_part, wait_until_complete)


class FakeLabRecorder:

    def __init__(self, reply=b"OK"):
        self.server = socket.socket()
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(5)
        self.port = self.server.getsockname()[1]
        self.commands = []
        self.reply = reply
        self.root = self.template = None
        self.running = True
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while self.running:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            with conn:
                buffer = b""
                while True:
                    data = conn.recv(4096)
                    if not data:
                        break
                    buffer += data
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        self._handle(line.decode())
                        if self.reply:
                            conn.sendall(self.reply)

    def _handle(self, line):
        self.commands.append(line)
        if line.startswith("filename"):
            import re
            options = dict(re.findall(r"\{(\w+):([^}]*)\}", line))
            self.root, self.template = options["root"], options["template"]
        elif line == "start":
            Path(self.root, self.template).write_bytes(b"XDF:" + b"x" * 100)
        elif line == "stop" and self.root:
            with open(Path(self.root, self.template), "ab") as handle:
                handle.write(b"footer")

    def close(self):
        self.running = False
        self.server.close()


class FileNameTests(unittest.TestCase):

    def test_safe_parts_and_unique_names(self):
        self.assertEqual(safe_part("S 001/../x}"), "S_001_.._x")
        name = make_filename("S001", 12, "Run 1", now=datetime(2026, 11, 15, 10, 30, 0))
        self.assertEqual(name, "S001_session12_Run_1_20261115-103000.xdf")
        self.assertEqual(make_filename("", None, "", now=datetime(2026, 1, 2, 3, 4, 5)), "unknown_20260102-030405.xdf")

    def test_filename_command_rejects_braces(self):
        client = LabRecorderClient()
        cmd = client.filename_command(r"C:\Users\Max Muster\lsl_recordings", "a.xdf", "S001", "12", "run1")
        self.assertEqual(cmd, r"filename {root:C:\Users\Max Muster\lsl_recordings} {template:a.xdf} "
                              "{participant:S001} {session:12} {task:run1}")
        with self.assertRaises(LabRecorderError):
            client.filename_command("C:\\{evil}", "a.xdf")


class RemoteControlTests(unittest.TestCase):

    def setUp(self):
        self.fake = FakeLabRecorder()
        self.addCleanup(self.fake.close)
        self.client = LabRecorderClient("127.0.0.1", self.fake.port, timeout=1.0)
        self.root = Path(engine_test_env.TEMP) / f"rec_{time.time_ns()}"

    def test_reachable_and_not_reachable(self):
        self.assertEqual(self.client.reachable(), (True, None))
        closed = socket.socket()
        closed.bind(("127.0.0.1", 0))
        port = closed.getsockname()[1]
        closed.close()
        ok, error = LabRecorderClient("127.0.0.1", port, timeout=0.5).reachable()
        self.assertFalse(ok)
        self.assertTrue(error)
        with self.assertRaises(LabRecorderError):
            LabRecorderClient("127.0.0.1", port, timeout=0.5).send(["start"])

    def test_start_stop_sends_the_commands_and_checks_the_file(self):
        controller = RecordingController()
        started = controller.start(self.client, self.root, "S001", 7, "run1", file_timeout=2.0)
        self.assertTrue(started["file_seen"])
        self.assertTrue(controller.recording)
        self.assertEqual(self.fake.commands[:2], ["update", "select all"])
        self.assertTrue(self.fake.commands[2].startswith("filename {root:"))
        self.assertEqual(self.fake.commands[3], "start")
        self.assertIn("OK", "".join(started["replies"]))
        with self.assertRaises(LabRecorderError):
            controller.start(self.client, self.root, "S001", 7, "run2")
        status = controller.status()
        self.assertTrue(status["recording"])
        self.assertEqual(status["current"]["filename"], started["filename"])

        stopped = controller.stop(self.client, complete_timeout=3.0)
        self.assertEqual(self.fake.commands[-1], "stop")
        self.assertTrue(stopped["exists"])
        self.assertEqual(stopped["size"], len(b"XDF:") + 100 + len(b"footer"))
        self.assertFalse(controller.recording)
        self.assertEqual(controller.status()["last"]["filename"], started["filename"])

    def test_stop_without_known_recording_and_forget(self):
        controller = RecordingController()
        self.assertFalse(controller.stop(self.client)["known"])
        controller.start(self.client, self.root, "S002", None, "", file_timeout=1.0)
        controller.forget()
        self.assertFalse(controller.recording)
        self.assertTrue(controller.status()["last"]["forgotten"])

    def test_silent_labrecorder_is_fine(self):
        silent = FakeLabRecorder(reply=b"")
        self.addCleanup(silent.close)
        replies = LabRecorderClient("127.0.0.1", silent.port).send(["select all"])
        self.assertEqual(replies, [])


class WaitTests(unittest.TestCase):

    def test_wait_until_complete(self):
        path = Path(engine_test_env.TEMP) / "growing.xdf"
        path.write_bytes(b"a")

        def grow():
            for _ in range(3):
                time.sleep(0.1)
                with open(path, "ab") as handle:
                    handle.write(b"b")
        threading.Thread(target=grow).start()
        self.assertEqual(wait_until_complete(path, timeout=3.0, interval=0.2), 4)
        self.assertIsNone(wait_until_complete(Path(engine_test_env.TEMP) / "missing.xdf", timeout=0.3, interval=0.1))


if __name__ == "__main__":
    unittest.main()
