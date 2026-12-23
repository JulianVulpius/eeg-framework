from __future__ import annotations

import bisect
import logging
import os
import time
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.core.files import File

from eeg_api.models import Recording, TriggerEvent
from eeg_api.services.signal_files import is_xdf, read_signal
from eeg_api.services.xdf import XdfError, read_xdf

logger = logging.getLogger(__name__)

IN_USE_SECONDS = 3.0
MATCH_TOLERANCE_S = 0.001


class LslImportError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def incoming_dir() -> Path:
    return Path(settings.EEG_LSL_INCOMING_DIR)


def _in_use(stat) -> bool:
    return time.time() - stat.st_mtime < IN_USE_SECONDS


def list_incoming(with_streams: bool = True) -> list[dict]:
    folder = incoming_dir()
    if not folder.is_dir():
        return []
    items = []
    for path in folder.iterdir():
        if not path.is_file() or path.suffix.lower() != '.xdf':
            continue
        stat = path.stat()
        item = {
            'name': path.name, 'size': stat.st_size, 'in_use': _in_use(stat),
            'modified': datetime.fromtimestamp(stat.st_mtime, tz=dt_timezone.utc).isoformat(timespec='seconds'),
        }
        if with_streams and not item['in_use']:
            try:
                meta = read_xdf(str(path))
                item.update(streams=[{k: s.get(k) for k in ('name', 'type', 'channel_count', 'nominal_srate',
                                                            'sample_count', 'marker_count', 'duration_s')}
                                     for s in meta['streams']],
                            duration_s=meta['duration_s'], recorded_at=meta['recorded_at'],
                            warnings=meta['warnings'])
            except (XdfError, OSError, ValueError) as exc:
                item['error'] = str(exc)
        items.append(item)
    items.sort(key=lambda i: i['modified'], reverse=True)
    return items


def resolve_incoming(name: str) -> Path:
    name = str(name or '')
    if not name or name != os.path.basename(name) or '/' in name or '\\' in name or name.startswith('.'):
        raise LslImportError('INVALID_FILE_NAME', 'Only a file name from the list is allowed.')
    if not name.lower().endswith('.xdf'):
        raise LslImportError('NOT_XDF', 'Only .xdf files can be imported.')
    folder = incoming_dir().resolve()
    path = (folder / name).resolve()
    if path.parent != folder:
        raise LslImportError('INVALID_FILE_NAME', 'Only a file name from the list is allowed.')
    if not path.is_file():
        raise LslImportError('FILE_NOT_FOUND', f"'{name}' is not in the LSL folder (any more).", 404)
    return path


def trigger_check(meta: dict, session) -> dict:
    streams = meta.get('streams') or []
    markers_stream = next((s for s in streams if s.get('type') == 'Markers'
                           and str(s.get('source_id', '')).startswith('eegframework-markers')), None)
    if markers_stream is None:
        markers_stream = next((s for s in streams if s.get('type') == 'Markers'), None)
    events = list(TriggerEvent.objects.filter(run__session=session, kind='trigger').order_by('client_time', 'id'))
    result = {
        'checked_at': datetime.now(dt_timezone.utc).isoformat(timespec='seconds'),
        'marker_stream': markers_stream.get('name') if markers_stream else None,
        'markers': markers_stream.get('marker_count', 0) if markers_stream else 0,
        'triggers_total': len(events),
        'triggers_without_lsl_time': sum(1 for e in events if e.lsl_time is None),
        'triggers_in_file_window': 0, 'matched': 0, 'max_deviation_ms': None,
        'markers_truncated': bool(markers_stream and markers_stream.get('markers_truncated')),
    }
    if markers_stream is None or meta.get('start_timestamp') is None:
        return result
    offset = markers_stream.get('clock_offset_mean') or 0.0
    start = meta['start_timestamp'] - offset
    end = start + (meta.get('duration_s') or 0.0)
    markers = sorted((m['t'], m['value']) for m in markers_stream.get('markers', []) if m.get('t') is not None)
    times = [t for t, _ in markers]
    in_window = [e for e in events if e.lsl_time is not None and start - 0.5 <= e.lsl_time <= end + 0.5]
    matched, deviation = 0, 0.0
    for event in in_window:
        i = bisect.bisect_left(times, event.lsl_time - MATCH_TOLERANCE_S)
        while i < len(markers) and markers[i][0] <= event.lsl_time + MATCH_TOLERANCE_S:
            if markers[i][1] == str(event.trigger_value):
                matched += 1
                deviation = max(deviation, abs(markers[i][0] - event.lsl_time))
                break
            i += 1
    result.update(triggers_in_file_window=len(in_window), matched=matched,
                  max_deviation_ms=round(deviation * 1000, 3) if matched else None)
    return result


def read_metadata(path: str, session) -> dict:
    meta = read_xdf(path)
    meta['trigger_check'] = trigger_check(meta, session)
    return meta


def refresh_metadata(recording: Recording) -> dict:
    if is_xdf(recording):
        try:
            meta = read_metadata(recording.file.path, recording.session)
        except (XdfError, OSError, ValueError) as exc:
            meta = {'format': 'xdf', 'error': str(exc)}
    else:
        meta = read_signal(recording)
    Recording.objects.filter(pk=recording.pk).update(metadata=meta)
    recording.metadata = meta
    return meta


def _move_to_imported(path: Path) -> str | None:
    target_dir = path.parent / 'imported'
    target_dir.mkdir(exist_ok=True)
    target = target_dir / path.name
    number = 2
    while target.exists():
        target = target_dir / f"{path.stem}_{number}{path.suffix}"
        number += 1
    os.replace(path, target)
    return str(target)


def import_file(session, name: str, description: str = '', device_instance=None) -> tuple[Recording, dict]:
    path = resolve_incoming(name)
    if _in_use(path.stat()):
        raise LslImportError('FILE_IN_USE', 'The file is still being written (is LabRecorder still recording?).', 409)
    if device_instance is not None and device_instance.session_id != session.id:
        raise LslImportError('INVALID_DEVICE', 'This device setup belongs to a different session.')
    try:
        meta = read_metadata(str(path), session)
    except XdfError as exc:
        raise LslImportError('NOT_XDF', f'The file cannot be read as XDF: {exc}')

    recording = Recording(session=session, recording_type=Recording.RecordingType.LSL,
                          description=description or '', device_instance=device_instance, metadata=meta)
    with open(path, 'rb') as handle:
        recording.file.save(path.name, File(handle), save=False)
    try:
        recording.save()
    except Exception:
        recording.file.storage.delete(recording.file.name)
        raise
    info = {'moved_to': None, 'move_error': None}
    try:
        info['moved_to'] = _move_to_imported(path)
    except OSError as exc:
        info['move_error'] = str(exc)
        logger.warning("Imported %s but could not move it to 'imported': %s", path, exc)
    return recording, info
