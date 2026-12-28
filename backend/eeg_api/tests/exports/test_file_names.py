import io
import os
import tempfile
import time
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import TestCase, override_settings

from eeg_api.models import MediaAsset, MetaDataGroup, MetaDataGroupInstance, Recording, Session, Stimulus
from eeg_api.services.signals.xdf_writer import demo_recording
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin
from eeg_api.trash import trash_root


def files_in(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in Path(folder).rglob('*') if path.is_file()}


class FileCase(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def recording(self, name, content=b'used', session=None):
        recording = Recording(session=session or self.session, recording_type='EEG')
        recording.file.save(name, ContentFile(content), save=True)
        return recording

    def delete(self, recording):
        with self.captureOnCommitCallbacks(execute=True):
            answer = self.client.delete(f'/api/recordings/{recording.pk}/')
        self.assertEqual(answer.status_code, 204)

    def media(self):
        return files_in(self.media_root)


class SameNameTests(FileCase):

    def test_two_files_of_the_same_name_both_stay_in_the_trash(self):
        for content in (b'first', b'second', b'third'):
            self.delete(self.recording('ruhe.csv', content))
        kept = files_in(trash_root())
        self.assertEqual(sorted(kept.values()), [b'first', b'second', b'third'])
        for name in kept:
            self.assertRegex(name, r'^\d{4}-\d\d-\d\d/recordings/eeg/Test_Study/\d+/ruhe[^/]*\.csv$')

    def test_a_file_that_a_second_row_still_names_is_kept(self):
        first = self.recording('ruhe.csv')
        second = Recording.objects.create(session=self.session, recording_type='EEG', file=first.file.name)
        self.delete(first)
        self.assertEqual(self.media(), {second.file.name: b'used'})
        self.delete(second)
        self.assertEqual(list(files_in(trash_root()).values()), [b'used'])
        self.assertFalse(os.path.exists(second.file.path))

    def test_lsl_files_of_the_same_name_do_not_replace_each_other(self):
        incoming = tempfile.TemporaryDirectory(prefix='eeg_incoming_')
        self.addCleanup(incoming.cleanup)
        contents = {len(content): content for content in (demo_recording(seconds=seconds) for seconds in (2, 3, 4))}
        first, second, third = contents
        with override_settings(EEG_LSL_INCOMING_DIR=incoming.name):
            for content in contents.values():
                path = Path(incoming.name, 'sub-1.xdf')
                path.write_bytes(content)
                os.utime(path, (time.time() - 60, time.time() - 60))
                answer = self.client.post('/api/lsl/import/', {'session': self.session.id, 'file': 'sub-1.xdf'}, format='json')
                self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual({name: len(content) for name, content in files_in(incoming.name).items()},
                         {'imported/sub-1.xdf': first, 'imported/sub-1_2.xdf': second, 'imported/sub-1_3.xdf': third})
        self.assertEqual([recording.file.size for recording in Recording.objects.order_by('pk')], [first, second, third])


class CleanupOrphansTests(FileCase):

    def setUp(self):
        super().setUp()
        self.delete(self.recording('alt.csv', b'deleted earlier'))
        self.recording('Prüfung Müller.csv')
        for model, name in ((Stimulus, 'ton.mp3'), (MediaAsset, 'bild.png')):
            entry = model(name='Ton') if model is Stimulus else model()
            entry.file.save(name, ContentFile(b'used'), save=True)
            os.utime(entry.file.path, (0, 0))
        for name in ('recordings/übrig.csv', 'recordings/eeg/Test_Study/Größe.csv', 'stimuli/alt/leer/rest.mp3', 'assets/rest.png',
                     'notizen/bleibt.txt'):
            path = Path(self.media_root, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'nobody')
            os.utime(path, (0, 0))
        Path(self.media_root, 'recordings', 'gerade.csv').write_bytes(b'arriving')
        form = MetaDataGroup.objects.create(name='Fragen')
        kind = ContentType.objects.get_for_model(Session)
        self.used = MetaDataGroupInstance.objects.create(group=form, content_type=kind, object_id=self.session.pk)
        self.orphan = MetaDataGroupInstance.objects.create(group=form, content_type=kind, object_id=self.session.pk + 999)

    def run_command(self, *options):
        output = io.StringIO()
        call_command('cleanup_orphans', *options, stdout=output, no_color=True)
        return output.getvalue()

    def forms(self):
        return set(MetaDataGroupInstance.objects.values_list('pk', flat=True))

    def test_the_report_changes_nothing_and_names_what_is_left_over(self):
        before = self.media()
        report = self.run_command()
        self.assertEqual((self.media(), self.forms()), (before, {self.used.pk, self.orphan.pk}))
        named = {line.split('  (')[0].strip().replace(os.sep, '/') for line in report.splitlines() if line.endswith(' MB)')}
        self.assertEqual(named, {'recordings/übrig.csv', 'recordings/eeg/Test_Study/Größe.csv', 'stimuli/alt/leer/rest.mp3',
                                 'assets/rest.png'})
        self.assertIn(f"#{self.orphan.pk} 'Fragen'", report)
        self.assertNotIn(f"#{self.used.pk} 'Fragen'", report)

    def test_only_what_nobody_uses_is_deleted(self):
        self.run_command('--delete')
        left = self.media()
        self.assertEqual(sorted(left.values()), [b'arriving', b'deleted earlier', b'nobody', b'used', b'used', b'used'])
        self.assertEqual({name.rsplit('/', 1)[-1] for name, content in left.items() if content == b'used'},
                         {'Prüfung_Müller.csv', 'ton.mp3', 'bild.png'})
        self.assertEqual(left['notizen/bleibt.txt'], b'nobody')
        self.assertEqual(self.forms(), {self.used.pk})
        self.assertFalse(Path(self.media_root, 'stimuli', 'alt').exists())
        for recording in Recording.objects.all():
            self.assertEqual(Path(recording.file.path).read_bytes(), b'used')

    def test_the_trash_is_only_emptied_when_asked(self):
        self.run_command('--empty-trash')
        self.assertEqual(files_in(trash_root()), {})
        self.assertEqual(len(self.media()), 9)
