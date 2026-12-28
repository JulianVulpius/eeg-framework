import csv
import io
import os
import zipfile
from datetime import date

from django.core.files.base import ContentFile
from django.test import TestCase

from eeg_api.models import (
    Component, ComponentType, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, Page, PageComponent,
    PageGroupPage, Recording, Session,
)
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin


def read_csv(content):
    text = content.decode('utf-8-sig') if isinstance(content, bytes) else content.lstrip('﻿')
    return list(csv.reader(io.StringIO(text), delimiter=';'))


class ExportTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})[0]
        upload_type = ComponentType.objects.get_or_create(identifier='RECORDING_UPLOAD', defaults={'name': 'Upload'})[0]
        self.mood = MetaDataDefinition.objects.create(name='Mood', expected_data_type='INTEGER')
        self.form = MetaDataGroup.objects.create(name='Mood check')
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.mood, order=1)
        self.before = Component.objects.create(name='Before', component_type=form_type,
                                               parameter={'metadata_group_id': self.form.id})
        self.after = Component.objects.create(name='After', component_type=form_type,
                                              parameter={'metadata_group_id': self.form.id})
        self.upload = Component.objects.create(name='EEG file', component_type=upload_type, parameter={})
        page = Page.objects.create(name='All', scope='ALL')
        for order, comp in enumerate((self.before, self.upload, self.after), start=1):
            PageComponent.objects.create(page=page, component=comp, order=order)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        self.subject.birthday = date(2000, 1, 1)
        self.subject.save()
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        for comp, mood in ((self.before, 3), (self.after, 5)):
            res = self.client.post(f'/api/sessions/{self.session_id}/save_metadata/', {
                'group_id': self.form.id, 'component_id': comp.id,
                'values': [{'definition_id': self.mood.id, 'value': mood}]}, format='json')
            self.assertEqual(res.status_code, 200, res.data)
        session = Session.objects.get(id=self.session_id)
        rec = Recording(session=session, component=self.upload, slot_label='EEG file', recording_type='EEG')
        rec.file.save('subject.csv', ContentFile(b'time;Cz\n0;1\n'), save=True)

    def get(self, **params):
        return self.client.get('/api/export/sessions/', params)

    def test_wide_has_one_column_per_form_use(self):
        rows = read_csv(self.get(event=self.event.id, layout='wide').content)
        header, row = rows[0], rows[1]
        self.assertIn('Mood check · Before - Mood', header)
        self.assertIn('Mood check · After - Mood', header)
        self.assertEqual(row[header.index('Mood check · Before - Mood')], '3')
        self.assertEqual(row[header.index('Mood check · After - Mood')], '5')
        self.assertEqual(row[header.index('subject')], 'S001')
        self.assertEqual(row[header.index('recordings')], '1')

    def test_long_has_one_row_per_answer(self):
        rows = read_csv(self.get(layout='long').content)
        self.assertEqual(rows[0][:3], ['session_id', 'study', 'group'])
        self.assertEqual(len(rows) - 1, 2)
        self.assertEqual({r[rows[0].index('component')] for r in rows[1:]}, {'Before', 'After'})

    def test_filters_and_preview(self):
        preview = self.get(event=self.event.id, preview=1).data
        self.assertEqual(preview['sessions'], 1)
        self.assertEqual((preview['files'], preview['files_bytes'], preview['answers']), (1, 12, 2))
        self.assertEqual(self.get(group=self.group_b.id, preview=1).data['sessions'], 0)
        self.assertEqual(self.get(age_min=80, preview=1).data['sessions'], 0)
        self.assertEqual(self.get(age_min=18, age_max=40, preview=1).data['sessions'], 1)

    def test_zip_contains_csvs_and_files(self):
        os.utime(Recording.objects.get().file.path, (0, 0))
        response = self.get(layout='zip')
        self.assertEqual(response.status_code, 200)
        archive = zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content)))
        names = archive.namelist()
        for expected in ('sessions_wide.csv', 'answers_long.csv', 'devices.csv', 'files.csv', 'README.txt'):
            self.assertIn(expected, names)
        file_rows = read_csv(archive.read('files.csv'))
        path = file_rows[1][file_rows[0].index('path_in_zip')]
        self.assertIn(path, names)
        self.assertEqual(archive.read(path), b'time;Cz\n0;1\n')

    def test_unknown_format_is_rejected(self):
        self.assertEqual(self.get(layout='xlsx').status_code, 400)
