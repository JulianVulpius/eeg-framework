from __future__ import annotations

import bisect
import logging
import os
import tempfile
import time
from contextlib import contextmanager, suppress
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.core.files import File

from eeg_api.models import Recording, TriggerEvent
from eeg_api.server_messages import translate
from eeg_api.services.file_kinds import RECORDING_SUFFIXES
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import place_name, places
from eeg_api.services.signals.recording_match import day_of
from eeg_api.services.signals.signal_files import RECORDS, forget, heart_columns, is_xdf, read_signal, suffix
from eeg_api.services.signals.signal_markers import is_foreign, marker_streams
from eeg_api.services.signals.signal_records import record_day
from eeg_api.services.signals.xdf import PARSER_VERSION, XdfError, read_xdf

logger = logging.getLogger(__name__)

IN_USE_SECONDS = 3.0
SHARING_VIOLATION = 32
MATCH_TOLERANCE_S = 0.001
HEART = {'ECG', 'HR', 'PULSE', 'BPM', 'PPG'}


class LslImportError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def incoming_dir() -> Path:
    return Path(settings.EEG_LSL_INCOMING_DIR)


def _held_open(path: Path) -> bool:
    try:
        os.rename(path, path)
    except OSError as exc:
        return getattr(exc, 'winerror', None) == SHARING_VIOLATION
    return False


def _in_use(path: Path) -> bool:
    return time.time() - path.stat().st_mtime < IN_USE_SECONDS or _held_open(path)


def list_incoming(matcher=None) -> list[dict]:
    folder = incoming_dir()
    if not folder.is_dir():
        return []
    items = []
    for path in folder.iterdir():
        if not path.is_file() or path.suffix.lower() not in RECORDING_SUFFIXES:
            continue
        stat = path.stat()
        kind = path.suffix.lower()
        item = {
            'name': path.name, 'size': stat.st_size, 'in_use': _in_use(path),
            'modified': datetime.fromtimestamp(stat.st_mtime, tz=dt_timezone.utc).isoformat(timespec='seconds'),
        }
        if kind != '.xdf':
            item.update(kind=kind[1:].upper(), recorded_at=record_day(path) if kind in RECORDS and not item['in_use'] else '')
        elif not item['in_use']:
            try:
                meta = read_xdf(str(path))
                item.update(streams=[{k: stream.get(k) for k in ('name', 'type', 'channel_count', 'nominal_srate',
                                                            'sample_count', 'marker_count', 'duration_s')}
                                     for stream in meta['streams']],
                            duration_s=meta['duration_s'], recorded_at=meta['recorded_at'],
                            warnings=translate(meta['warnings']))
            except (XdfError, OSError, ValueError) as exc:
                item['error'] = translate(str(exc))
        if matcher is not None:
            item['match'] = matcher.match(path.name, day_of(item.get('recorded_at')) or day_of(item['modified']))
        items.append(item)
    items.sort(key=lambda item: item['modified'], reverse=True)
    return items


def resolve_incoming(name: str) -> Path:
    name = str(name or '')
    if not name or name != os.path.basename(name) or '/' in name or '\\' in name or name.startswith('.'):
        raise LslImportError('INVALID_FILE_NAME', 'Only a file name from the list is allowed.')
    if suffix(name) not in RECORDING_SUFFIXES:
        raise LslImportError('NOT_XDF', 'Only XDF, CSV, BDF and EDF files can be imported.')
    folder = incoming_dir().resolve()
    path = (folder / name).resolve()
    if path.parent != folder:
        raise LslImportError('INVALID_FILE_NAME', 'Only a file name from the list is allowed.')
    if not path.is_file():
        raise LslImportError('FILE_NOT_FOUND', f"'{name}' is not in the LSL folder (any more).", 404)
    return path


def _matches(stream: dict, meta: dict, events: list) -> tuple[int, int, float]:
    offset = stream.get('clock_offset_mean') or 0.0
    start = meta['start_timestamp'] - offset
    end = start + (meta.get('duration_s') or 0.0)
    markers = sorted((marker['t'], marker['value']) for marker in stream.get('markers', []) if marker.get('t') is not None)
    times = [t for t, _ in markers]
    in_window = [event for event in events if event.lsl_time is not None and start - 0.5 <= event.lsl_time <= end + 0.5]
    matched, deviation = 0, 0.0
    for event in in_window:
        i = bisect.bisect_left(times, event.lsl_time - MATCH_TOLERANCE_S)
        while i < len(markers) and markers[i][0] <= event.lsl_time + MATCH_TOLERANCE_S:
            if markers[i][1] == str(event.trigger_value):
                matched += 1
                deviation = max(deviation, abs(markers[i][0] - event.lsl_time))
                break
            i += 1
    return matched, len(in_window), deviation


