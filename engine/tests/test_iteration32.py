import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import labrecorder
from labrecorder import free_bytes, size_text, space_check

MB = 1024 ** 2
GB = 1024 ** 3


class SpaceCheckTests(unittest.TestCase):
    def test_levels_follow_the_free_space(self):
        self.assertIsNone(space_check(None))
        self.assertEqual(space_check(50 * MB), ("error", {"free": "50 MB", "hours": 0}))
        level, params = space_check(500 * MB)
        self.assertEqual(level, "warn")
        self.assertEqual(params["free"], "500 MB")
        self.assertEqual(params["hours"], 8)
        self.assertEqual(space_check(5 * GB)[0], "ok")
        self.assertEqual(space_check(labrecorder.SPACE_ERROR_BYTES)[0], "warn")
        self.assertEqual(space_check(labrecorder.SPACE_WARN_BYTES)[0], "ok")

    def test_sizes_are_whole_numbers(self):
        self.assertEqual(size_text(850 * MB), "850 MB")
        self.assertEqual(size_text(int(3.7 * GB)), "3 GB")

    def test_a_folder_that_does_not_exist_yet_counts_with_its_drive(self):
        folder = Path(tempfile.mkdtemp(prefix="space_")) / "noch" / "nicht" / "da"
        self.assertIsInstance(free_bytes(folder), int)


class PreflightSpaceTests(unittest.TestCase):
    def preflight(self, free):
        import preflight
        with mock.patch.object(preflight, "free_bytes", lambda folder: free):
            return asyncio.run(preflight.preflight({}))

    def test_too_little_space_blocks_the_start(self):
        result = self.preflight(40 * MB)
        space = [c for c in result["checks"] if c["key"] == "space"]
        self.assertEqual(space[0]["level"], "error")
        self.assertEqual(space[0]["params"]["free"], "40 MB")
        self.assertFalse(result["ready"])

    def test_enough_space_is_a_green_line(self):
        result = self.preflight(200 * GB)
        self.assertEqual([c["level"] for c in result["checks"] if c["key"] == "space"], ["ok"])


if __name__ == "__main__":
    unittest.main()
