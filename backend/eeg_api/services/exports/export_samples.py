from django.utils import timezone

from eeg_api.models import BiosignalSample, TriggerEvent
from eeg_api.services.sessions.session_service import device_label

ROWS_PER_QUERY = 5000


def samples_of(session_ids):
    return BiosignalSample.objects.filter(stream__session_id__in=list(session_ids))


def biosignal_rows(subject_of):
    samples = (samples_of(subject_of).select_related('stream__modality', 'stream__device_instance__device_model')
               .order_by('stream__session_id', 'stream__started_at', 'stream_id', 'timestamp', 'id'))
    for sample in samples.iterator(chunk_size=ROWS_PER_QUERY):
        stream = sample.stream
        yield [
            stream.session_id, subject_of[stream.session_id], stream.id, stream.modality.name, stream.unit, stream.source,
            device_label(stream.device_instance) if stream.device_instance_id else '',
            _iso(sample.timestamp), round((sample.timestamp - stream.started_at).total_seconds(), 3),
            sample.value, _or_empty(sample.device_timestamp),
        ]


def marker_rows(subject_of):
    events = (TriggerEvent.objects.filter(run__session_id__in=list(subject_of)).select_related('run')
              .order_by('run__session_id', 'run__started_at', 'run_id', 'sequence'))
    for event in events.iterator(chunk_size=ROWS_PER_QUERY):
        run = event.run
        yield [
            run.session_id, subject_of[run.session_id], run.id, run.playlist_name, event.sequence, _iso(event.client_time),
            _or_empty(event.run_elapsed_s), event.kind, event.trigger_value, event.message, event.status,
            _or_empty(event.lsl_time),
        ]


def _iso(moment):
    return timezone.localtime(moment).isoformat(timespec='milliseconds') if moment else ''


def _or_empty(value):
    return '' if value is None else value
