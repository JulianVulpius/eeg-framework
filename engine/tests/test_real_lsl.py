import json
import os
import subprocess
import sys
import tempfile
import unittest

import engine_test_env  # noqa: F401

SCRIPT = r'''
import json, os, sys, time, uuid
cfg = os.path.join(sys.argv[1], "lsl_api.cfg")
with open(cfg, "w") as handle:
    handle.write("[multicast]\nResolveScope = machine\n\n[lab]\nKnownPeers = {127.0.0.1}\n")
os.environ["LSLAPICFG"] = cfg
import pylsl
source_id = "engine-test-" + uuid.uuid4().hex[:8]
info = pylsl.StreamInfo("EngineSmokeTest", "Markers", 1, 0.0, "string", source_id)
outlet = pylsl.StreamOutlet(info)
unheard = outlet.have_consumers()
found = pylsl.resolve_byprop("source_id", source_id, 1, 5.0)
result = {"found": len(found), "version": getattr(pylsl, "__version__", "?")}
if found:
    inlet = pylsl.StreamInlet(found[0])
    inlet.open_stream(5.0)
    time.sleep(0.3)
    stamp = pylsl.local_clock()
    outlet.push_sample(["42"], stamp)
    sample, ts = inlet.pull_sample(timeout=5.0)
    result.update(sample=sample, heard=[unheard, outlet.have_consumers()], delta=None if ts is None else ts - stamp)
print(json.dumps(result))
'''


def real_pylsl_installed():
    try:
        done = subprocess.run([sys.executable, "-c", "import pylsl"], capture_output=True, timeout=60)
        return done.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@unittest.skipUnless(real_pylsl_installed(), "pylsl is not installed")
class RealLslTests(unittest.TestCase):

    def test_local_mode_finds_its_own_stream_and_delivers_a_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {k: v for k, v in os.environ.items() if k != "LSLAPICFG"}
            done = subprocess.run([sys.executable, "-c", SCRIPT, folder], capture_output=True, text=True,
                                  timeout=60, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertEqual(result["found"], 1, "the outlet was not found on this computer (firewall?)")
        self.assertEqual(result["sample"], ["42"])
        self.assertEqual(result["heard"], [False, True], "the marker stream knows whether somebody records it")
        self.assertAlmostEqual(result["delta"], 0.0, places=3)


if __name__ == "__main__":
    unittest.main()
