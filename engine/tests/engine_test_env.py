import atexit
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)
for path in (HERE, ENGINE):
    if path not in sys.path:
        sys.path.insert(0, path)

if "lsl_support" not in sys.modules:
    TEMP = tempfile.mkdtemp(prefix="engine_test_")
    atexit.register(shutil.rmtree, TEMP, True)
    os.environ["ENGINE_LSL_SETTINGS"] = os.path.join(TEMP, "lsl_settings.json")
    os.environ["ENGINE_LSL_CFG"] = os.path.join(TEMP, "lsl_api.cfg")
    os.environ["LSL_RECORDING_DIR"] = os.path.join(TEMP, "lsl_recordings")
    os.environ.pop("LSLAPICFG", None)
    os.environ.pop("ENGINE_LSL", None)
    import fake_pylsl
    sys.modules["pylsl"] = fake_pylsl
else:
    TEMP = os.path.dirname(os.environ["ENGINE_LSL_SETTINGS"])
