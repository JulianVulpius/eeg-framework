import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import labrecorder_app
import lsl_support


class FakeClient:

    def __init__(self, after=None):
        self.after, self.calls = after, 0

    def reachable(self):
        self.calls += 1
        return (self.after is not None and self.calls > self.after), None


class LabRecorderAppTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="lr_app_"))
        patcher = mock.patch.object(lsl_support, "PROJECT_DIR", self.folder / "projekt")
        patcher.start()
        self.addCleanup(patcher.stop)
        nowhere = str(self.folder / "nirgends")
        patch_env = mock.patch.dict(os.environ, {"ENGINE_LABRECORDER": "", "LABRECORDER_EXE": "", "ProgramFiles": nowhere,
                                                 "ProgramFiles(x86)": nowhere, "LOCALAPPDATA": nowhere})
        patch_env.start()
        self.addCleanup(patch_env.stop)
        home = mock.patch.object(Path, "home", lambda: self.folder / "home")
        home.start()
        self.addCleanup(home.stop)
        self.settings = dict(lsl_support.DEFAULT_SETTINGS)

    def make_exe(self, folder):
        path = Path(folder) / labrecorder_app.EXE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"MZ")
        return path

    def test_found_where_the_setup_and_quickstart_put_it(self):
        self.assertIsNone(labrecorder_app.find(self.settings))
        self.assertFalse(labrecorder_app.info(self.settings)["can_start"])
        exe = self.make_exe(self.folder / "projekt" / "tools" / "LabRecorder")
        self.assertEqual(labrecorder_app.find(self.settings), exe)
        self.assertTrue(labrecorder_app.info(self.settings)["can_start"])

    def test_a_zip_with_one_more_folder_level_and_a_path_of_the_settings(self):
        nested = self.make_exe(self.folder / "projekt" / "tools" / "LabRecorder" / "LabRecorder-1.18.0-Win_amd64")
        self.assertEqual(labrecorder_app.find(self.settings), nested)
        own = self.make_exe(self.folder / "anderswo")
        self.assertEqual(labrecorder_app.find({**self.settings, "labrecorder_path": str(own)}), own)
        self.assertEqual(labrecorder_app.find({**self.settings, "labrecorder_path": str(own.parent)}), own)

    def test_the_configuration_turns_the_remote_control_on_and_names_the_folder(self):
        text = labrecorder_app.build_config({**self.settings, "labrecorder_port": 22399})
        self.assertIn("RCSEnabled=1", text)
        self.assertIn("RCSPort=22399", text)
        root = str(lsl_support.recording_dir(self.settings)).replace("\\", "/")
        self.assertIn(f'StudyRoot="{root}"', text)
        path = labrecorder_app.write_config(self.settings)
        self.assertEqual(path.read_text(encoding="utf-8"), labrecorder_app.build_config(self.settings))
        self.assertEqual(path.parent, lsl_support.SETTINGS_FILE.parent)

    def test_start_runs_labrecorder_with_its_configuration_and_waits_for_the_answer(self):
        exe = self.make_exe(self.folder / "projekt" / "tools" / "LabRecorder")
        started = []
        result = labrecorder_app.start(FakeClient(after=3), self.settings,
                                       popen=lambda cmd, **kw: started.append((cmd, kw)), sleep=lambda s: None)
        self.assertEqual(result, {"started": True, "already": False, "reachable": True, "app": str(exe)})
        command, options = started[0]
        self.assertEqual(command[:2], [str(exe), "-c"])
        self.assertEqual(Path(command[2]), labrecorder_app.config_file())
        self.assertEqual(options["cwd"], str(exe.parent))

    def test_nothing_is_started_twice_on_another_computer_or_without_labrecorder(self):
        ran = []
        popen = lambda cmd, **kw: ran.append(cmd)          # noqa: E731
        self.assertTrue(labrecorder_app.start(FakeClient(after=0), self.settings, popen=popen)["already"])
        with self.assertRaises(RuntimeError):
            labrecorder_app.start(FakeClient(), {**self.settings, "labrecorder_host": "192.168.1.20"}, popen=popen)
        with self.assertRaises(RuntimeError):
            labrecorder_app.start(FakeClient(), self.settings, popen=popen)
        self.assertEqual(ran, [])

    def test_the_settings_keep_a_path_and_refuse_nonsense(self):
        settings, errors = lsl_support.clean_settings({"labrecorder_path": '"C:\\LabRecorder\\LabRecorder.exe"'})
        self.assertEqual((settings["labrecorder_path"], errors), ("C:\\LabRecorder\\LabRecorder.exe", {}))
        _settings, errors = lsl_support.clean_settings({"labrecorder_path": "a\nb"})
        self.assertIn("labrecorder_path", errors)

    @unittest.skipUnless(sys.platform.startswith("win"), "Windows only")
    def test_started_detached_on_windows(self):
        self.make_exe(self.folder / "projekt" / "tools" / "LabRecorder")
        seen = []
        labrecorder_app.start(FakeClient(after=1), self.settings, popen=lambda cmd, **kw: seen.append(kw), sleep=lambda s: None)
        self.assertTrue(seen[0]["creationflags"])


if __name__ == "__main__":
    unittest.main()
