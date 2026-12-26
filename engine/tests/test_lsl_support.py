import os
import unittest
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import lsl_support
from sources.base import StreamSpec


class SettingsTests(unittest.TestCase):

    def test_defaults_and_validation(self):
        settings, errors = lsl_support.clean_settings({})
        self.assertEqual(errors, {})
        self.assertEqual(settings["mode"], "local")
        self.assertEqual(settings["labrecorder_port"], 22345)
        settings, errors = lsl_support.clean_settings({
            "mode": "lab", "known_peers": "192.168.1.20, labpc-2\n10.0.0.5;192.168.1.20",
            "labrecorder_port": "22346"})
        self.assertEqual(errors, {})
        self.assertEqual(settings["known_peers"], ["192.168.1.20", "labpc-2", "10.0.0.5"])
        self.assertEqual(settings["labrecorder_port"], 22346)

    def test_invalid_values_are_reported(self):
        _settings, errors = lsl_support.clean_settings({
            "mode": "internet", "known_peers": ["ok-host", "bad host;rm", "{x}"], "labrecorder_port": 0,
            "labrecorder_host": "a b"})
        self.assertEqual(set(errors), {"mode", "known_peers", "labrecorder_port", "labrecorder_host"})

    def test_save_and_load_round_trip(self):
        settings, _ = lsl_support.clean_settings({"mode": "lab", "known_peers": ["10.0.0.7"]})
        lsl_support.save_settings(settings)
        try:
            self.assertEqual(lsl_support.load_settings()["known_peers"], ["10.0.0.7"])
        finally:
            lsl_support.save_settings(lsl_support.clean_settings({})[0])

    def test_broken_settings_file_falls_back_to_defaults(self):
        Path(lsl_support.SETTINGS_FILE).write_text("{not json", encoding="utf-8")
        self.assertEqual(lsl_support.load_settings()["mode"], "local")


class CfgTests(unittest.TestCase):

    def test_local_mode_only_this_computer(self):
        text = lsl_support.build_cfg("local", ["10.0.0.9"])
        self.assertIn("ResolveScope = machine", text)
        self.assertIn("KnownPeers = {127.0.0.1}", text)
        self.assertNotIn("10.0.0.9", text)
        self.assertTrue(text.startswith(lsl_support.CFG_MARKER))

    def test_lab_mode_lists_the_known_computers(self):
        text = lsl_support.build_cfg("lab", ["192.168.1.20", "labpc-2"])
        self.assertIn("ResolveScope = site", text)
        self.assertIn("KnownPeers = {127.0.0.1, 192.168.1.20, labpc-2}", text)

    def test_cfg_written_at_start_and_lslapicfg_points_to_it(self):
        self.assertTrue(Path(lsl_support.CFG_FILE).exists())
        self.assertEqual(os.environ.get("LSLAPICFG"), str(lsl_support.CFG_FILE))
        self.assertIn("; mode: local", Path(lsl_support.CFG_FILE).read_text(encoding="utf-8"))

    def test_user_wide_file_only_when_switched_on_and_never_overwrites_foreign_files(self):
        user_cfg = Path(engine_test_env.TEMP) / "home" / "lsl_api" / "lsl_api.cfg"
        with mock.patch.object(lsl_support, "USER_CFG_FILE", user_cfg):
            settings, _ = lsl_support.clean_settings({"mode": "lab", "known_peers": ["10.1.1.1"], "user_cfg": True})
            user_cfg.parent.mkdir(parents=True, exist_ok=True)
            user_cfg.write_text("[lab]\nKnownPeers = {foreign}\n", encoding="utf-8")
            result = lsl_support.write_cfg(settings)
            self.assertEqual(result["user_cfg_file"], str(user_cfg))
            self.assertIn("; mode: lab", user_cfg.read_text(encoding="utf-8"))
            backups = [p for p in user_cfg.parent.iterdir() if "before-eeg-framework" in p.name]
            self.assertEqual(len(backups), 1)
            settings["user_cfg"] = False
            lsl_support.write_cfg(settings)
            self.assertFalse(user_cfg.exists())
            lsl_support.write_cfg(lsl_support.clean_settings({})[0])


class MarkerAndStreamTests(unittest.TestCase):

    def test_marker_stream_pushes_with_lsl_time(self):
        outlet = lsl_support.MarkerOutlet()
        self.assertIsNone(outlet.push("1"))
        self.assertTrue(outlet.open("EEGFramework-Markers"))
        before = lsl_support.local_clock()
        ts = outlet.push(17)
        self.assertGreaterEqual(ts, before)
        self.assertEqual(outlet.outlet.samples[-1], (["17"], ts))
        self.assertEqual(outlet.status()["pushed"], 1)
        streams = lsl_support.resolve_streams(0.2)
        marker = [s for s in streams if s["source_id"] == outlet.source_id][0]
        self.assertEqual((marker["type"], marker["channel_format"], marker["nominal_srate"]), ("Markers", "string", 0.0))
        self.assertEqual(streams[0]["type"], "Markers")
        outlet.close()

    def test_outlet_with_channel_labels_and_duplicate_flag(self):
        spec = StreamSpec("Dup", "EEG", [{"label": "Fz", "unit": "microvolts"}, {"label": "Cz"}], 250.0)
        first = lsl_support.make_outlet(spec)
        second = lsl_support.make_outlet(StreamSpec("Dup", "EEG", [{"label": "a"}], 250.0, source_id="other"))
        self.assertEqual(lsl_support.channel_labels(first.info_obj), ["Fz", "Cz"])
        alone = lsl_support.make_outlet(StreamSpec("Alone", "EEG", [{"label": "a"}], 250.0))
        found = lsl_support.resolve_streams(0.2)
        self.assertEqual([s["duplicate"] for s in found if s["name"] == "Alone"], [False])
        dups = [s for s in found if s["name"] == "Dup"]
        self.assertEqual(len(dups), 2)
        self.assertTrue(all(s["duplicate"] for s in dups))
        del first, second, alone

    def test_status_reports_mode_and_restart_need(self):
        status = lsl_support.status()
        self.assertTrue(status["available"])
        self.assertEqual(status["active_mode"], "local")
        self.assertFalse(status["restart_needed"])
        settings, _ = lsl_support.clean_settings({"mode": "lab"})
        lsl_support.save_settings(settings)
        try:
            self.assertTrue(lsl_support.status()["restart_needed"])
        finally:
            lsl_support.save_settings(lsl_support.clean_settings({})[0])


if __name__ == "__main__":
    unittest.main()
