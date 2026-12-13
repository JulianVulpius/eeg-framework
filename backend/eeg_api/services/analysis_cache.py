from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

MAX_ENTRIES = 500
MAX_AGE_DAYS = 90


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def cache_key(kind: str, path: str, params: dict) -> str:
    stat = os.stat(path)
    raw = json.dumps({"kind": kind, "path": os.path.abspath(path), "size": stat.st_size, "mtime": stat.st_mtime_ns,
                      "params": params}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cached(cache_dir, kind: str, path: str, params: dict, compute):
    if not cache_dir:
        return compute()
    try:
        key = cache_key(kind, path, params)
    except OSError:
        return compute()
    folder = Path(cache_dir) / kind
    target = folder / f"{key}.json"
    try:
        with open(target, encoding="utf-8") as handle:
            result = json.load(handle)
        try:
            os.utime(target)
        except OSError:
            pass
        return result
    except (OSError, ValueError):
        pass
    result = compute()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        temp = folder / f"{key}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(result, handle, separators=(",", ":"), ensure_ascii=False)
        os.replace(temp, target)
        prune(folder)
    except (OSError, TypeError, ValueError):
        pass
    return result


def prune(folder: Path, max_entries: int = MAX_ENTRIES, max_age_days: float = MAX_AGE_DAYS) -> int:
    entries = []
    for entry in Path(folder).glob("*.json"):
        try:
            entries.append((entry.stat().st_mtime, entry))
        except OSError:
            continue
    entries.sort(reverse=True)
    limit = time.time() - max_age_days * 86400
    removed = 0
    for index, (mtime, entry) in enumerate(entries):
        if index >= max_entries or mtime < limit:
            try:
                entry.unlink()
                removed += 1
            except OSError:
                pass
    for leftover in Path(folder).glob("*.tmp"):
        try:
            if leftover.stat().st_mtime < time.time() - 3600:
                leftover.unlink()
        except OSError:
            pass
    return removed


def clear(cache_dir) -> int:
    if not cache_dir or not Path(cache_dir).is_dir():
        return 0
    removed = 0
    for entry in Path(cache_dir).glob("*/*.json"):
        try:
            entry.unlink()
            removed += 1
        except OSError:
            pass
    return removed
