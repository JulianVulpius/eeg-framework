import os
import tempfile
import zipfile
from collections import defaultdict
from contextlib import contextmanager
from typing import NamedTuple

from django.utils import timezone

from eeg_api.models import Recording
from eeg_api.services.dates import age_on
from eeg_api.services.exports import bids_writer as bw
from eeg_api.services.signals.lsl_import import current_metadata, lsl_events
from eeg_api.services.signals.signal_files import carry_labels, has_signal, signal_path
from eeg_api.services.signals.signal_markers import label_markers
from eeg_api.services.signals.xdf import XdfError, common_time

SEX = {'M': 'M', 'F': 'F', 'O': 'O'}
SESSIONS_PER_QUERY = 500
SPOOL_BYTES = 50 * 1024 * 1024
PARTICIPANT_FIELDS = {
    'participant_id': {'Description': 'Pseudonym of the subject in the EEG Framework (letters and digits only).'},
    'sex': {'Description': 'Sex as entered in the subject profile.', 'Levels': {'M': 'male', 'F': 'female', 'O': 'other'}},
    'age': {'Description': 'Age at the first exported session.', 'Units': 'year'},
}
SESSION_FIELDS = {
    'study': {'Description': 'Study (event) in the EEG Framework.'},
    'group': {'Description': 'Group of the study the session belongs to.'},
    'phase': {'Description': 'Phase (page group) of the session.'},
    'age': {'Description': 'Age at the session.', 'Units': 'year'},
}


class BidsExport:
    def __init__(self, sessions, originals=True):
        self.sessions = list(sessions)
        self.originals = originals
        self.notes = []
        self.items = []
        recordings_of = _usable_recordings(self.sessions)
        for session in self.sessions:
            if recordings_of[session.pk]:
                self.items.append((session, recordings_of[session.pk]))

    def summary(self):
        recordings = [recording for _session, members in self.items for recording in members]
        return {
            'sessions': len(self.sessions),
            'xdf_sessions': len(self.items),
            'xdf_files': len(recordings),
            'subjects': len({session.subject_id for session, _recordings in self.items}),
            'files_bytes': sum(os.path.getsize(_file_path(recording)) for recording in recordings),
        }

    def zip_file(self):
        handle = tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES)
        with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
            self.write(archive)
        handle.seek(0)
        return handle

    def write(self, archive):
        subject_labels, session_labels = self._labels()
        studies, participants, session_rows = {}, {}, defaultdict(list)
        converted = 0
        for session, recordings in self.items:
            study, group = session.phase.event_group.event, session.phase.event_group
            subject_label, session_label = subject_labels[session.subject_id], session_labels[session.pk]
            age = age_on(session.subject.birthday, timezone.localtime(session.start_datetime).date())
            studies[study.name] = True
            participants.setdefault(subject_label, [f'sub-{subject_label}', SEX.get(session.subject.gender or ''), age])
            session_rows[subject_label].append([f'ses-{session_label}', study.name, group.name, _phase_name(session), age])
            events = lsl_events(session.pk)
            for run, recording in enumerate(recordings, start=1):
                place = _Place(subject_label, session_label, bw.bids_label(study.name, 'study'),
                               f'_run-{run}' if len(recordings) > 1 else '')
                converted += _RecordingExport(archive, self.notes, place, session, recording).write(events, self.originals)
        studies = list(studies)
        archive.writestr('dataset_description.json',
                         bw.dataset_description(studies[0] if len(studies) == 1 else 'EEG Framework export'))
        archive.writestr('participants.tsv', bw.tsv(['participant_id', 'sex', 'age'],
                                                    [row for _label, row in sorted(participants.items())]))
        archive.writestr('participants.json', bw.json_bytes(PARTICIPANT_FIELDS))
        for label, rows in session_rows.items():
            stem = f'sub-{label}/sub-{label}_sessions'
            archive.writestr(f'{stem}.tsv', bw.tsv(['session_id', 'study', 'group', 'phase', 'age'], rows))
            archive.writestr(f'{stem}.json', bw.json_bytes(SESSION_FIELDS))
        archive.writestr('README.md', self._readme(studies, converted))
        return converted

    def _labels(self):
        subject_labels, session_labels = {}, {}
        used_subjects, used_sessions = set(), defaultdict(set)
        for session, _recordings in self.items:
            pk = session.subject_id
            if pk not in subject_labels:
                label = bw.bids_label(session.subject.identifier, f'S{pk}')
                subject_labels[pk] = bw.unique_label(label, used_subjects, pk)
            label = bw.bids_label(_phase_name(session), f'phase{session.phase.pk}')
            session_labels[session.pk] = bw.unique_label(label, used_sessions[pk], session.phase.pk)
        return subject_labels, session_labels

    def _readme(self, studies, converted):
        summary = self.summary()
        lines = [
            '# EEG Framework - BIDS export',
            '',
            f"Created: {timezone.localtime():%Y-%m-%d %H:%M}  ",
            f"Studies: {', '.join(studies) or '-'}  ",
            f"Sessions with a recording: {summary['xdf_sessions']} of {summary['sessions']} selected  ",
            f"Converted streams: {converted}",
            '',
            '## Contents',
            '',
            '* `sub-*/ses-*/eeg/*_eeg.vhdr|.vmrk|.eeg` - EEG in the BrainVision format (32-bit float, as recorded).',
            '* `*_channels.tsv` - channels; `status` comes from the channel check of the device setup.',
            '* `*_events.tsv` - markers of the LSL marker stream(s); `trial_type` = text of the presentation log.',
            '* `*_physio.tsv.gz` - other streams (e.g. smartwatch heart rate). Irregular streams are interpolated',
            '  linearly onto a 1 Hz grid; `StartTime` is relative to the first EEG sample.',
            '* `sourcedata/` - the original files as they were uploaded, renamed. Their headers can still contain names or '
            'dates of birth.'
            if self.originals else '* The original files were left out of this package. They are in the EEG Framework.',
            '* `participants.tsv`, `sub-*_sessions.tsv` - pseudonym, sex, age; study, group and phase per session.',
            '',
            '## Notes',
            '',
            f"* PowerLineFrequency is set to {bw.POWER_LINE_HZ} Hz (Europe); EEGReference is not recorded (`n/a`).",
            '* Times use the common LSL time axis of each XDF file (stream clock + clock offset, with its drift). CSV, BDF and '
            'EDF files bring their own time, starting at 0.',
            '* Read with MNE-BIDS (`mne_bids.read_raw_bids`) or EEGLAB (bids-matlab-tools); check with the',
            '  BIDS validator (https://bids-standard.github.io/bids-validator/).',
        ]
        if self.notes:
            lines += ['', '## Problems', ''] + [f"* {note}" for note in self.notes]
        return '\n'.join(lines) + '\n'


