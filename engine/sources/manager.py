from __future__ import annotations

import asyncio
import collections
import time
from datetime import datetime

import lsl_support
from live import LiveHub, LiveStream

from . import REGISTRY, SourceError
from .base import BiomarkerSource


def _json_number(value):
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        return None
    return value


def _plain(values):
    return values.tolist() if hasattr(values, "tolist") else values


def _rows_of(samples) -> list[list]:
    rows = [_plain(sample) for sample in _plain(samples)]
    return [list(row) if isinstance(row, (list, tuple)) else [row] for row in rows]


def _times_of(timestamps, count: int, srate: float) -> list:
    if timestamps is None:
        now = lsl_support.local_clock()
        step = 1.0 / srate if srate > 0 else 0.0
        return [now - (count - 1 - index) * step for index in range(count)]
    times = _plain(timestamps)
    if len(times) != count:
        raise ValueError("one timestamp per sample")
    return times


def _numbers(row: list) -> list[float] | None:
    try:
        return [float(value) for value in row]
    except (TypeError, ValueError):
        return None


def _usable_samples(rows: list[list], times: list, spec) -> list[tuple[list, float]]:
    good = []
    for row, moment in zip(rows, times):
        values = row if spec.channel_format == "string" else _numbers(row)
        if len(row) == spec.channel_count and values is not None:
            good.append((values, float(moment)))
    return good


class RunningSource:
    def __init__(self, source: BiomarkerSource):
        self.source = source
        self.task: asyncio.Task | None = None
        self.outlet = None
        self.live: LiveStream | None = None
        self.state = "starting"
        self.error: str | None = None
        self.started_at = datetime.now().isoformat(timespec="seconds")
        self.samples = 0
        self.rejected = 0
        self.last_values: list | None = None
        self.last_lsl_time: float | None = None
        self.last_wall: float | None = None
        self._recent = collections.deque()

    def note(self, n: int) -> None:
        now = time.monotonic()
        self._recent.append((now, n))
        while self._recent and now - self._recent[0][0] > 5:
            self._recent.popleft()

    def rate(self) -> float | None:
        if len(self._recent) < 2:
            return None
        span = self._recent[-1][0] - self._recent[0][0]
        if span <= 0:
            return None
        return round(sum(n for _, n in list(self._recent)[1:]) / span, 2)


