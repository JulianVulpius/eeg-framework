from __future__ import annotations

import re
import unicodedata

from eeg_api.models import FrequencyBand, SystemSettings

BANDS = (("delta", 1.0, 4.0), ("theta", 4.0, 8.0), ("alpha", 8.0, 13.0), ("beta", 13.0, 30.0),
         ("gamma", 30.0, 45.0))
BAND_KEYS = tuple(key for key, _, _ in BANDS)
MAX_CUSTOM_BANDS = 12
MAX_BAND_HZ = 500.0


def band_key(name) -> str:
    text = "".join(char for char in unicodedata.normalize("NFKD", str(name or "")) if not unicodedata.combining(char)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")[:40]


def custom_bands(entries) -> tuple[list[dict], list[str]]:
    def field(entry, name):
        return entry.get(name) if isinstance(entry, dict) else getattr(entry, name, None)

    good, left_out, seen = [], [], set()
    for entry in entries:
        name = str(field(entry, "name") or "").strip()
        key = band_key(name)
        try:
            low, high = float(field(entry, "low_hz")), float(field(entry, "high_hz"))
        except (TypeError, ValueError):
            low = high = float("nan")
        if not key or key in seen or not (0 <= low < high <= MAX_BAND_HZ):
            left_out.append(name or "?")
            continue
        seen.add(key)
        good.append({"key": key, "name": name, "low": low, "high": high})
    good.sort(key=lambda band: (band["low"], band["high"]))
    left_out.extend(band["name"] for band in good[MAX_CUSTOM_BANDS:])
    return good[:MAX_CUSTOM_BANDS], left_out


def classic_bands() -> list[dict]:
    return [{"key": key, "name": "", "low": low, "high": high} for key, low, high in BANDS]


def bands_in_use() -> dict:
    wanted = bool(SystemSettings.load().bands_from_masterdata)
    own, left_out = custom_bands(FrequencyBand.objects.all().order_by("id")) if wanted else ([], [])
    return {"custom": bool(own), "bands": own or classic_bands(), "left_out": left_out, "wanted": wanted}


def band_tuples(bands) -> tuple:
    if not bands:
        return BANDS
    parts = [(band["key"], band["low"], band["high"]) if isinstance(band, dict) else band[:3] for band in bands]
    return tuple((key, float(low), float(high)) for key, low, high in parts)