class _Place(NamedTuple):
    subject: str
    session: str
    task: str
    run: str

    @property
    def folder(self):
        return f'sub-{self.subject}/ses-{self.session}'

    @property
    def title(self):
        return f'sub-{self.subject} ses-{self.session}{self.run}'

    def original(self, ending):
        return f'sourcedata/{self.folder}/sub-{self.subject}_ses-{self.session}{self.run}_original{ending}'

    def prefix(self, kind, acquisition=''):
        return f'{self.folder}/{kind}/sub-{self.subject}_ses-{self.session}_task-{self.task}{acquisition}{self.run}'


class _RecordingExport:

    def __init__(self, archive, notes, place, session, recording):
        self.archive = archive
        self.notes = notes
        self.place = place
        self.session = session
        self.recording = recording
        self.meta = current_metadata(recording)
        self.origin = self.meta.get('start_timestamp')
        self.path = None

    def write(self, events, originals):
        file_path = _file_path(self.recording)
        ending = os.path.splitext(file_path)[1].lower()
        problem = self._damage(file_path)
        if not problem:
            if originals:
                self.archive.write(file_path, self.place.original(ending), compress_type=zipfile.ZIP_STORED)
            try:
                self.path = signal_path(self.recording)
            except (XdfError, OSError) as exc:
                problem = type(exc).__name__
        if problem:
            self.notes.append(f"{self.place.title}: the {ending or 'recording'} file could not be read ({problem})")
            return 0
        eeg, others = self._streams()
        prefixes, reference = self._write_eeg(eeg, self._markers(events))
        if eeg and not prefixes:
            return 0
        prefix = prefixes[0] if prefixes else self.place.prefix('beh')
        return len(prefixes) + self._write_others(others, prefix, reference, originals)

    def _damage(self, file_path):
        if not self.meta.get('error') and self.meta.get('streams'):
            return ''
        reason = self.meta.get('error') or 'no streams'
        return 'damaged file' if os.path.basename(file_path) in reason else reason

    def _streams(self):
        eeg, others = [], []
        for stream in self.meta['streams']:
            if stream.get('channel_format') == 'string':
                continue
            if str(stream.get('type', '')).upper() == 'EEG' and (stream.get('nominal_srate') or 0) > 0:
                eeg.append(stream)
            elif (stream.get('sample_count') or 0) > 0:
                others.append(stream)
        return eeg, others

    def _markers(self, events):
        markers = []
        for stream in self.meta['streams']:
            if stream.get('channel_format') != 'string':
                continue
            found = bw.read_markers(self.path, stream)
            label_markers(found, events)
            carry_labels(found, stream)
            for marker in found:
                marker['rel'] = common_time(stream, marker['t']) - (self.origin if self.origin is not None else 0.0)
                marker['stream'] = stream.get('name') or ''
            markers += found
        return markers

    def _write_eeg(self, streams, markers):
        device, setup_names, final_channels = self._device()
        info = {**device, 'task_name': self.session.phase.event_group.event.name,
                'task_description': f'{self.session.phase.event_group.name} / {_phase_name(self.session)}'.strip(' /')}
        prefixes, reference, used = [], None, set()
        for stream in streams:
            label = bw.unique_label(bw.bids_label(stream.get('name'), 'eeg'), used, stream.get('id'))
            prefix = self.place.prefix('eeg', f'_acq-{label}' if len(streams) > 1 else '')
            names = bw.channel_names(stream.get('channels') or [], int(stream['channel_count']), setup_names)
            try:
                result = bw.write_eeg(self._entry, prefix, self.path, stream, self.origin, names, markers, final_channels, info)
            except (XdfError, OSError, ValueError) as exc:
                self.notes.append(f"{prefix}: EEG stream {stream.get('name')} not converted ({exc})")
                continue
            if not prefixes:
                reference = result['start_rel']
            prefixes.append(prefix)
            self._note_losses(prefix, result)
        return prefixes, reference

    def _device(self):
        device = self.recording.device_instance
        snapshot = device.device_snapshot if device and isinstance(device.device_snapshot, dict) else {}
        final_channels = device.final_channels if device and isinstance(device.final_channels, dict) else {}
        model = snapshot.get('device_model') or {}
        names = {'manufacturer': model.get('manufacturer') or '', 'model': model.get('name') or ''}
        return names, snapshot.get('channels') or [], final_channels

    def _note_losses(self, prefix, result):
        if result['gaps']:
            self.notes.append(f"{prefix}: {result['gaps']} gap(s) in the recording, together {result['gap_seconds']:g} s. "
                              "The EEG file holds the samples without the gaps; events.tsv counts in samples of this file.")
        if result['missing']:
            self.notes.append(f"{prefix}: {result['missing']} sample(s) could not be read (damaged file)")
        if result['markers_outside']:
            self.notes.append(f"{prefix}: {result['markers_outside']} marker(s) outside the EEG recording "
                              "left out of events.tsv")

    def _write_others(self, streams, prefix, reference, originals):
        written, used = 0, set()
        for stream in streams:
            label = bw.unique_label(bw.bids_label(stream.get('type') or stream.get('name'), 'stream'), used, stream.get('id'))
            try:
                result = bw.write_physio(self._entry, prefix, self.path, stream, self.origin, reference, label,
                                         units=_units(stream), originals=originals)
            except (XdfError, OSError, ValueError) as exc:
                self.notes.append(f"{prefix}: stream {stream.get('name')} not converted ({exc})")
                continue
            written += 1
            if result.get('missing'):
                self.notes.append(f"{prefix}: stream {stream.get('name')}: {result['missing']} sample(s) could "
                                  "not be read (damaged file)")
        return written

    @contextmanager
    def _entry(self, name):
        with self.archive.open(name, 'w', force_zip64=True) as entry:
            yield entry


