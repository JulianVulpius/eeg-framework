import contextlib
import os
import tempfile
import zipfile

from django.utils import timezone

from eeg_api.models import Recording
from eeg_api.services import bids_writer as bw
from eeg_api.services.lsl_import import current_metadata, lsl_events
from eeg_api.services.signal_files import carry_labels, has_signal, signal_path
from eeg_api.services.utils import age_on
from eeg_api.services.xdf import XdfError, common_time
from eeg_api.services.xdf_data import label_markers

SEX = {'M': 'M', 'F': 'F', 'O': 'O'}


def _ending(path):
    return os.path.splitext(path)[1].lower() or 'recording'


def _file_path(recording):
    try:
        path = recording.file.path
    except (ValueError, NotImplementedError):
        return None
    return path if os.path.isfile(path) else None


class BidsExport:
    def __init__(self, sessions, originals=True):
        self.sessions = list(sessions)
        self.originals = originals
        self.items = []
        by_session = {}
        ids = [session.pk for session in self.sessions]
        for start in range(0, len(ids), 500):
            for recording in (Recording.objects.filter(session_id__in=ids[start:start + 500])
                              .select_related('device_instance').order_by('created_at', 'id')):
                by_session.setdefault(recording.session_id, []).append(recording)
        for session in self.sessions:
            recordings = [r for r in by_session.get(session.pk, []) if _file_path(r) and has_signal(r)]
            if recordings:
                self.items.append((session, recordings))
        self.notes = []

    def summary(self):
        return {
            'sessions': len(self.sessions),
            'xdf_sessions': len(self.items),
            'xdf_files': sum(len(recs) for _s, recs in self.items),
            'subjects': len({s.subject_id for s, _r in self.items}),
            'files_bytes': sum(os.path.getsize(_file_path(r)) for _s, recs in self.items for r in recs),
        }

    def _labels(self):
        subject_labels, session_labels = {}, {}
        used_subjects = set()
        used_sessions = {}
        for session, _recs in self.items:
            subject = session.subject
            if session.subject_id not in subject_labels:
                subject_labels[session.subject_id] = bw.unique_label(
                    bw.bids_label(subject.identifier, f"S{session.subject_id}"), used_subjects, session.subject_id)
            used = used_sessions.setdefault(session.subject_id, set())
            phase = session.phase
            name = phase.page_group.name if phase.page_group_id else ''
            base = bw.bids_label(name, f"phase{phase.pk}")
            session_labels[session.pk] = bw.unique_label(base, used, phase.pk)
        return subject_labels, session_labels

    def zip_file(self):
        handle = tempfile.SpooledTemporaryFile(max_size=50 * 1024 * 1024)
        with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
            self.write(archive)
        handle.seek(0)
        return handle

    def write(self, archive):
        @contextlib.contextmanager
        def open_entry(name):
            with archive.open(name, 'w', force_zip64=True) as entry:
                yield entry

        subject_labels, session_labels = self._labels()
        studies = []
        participants = {}
        sessions_rows = {}
        converted = 0
        for session, recordings in self.items:
            sub = subject_labels[session.subject_id]
            ses = session_labels[session.pk]
            event = session.phase.event_group.event
            if event.name not in studies:
                studies.append(event.name)
            task = bw.bids_label(event.name, 'study')
            day = timezone.localtime(session.start_datetime).date()
            age = age_on(session.subject.birthday, day)
            participants.setdefault(sub, {'sex': SEX.get(session.subject.gender or '', None), 'age': age})
            sessions_rows.setdefault(sub, []).append([
                f"ses-{ses}", event.name, session.phase.event_group.name,
                session.phase.page_group.name if session.phase.page_group_id else '', age,
            ])
            events = lsl_events(session.pk)
            for run, recording in enumerate(recordings, start=1):
                run_part = f"_run-{run}" if len(recordings) > 1 else ''
                converted += self._write_recording(open_entry, archive, recording, sub, ses, task, run_part,
                                                   events, event, session)

        name = studies[0] if len(studies) == 1 else 'EEG Framework export'
        archive.writestr('dataset_description.json', bw.dataset_description(name))
        archive.writestr('participants.tsv', bw.tsv(
            ['participant_id', 'sex', 'age'],
            [[f"sub-{sub}", data['sex'], data['age']] for sub, data in sorted(participants.items())]))
        archive.writestr('participants.json', bw.json_bytes({
            'participant_id': {'Description': 'Pseudonym of the subject in the EEG Framework (letters and digits only).'},
            'sex': {'Description': 'Sex as entered in the subject profile.',
                    'Levels': {'M': 'male', 'F': 'female', 'O': 'other'}},
            'age': {'Description': 'Age at the first exported session.', 'Units': 'years'},
        }))
        for sub, rows in sessions_rows.items():
            archive.writestr(f"sub-{sub}/sub-{sub}_sessions.tsv", bw.tsv(
                ['session_id', 'study', 'group', 'phase', 'age'], rows))
            archive.writestr(f"sub-{sub}/sub-{sub}_sessions.json", bw.json_bytes({
                'study': {'Description': 'Study (event) in the EEG Framework.'},
                'group': {'Description': 'Group of the study the session belongs to.'},
                'phase': {'Description': 'Phase (page group) of the session.'},
                'age': {'Description': 'Age at the session.', 'Units': 'years'},
            }))
        archive.writestr('README.md', self._readme(studies, converted))
        return converted

    def _write_recording(self, open_entry, archive, recording, sub, ses, task, run_part, events, event, session):
        path = _file_path(recording)
        meta = current_metadata(recording)
        if meta.get('error') or not meta.get('streams'):
            reason = meta.get('error') or 'no streams'
            reason = 'damaged file' if os.path.basename(path) in reason else reason
            self.notes.append(f"sub-{sub} ses-{ses}{run_part}: the {_ending(path)} file could not be read ({reason})")
            return 0
        if self.originals:
            archive.write(path, f"sourcedata/sub-{sub}/ses-{ses}/sub-{sub}_ses-{ses}{run_part}_original{os.path.splitext(path)[1].lower()}",
                          compress_type=zipfile.ZIP_STORED)
        try:
            path = signal_path(recording)
        except (XdfError, OSError) as exc:
            self.notes.append(f"sub-{sub} ses-{ses}{run_part}: the {_ending(path)} file could not be read ({type(exc).__name__})")
            return 0
        origin = meta.get('start_timestamp')
        streams = meta['streams']

        markers = []
        for stream in streams:
            if stream.get('channel_format') != 'string':
                continue
            items = bw.read_markers(path, stream)
            label_markers(items, events)
            carry_labels(items, stream)
            for item in items:
                item['rel'] = common_time(stream, item['t']) - (origin if origin is not None else 0.0)
                item['stream'] = stream.get('name') or ''
            markers.extend(items)

        eeg_streams = [s for s in streams if str(s.get('type', '')).upper() == 'EEG'
                       and s.get('channel_format') != 'string' and (s.get('nominal_srate') or 0) > 0]
        others = [s for s in streams if s not in eeg_streams and s.get('channel_format') != 'string'
                  and (s.get('sample_count') or 0) > 0]
        device = recording.device_instance
        snapshot = device.device_snapshot if device and isinstance(device.device_snapshot, dict) else {}
        model = snapshot.get('device_model') or {}
        setup_names = snapshot.get('channels') or []
        final_channels = device.final_channels if device and isinstance(device.final_channels, dict) else {}
        info = {
            'task_name': event.name,
            'task_description': f"{session.phase.event_group.name} / "
                                f"{session.phase.page_group.name if session.phase.page_group_id else ''}".strip(' /'),
            'manufacturer': model.get('manufacturer') or '',
            'model': model.get('name') or '',
        }

        written = 0
        reference = None
        folder = f"sub-{sub}/ses-{ses}"
        for stream in eeg_streams:
            acq = f"_acq-{bw.bids_label(stream.get('name'), 'eeg')}" if len(eeg_streams) > 1 else ''
            prefix = f"{folder}/eeg/sub-{sub}_ses-{ses}_task-{task}{acq}{run_part}"
            names = bw.channel_names(stream.get('channels') or [], int(stream['channel_count']), setup_names)
            try:
                result = bw.write_eeg(open_entry, prefix, path, stream, origin, names, markers, final_channels, info)
            except (XdfError, OSError, ValueError) as exc:
                self.notes.append(f"{prefix}: EEG stream {stream.get('name')} not converted ({exc})")
                continue
            written += 1
            if reference is None:
                reference = result['start_rel']
                base_prefix = prefix
            if result['gaps']:
                self.notes.append(f"{prefix}: {result['gaps']} gap(s) in the recording, together {result['gap_seconds']:g} s. "
                                  "The EEG file holds the samples without the gaps; events.tsv counts in samples of this file.")
            if result['missing']:
                self.notes.append(f"{prefix}: {result['missing']} sample(s) could not be read (damaged file)")
            if result['markers_outside']:
                self.notes.append(f"{prefix}: {result['markers_outside']} marker(s) outside the EEG recording "
                                  "left out of events.tsv")
        if eeg_streams and reference is None:
            return written
        if reference is None:
            base_prefix = f"{folder}/beh/sub-{sub}_ses-{ses}_task-{task}{run_part}"
        used = set()
        for stream in others:
            label = bw.unique_label(bw.bids_label(stream.get('type') or stream.get('name'), 'stream'), used,
                                    stream.get('id'))
            try:
                result = bw.write_physio(open_entry, base_prefix, path, stream, origin, reference, label,
                                         units=self._units(stream), originals=self.originals)
                if result.get('missing'):
                    self.notes.append(f"{base_prefix}: stream {stream.get('name')}: {result['missing']} sample(s) could "
                                      "not be read (damaged file)")
                written += 1
            except (XdfError, OSError, ValueError) as exc:
                self.notes.append(f"{base_prefix}: stream {stream.get('name')} not converted ({exc})")
        return written

    @staticmethod
    def _units(stream):
        kind = str(stream.get('type', '')).lower()
        labels = [str(label).lower() for label in (stream.get('channels') or [])]
        units = []
        for i in range(int(stream.get('channel_count') or 0)):
            label = labels[i] if i < len(labels) else ''
            if 'rr' in label.split('_') or label.startswith('rr'):
                units.append('ms')
            elif 'heart' in kind or 'heart' in label or label in ('hr', 'bpm'):
                units.append('bpm')
            else:
                units.append(None)
        return units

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
            '* `sourcedata/` - the original files as they were uploaded, renamed. Their headers can still contain names or dates of birth.'
            if self.originals else '* The original files were left out of this package. They are in the EEG Framework.',
            '* `participants.tsv`, `sub-*_sessions.tsv` - pseudonym, sex, age; study, group and phase per session.',
            '',
            '## Notes',
            '',
            f"* PowerLineFrequency is set to {bw.POWER_LINE_HZ} Hz (Europe); EEGReference is not recorded (`n/a`).",
            '* Times use the common LSL time axis of each XDF file (stream clock + clock offset, with its drift). CSV, BDF and EDF files bring their own time, starting at 0.',
            '* Read with MNE-BIDS (`mne_bids.read_raw_bids`) or EEGLAB (bids-matlab-tools); check with the',
            '  BIDS validator (https://bids-standard.github.io/bids-validator/).',
        ]
        if self.notes:
            lines += ['', '## Problems', ''] + [f"* {note}" for note in self.notes]
        return '\n'.join(lines) + '\n'
