from datetime import timedelta, timezone

from django.db import transaction
from django.db.models import Count, Max, Min

from eeg_api.models import BiosignalSample, BiosignalStream, TriggerEvent
from eeg_api.services.signals.xdf_samples import hold_seconds, np

DEFAULT_MAX_POINTS = 2000
PULSE = 'HR'
MARKER_MARGIN = timedelta(seconds=5)


def _seconds(start, moment):
    return round((moment - start).total_seconds(), 3)


def stream_summary(stream):
    stats = stream.samples.aggregate(
        count=Count('id'), min=Min('value'), max=Max('value'),
        first=Min('timestamp'), last=Max('timestamp'),
    )
    duration = None
    if stats['first'] and stats['last']:
        duration = round((stats['last'] - stats['first']).total_seconds(), 1)
    return {
        'count': stats['count'],
        'min': stats['min'],
        'max': stats['max'],
        'mean': _mean_over_time(stream) if stats['count'] else None,
        'duration_s': duration,
    }


def _mean_over_time(stream):
    if np is None:
        return None
    moments, values = zip(*stream.samples.order_by('timestamp', 'id').values_list('timestamp', 'value'))
    holds, values = hold_seconds(np.array([moment.timestamp() for moment in moments])), np.array(values)
    counts = values > 0 if stream.modality.identifier == PULSE else np.ones(len(values), dtype=bool)
    return round(float(np.average(values[counts], weights=holds[counts])), 2) if counts.any() else None


def stream_window(stream):
    bounds = stream.samples.aggregate(first=Min('timestamp'), last=Max('timestamp'))
    first = min(filter(None, [stream.started_at, bounds['first']]))
    last = max(filter(None, [stream.ended_at, bounds['last'], stream.started_at]))
    return first, last


def stream_points(stream, max_points=DEFAULT_MAX_POINTS):
    rows = list(stream.samples.order_by('timestamp', 'id').values_list('timestamp', 'value'))
    total = len(rows)
    max_points = max(10, int(max_points or DEFAULT_MAX_POINTS))
    if total > max_points:
        size = -(-total // max_points)
        reduced = []
        for i in range(0, total, size):
            chunk = rows[i:i + size]
            middle = chunk[len(chunk) // 2][0]
            reduced.append((middle, sum(v for _t, v in chunk) / len(chunk)))
        rows = reduced
    start = stream.started_at
    points = [{'t': t.isoformat(), 's': _seconds(start, t), 'v': round(v, 3)} for t, v in rows]
    return points, total


def session_markers(session, start, end):
    if session is None:
        return []
    events = (TriggerEvent.objects
              .filter(run__session=session,
                      client_time__gte=start - MARKER_MARGIN,
                      client_time__lte=end + MARKER_MARGIN)
              .select_related('run')
              .order_by('client_time', 'run_id', 'sequence'))
    return [
        {
            'run_id': event.run_id,
            'playlist': event.run.playlist_name,
            'sequence': event.sequence,
            'kind': event.kind,
            'trigger_value': event.trigger_value,
            'message': event.message,
            'status': event.status,
            'client_time': event.client_time,
            'run_elapsed_s': event.run_elapsed_s,
        }
        for event in events
    ]


def stream_data(stream, max_points=DEFAULT_MAX_POINTS):
    first, last = stream_window(stream)
    points, total = stream_points(stream, max_points)
    markers = session_markers(stream.session, first, last)
    for marker in markers:
        marker['s'] = _seconds(stream.started_at, marker['client_time'])
        marker['client_time'] = marker['client_time'].isoformat()
    return {
        'stream_id': stream.id,
        'unit': stream.unit,
        'started_at': stream.started_at.isoformat(),
        'ended_at': stream.ended_at.isoformat() if stream.ended_at else None,
        'total_samples': total,
        'downsampled': len(points) < total,
        'points': points,
        'markers': markers,
    }


@transaction.atomic
def add_samples(stream, validated_samples):
    if validated_samples:
        BiosignalStream.objects.select_for_update().get(pk=stream.pk)
        moments = [sample['timestamp'].astimezone(timezone.utc) for sample in validated_samples]
        known = set(BiosignalSample.objects.filter(stream=stream, timestamp__range=(min(moments), max(moments)))
                    .values_list('timestamp', 'value'))
        validated_samples = [sample for sample, moment in zip(validated_samples, moments)
                             if (moment, sample['value']) not in known]
    BiosignalSample.objects.bulk_create([
        BiosignalSample(stream=stream, timestamp=entry['timestamp'], value=entry['value'],
                        device_timestamp=entry.get('device_timestamp'))
        for entry in validated_samples
    ])
    return len(validated_samples)