class SourceManager:
    def __init__(self, hub: LiveHub, registry: dict | None = None):
        self.hub = hub
        self.registry = REGISTRY if registry is None else registry
        self.running: dict[str, RunningSource] = {}
        self._lock = asyncio.Lock()

    def get(self, kind: str) -> BiomarkerSource | None:
        run = self.running.get(kind)
        return run.source if run and run.state == "running" else None

    async def start(self, kind: str, config: dict | None = None) -> dict:
        cls = self.registry.get(kind)
        if cls is None:
            raise SourceError(f"unknown source '{kind}'")
        if cls.several:
            chosen = str((config or {}).get("stream") or "").strip()
            if not chosen:
                raise SourceError("choose a stream")
            kind = f"{kind}:{chosen}"
        async with self._lock:
            existing = self.running.get(kind)
            if existing is not None and existing.state != "error":
                raise SourceError("this source is already running")
            if existing is not None:
                await self._teardown(kind)
            if cls.needs_lsl and not lsl_support.LSL_AVAILABLE:
                raise SourceError(f"LSL is not available on this computer ({lsl_support.LSL_IMPORT_ERROR})")
            missing = cls.requirement_error()
            if missing:
                raise SourceError(missing)
            source = cls(config or {})
            run = RunningSource(source)
            await source.prepare()
            spec = source.spec
            if spec is None:
                raise SourceError("the source did not describe its stream")
            if source.publishes_lsl and lsl_support.LSL_AVAILABLE:
                run.outlet = lsl_support.make_outlet(spec)
            run.live = self.hub.add_stream(LiveStream(
                kind, spec.name, spec.labels, spec.nominal_srate, spec.unit, kind, source.modality))
            run.state = "running"
            self.running[kind] = run
            run.task = asyncio.create_task(self._run(kind, run), name=f"source-{kind}")
            return self.describe_running(kind)

    async def _run(self, kind: str, run: RunningSource) -> None:
        try:
            await run.source.run(lambda samples, timestamps=None: self.emit(run, samples, timestamps))
            if run.state == "running":
                run.state = "error"
                run.error = run.error or "the source stopped"
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            run.state = "error"
            run.error = str(exc) if isinstance(exc, SourceError) else f"{type(exc).__name__}: {exc}"
            print(f"[SOURCE {kind}] stopped with an error: {run.error}")
        finally:
            try:
                await run.source.close()
            except Exception as exc:
                print(f"[SOURCE {kind}] close failed: {exc}")
            if run.state == "error":
                run.outlet = None
                self.hub.remove_stream(kind)

    def emit(self, run: RunningSource, samples, timestamps=None) -> int:
        if run.state != "running" or not samples:
            return 0
        rows = _rows_of(samples)
        spec = run.source.spec
        good = _usable_samples(rows, _times_of(timestamps, len(rows), spec.nominal_srate), spec)
        run.rejected += len(rows) - len(good)
        if not good:
            return 0
        if run.outlet is not None:
            for row, moment in good:
                run.outlet.push_sample(row, moment)
        if run.live is not None and spec.channel_format != "string":
            run.live.add([row for row, _moment in good], [moment for _row, moment in good])
        run.samples += len(good)
        run.last_values, run.last_lsl_time = good[-1]
        run.last_wall = time.time()
        run.note(len(good))
        return len(good)

    async def stop(self, kind: str) -> dict:
        async with self._lock:
            if kind not in self.running:
                raise SourceError("this source is not running")
            summary = self.describe_running(kind)
            await self._teardown(kind)
            summary["state"] = "stopped"
            return summary

    async def _teardown(self, kind: str) -> None:
        run = self.running.pop(kind, None)
        if run is None:
            return
        state_before = run.state
        run.state = "stopping"
        if run.task is not None and not run.task.done():
            run.task.cancel()
            try:
                await run.task
            except (asyncio.CancelledError, Exception):
                pass
        elif state_before != "error":
            try:
                await run.source.close()
            except Exception:
                pass
        run.outlet = None
        self.hub.remove_stream(kind)

    async def stop_all(self) -> None:
        for kind in list(self.running):
            try:
                await self.stop(kind)
            except SourceError:
                pass

    def describe_running(self, kind: str) -> dict:
        run = self.running[kind]
        spec = run.source.spec
        return {
            "state": run.state, "error": run.error, "started_at": run.started_at,
            "samples": run.samples, "rejected": run.rejected, "rate": run.rate(),
            "last_values": [_json_number(v) for v in run.last_values] if run.last_values is not None else None,
            "seconds_since_last": round(time.time() - run.last_wall, 1) if run.last_wall else None,
            "stream": spec.as_dict() if spec else None,
            "lsl_outlet": run.outlet is not None, "config": run.source.config, "info": run.source.info(),
        }

    def list(self) -> list[dict]:
        items = []
        entries = []
        for kind, cls in sorted(self.registry.items(), key=lambda entry: entry[1].label or entry[0]):
            entries += [(key, cls) for key in self.running if key.startswith(f"{kind}:")] if cls.several else [(kind, cls)]
        for kind, cls in entries:
            item = cls.describe_class()
            item["kind"] = kind
            if cls.several and self.running[kind].source.spec is not None:
                item["label"] = self.running[kind].source.spec.name
            item["running"] = kind in self.running
            item["status"] = self.describe_running(kind) if kind in self.running else None
            missing = cls.requirement_error()
            item["available"] = (lsl_support.LSL_AVAILABLE or not cls.needs_lsl) and not missing
            item["missing"] = missing
            items.append(item)
        return items
