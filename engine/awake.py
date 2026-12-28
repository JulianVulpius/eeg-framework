import ctypes
import os
import threading

WINDOWS = os.name == "nt"
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


def tell_windows(state: int) -> None:
    if WINDOWS:
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(state))


def _hold_until(over: threading.Event) -> None:
    tell_windows(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
    try:
        over.wait()
    finally:
        tell_windows(ES_CONTINUOUS)


def stay_awake() -> threading.Event:
    over = threading.Event()
    threading.Thread(target=_hold_until, args=(over,), name="stay-awake", daemon=True).start()
    return over
