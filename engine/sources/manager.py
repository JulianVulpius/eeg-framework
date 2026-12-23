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
            run.error = f"{type(exc).__name__}: {exc}"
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
        spec = run.source.spec
        if hasattr(samples, "tolist"):
            samples = samples.tolist()
        rows = [s.tolist() if hasattr(s, "tolist") and not isinstance(s, (int, float)) else s for s in samples]
        rows = [list(s) if isinstance(s, (list, tuple)) else [s] for s in rows]
        if timestamps is not None and hasattr(timestamps, "tolist"):
            timestamps = timestamps.tolist()
        n = len(rows)
        if timestamps is None:
            now = lsl_support.local_clock()
            step = 1.0 / spec.nominal_srate if spec.nominal_srate > 0 else 0.0
            timestamps = [now - (n - 1 - i) * step for i in range(n)]
        elif len(timestamps) != n:
            raise ValueError("one timestamp per sample")
        good_rows, good_times = [], []
        for row, ts in zip(rows, timestamps):
            if len(row) != spec.channel_count:
                run.rejected += 1
                continue
            if spec.channel_format != "string":
                try:
                    row = [float(v) for v in row]
                except (TypeError, ValueError):
                    run.rejected += 1
                    continue
            good_rows.append(row)
            good_times.append(float(ts))
        if not good_rows:
            return 0
        if run.outlet is not None:
            for row, ts in zip(good_rows, good_times):
                run.outlet.push_sample(row, ts)
        if run.live is not None and spec.channel_format != "string":
            run.live.add(good_rows, good_times)
        run.samples += len(good_rows)
        run.last_values = good_rows[-1]
        run.last_lsl_time = good_times[-1]
        run.last_wall = time.time()
        run.note(len(good_rows))
        return len(good_rows)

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
        for kind, cls in sorted(self.registry.items(), key=lambda kv: kv[1].label or kv[0]):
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