def _usable_recordings(sessions):
    found = defaultdict(list)
    ids = [session.pk for session in sessions]
    for start in range(0, len(ids), SESSIONS_PER_QUERY):
        recordings = Recording.objects.filter(session_id__in=ids[start:start + SESSIONS_PER_QUERY])
        for recording in recordings.select_related('device_instance').order_by('created_at', 'id'):
            if _file_path(recording) and has_signal(recording):
                found[recording.session_id].append(recording)
    return found


def _file_path(recording):
    try:
        path = recording.file.path
    except (ValueError, NotImplementedError):
        return None
    return path if os.path.isfile(path) else None


def _phase_name(session):
    return session.phase.page_group.name if session.phase.page_group_id else ''


def _units(stream):
    kind = str(stream.get('type', '')).lower()
    labels = [str(label).lower() for label in stream.get('channels') or []]
    units = stream.get('units') or []
    count = int(stream.get('channel_count') or 0)
    return [_unit(label, kind) or unit for label, unit in zip([*labels, *[''] * count][:count], [*units, *[''] * count])]


def _unit(label, kind):
    if label.startswith('rr') or 'rr' in label.split('_'):
        return 'ms'
    if 'heart' in kind or 'heart' in label or label in ('hr', 'bpm'):
        return 'bpm'
    return None
