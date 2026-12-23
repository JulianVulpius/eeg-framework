import unittest

import engine_test_env  # noqa: F401
import fake_pylsl
from live import LiveHub
from sources import REGISTRY, SourceError
from sources.manager import SourceManager
from sources.unicorn import UNICORN_EEG


def outlet(name, kind, channels, rate, source_id, fmt="float32"):
    return fake_pylsl.StreamOutlet(fake_pylsl.StreamInfo(name, kind, channels, rate, fmt, source_id))


class AnyStreamTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.addCleanup(fake_pylsl.NETWORK.clear)
        self.hub = LiveHub()
        self.manager = SourceManager(self.hub, {"lsl": REGISTRY["lsl"], "test_signal": REGISTRY["test_signal"]})
        self.outlets = [outlet("OpenBCI", "EEG", 4, 250.0, "bci-1"), outlet("Polar", "HeartRate", 1, 0.0, "polar-1"),
                        outlet("UN-2024.01", "EEG", 8, 250.0, "un-1")]

    async def asyncTearDown(self):
        await self.manager.stop_all()

    def listed(self):
        return {entry["label"]: entry for entry in self.manager.list()}

    async def test_it_is_offered_only_through_the_list_of_streams(self):
        self.assertEqual([entry["kind"] for entry in self.manager.list()], ["test_signal"])
        with self.assertRaises(SourceError):
            await self.manager.start("lsl", {})

    async def test_several_streams_at_once_and_each_one_stops_alone(self):
        for source_id in ("bci-1", "polar-1"):
            info = await self.manager.start("lsl", {"stream": source_id})
            self.assertFalse(info["lsl_outlet"])
        entries = self.listed()
        self.assertEqual([entries[name]["kind"] for name in ("OpenBCI", "Polar")], ["lsl:bci-1", "lsl:polar-1"])
        self.assertEqual({meta["name"]: meta["modality"] for meta in self.hub.meta()}, {"OpenBCI": "EEG", "Polar": "HR"})
        with self.assertRaises(SourceError):
            await self.manager.start("lsl", {"stream": "bci-1"})
        await self.manager.stop("lsl:bci-1")
        self.assertEqual([meta["name"] for meta in self.hub.meta()], ["Polar"])

    async def test_a_unicorn_gets_its_channel_names(self):
        await self.manager.start("lsl", {"stream": "un-1"})
        self.assertEqual(self.hub.meta()[0]["channels"], UNICORN_EEG)
        await self.manager.start("lsl", {"stream": "bci-1"})
        self.assertEqual(self.hub.meta()[1]["channels"], ["ch1", "ch2", "ch3", "ch4"])

    async def test_a_stream_that_is_gone(self):
        with self.assertRaises(SourceError):
            await self.manager.start("lsl", {"stream": "nowhere"})
        self.assertEqual(self.hub.meta(), [])


if __name__ == "__main__":
    unittest.main()