def trigger_check(meta: dict, session) -> dict:
    events = list(TriggerEvent.objects.filter(run__session=session, kind='trigger').order_by('client_time', 'id'))
    streams = sorted(marker_streams(meta), key=is_foreign)
    counted = [(_matches(stream, meta, events) if meta.get('start_timestamp') is not None else (0, 0, 0.0), stream)
               for stream in streams]
    (matched, in_window, deviation), stream = max(counted, key=lambda entry: entry[0][0], default=((0, 0, 0.0), {}))
    return {
        'checked_at': datetime.now(dt_timezone.utc).isoformat(timespec='seconds'),
        'marker_stream': stream.get('name'),
        'markers': stream.get('marker_count', 0),
        'triggers_total': len(events),
        'triggers_without_lsl_time': sum(1 for event in events if event.lsl_time is None),
        'triggers_in_file_window': in_window, 'matched': matched,
        'max_deviation_ms': round(deviation * 1000, 3) if matched else None,
        'markers_truncated': bool(stream.get('markers_truncated')),
    }


def read_metadata(path: str, session) -> dict:
    meta = read_xdf(path)
    meta['trigger_check'] = trigger_check(meta, session)
    return meta


def lsl_events(session_id) -> list[dict]:
    return list(TriggerEvent.objects.filter(run__session_id=session_id, lsl_time__isnull=False)
                .values('lsl_time', 'trigger_value', 'message', 'run_id'))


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


def current_metadata(recording: Recording) -> dict:
    meta = recording.metadata if isinstance(recording.metadata, dict) else {}
    known = bool(meta.get('streams'))
    if known and (meta.get('parser', PARSER_VERSION) >= PARSER_VERSION or not os.path.isfile(recording.file.path)):
        return meta
    return refresh_metadata(recording)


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


def free_upload_place(session):
    taken = set(Recording.objects.filter(session=session).values_list('component_id', 'repeat'))
    free = [(comp['id'], repeat) for _page, comp, repeat in places(ensure_snapshot(session))
            if comp.get('type') == 'RECORDING_UPLOAD' and (comp['id'], repeat) not in taken]
    return free[0] if len(free) == 1 else None


def _checked(path, session) -> tuple[dict, str]:
    if suffix(path) == '.xdf':
        try:
            return read_metadata(str(path), session), Recording.RecordingType.LSL
        except (XdfError, OSError, ValueError) as exc:
            raise LslImportError('NOT_XDF', f'The file cannot be read as XDF: {exc}')
    meta = read_signal(SimpleNamespace(file=SimpleNamespace(name=str(path), path=str(path)), session=session))
    if meta.get('error'):
        raise LslImportError('NOT_SIGNAL', f"The file cannot be read as a recording: {meta['error']}")
    kinds = {
        str(stream.get('type') or '').upper() for stream in meta.get('streams') or [] if stream.get('channel_format') != 'string'
    }
    if not kinds and not heart_columns(path):
        raise LslImportError('NOT_SIGNAL', 'This recording has no signals the app can read.')
    return meta, Recording.RecordingType.EEG if kinds - HEART else Recording.RecordingType.HEART_RATE


@contextmanager
def _on_disk(upload):
    name = os.path.basename(str(upload.name or '').replace('\\', '/'))
    if not name or suffix(name) not in RECORDING_SUFFIXES:
        raise LslImportError('NOT_XDF', 'Only XDF, CSV, BDF and EDF files can be imported.')
    with tempfile.TemporaryDirectory(prefix='eeg_import_', ignore_cleanup_errors=True) as folder:
        path = Path(folder) / f'recording{suffix(name)}'
        with open(path, 'wb') as target:
            for chunk in upload.chunks():
                target.write(chunk)
        yield path, name


def _save(session, path, name, description, device_instance) -> Recording:
    if device_instance is not None and device_instance.session_id != session.id:
        raise LslImportError('INVALID_DEVICE', 'This device setup belongs to a different session.')
    meta, kind = _checked(path, session)
    recording = Recording(session=session, recording_type=kind, description=description or '',
                          device_instance=device_instance, metadata=meta)
    place = free_upload_place(session)
    if place:
        recording.component_id, recording.repeat = place
        recording.slot_label = place_name(session.snapshot, *place)[:150]
    with open(path, 'rb') as handle:
        recording.file.save(name, File(handle), save=False)
    try:
        recording.save()
    except Exception:
        recording.file.storage.delete(recording.file.name)
        raise
    return recording


def import_upload(session, upload, description: str = '', device_instance=None) -> tuple[Recording, dict]:
    with _on_disk(upload) as (path, name):
        try:
            return _save(session, path, name, description, device_instance), {'moved_to': None, 'move_error': None}
        finally:
            with suppress(OSError):
                os.unlink(path)
            forget(path)


def import_file(session, name: str, description: str = '', device_instance=None) -> tuple[Recording, dict]:
    path = resolve_incoming(name)
    if _in_use(path):
        raise LslImportError('FILE_IN_USE', 'The file is still being written (is LabRecorder still recording?).', 409)
    recording = _save(session, path, path.name, description, device_instance)
    info = {'moved_to': None, 'move_error': None}
    try:
        info['moved_to'] = _move_to_imported(path)
        forget(path)
    except OSError as exc:
        info['move_error'] = str(exc)
        logger.warning("Imported %s but could not move it to 'imported': %s", path, exc)
    return recording, info
