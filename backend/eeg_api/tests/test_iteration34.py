from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (EntityMetaDataRegistry, Event, Location, MetaDataGroup, MetaDataGroupCategory,
                            MetaDataGroupInstance, Playlist, PlaylistStimulus, PresentationRun, Stimulus,
                            SubjectProfile)
from eeg_api.services import learning

from .test_auth import login, make_user


class LearningPathMoreTests(TestCase):
    def setUp(self):
        self.anna = make_user('anna', role_keys=['admin'])
        self.client = login(self.anna)
        self.stimulus = Stimulus.objects.create(name='Lernpfad: Entspannen', type='CUSTOM', duration=5,
                                                description='Bitte entspannen', created_by=self.anna)
        self.playlist = Playlist.objects.create(name='Lernpfad: Playlist', created_by=self.anna)
        PlaylistStimulus.objects.create(playlist=self.playlist, stimulus=self.stimulus, order=1)
        PresentationRun.objects.create(playlist=self.playlist, playlist_name=self.playlist.name, created_by=self.anna,
                                       started_at=timezone.now())
        self.category = MetaDataGroupCategory.objects.create(name='Lernpfad: Persönliches')
        self.form = MetaDataGroup.objects.create(name='Lernpfad: Tagesform', category=self.category, created_by=self.anna)
        subject_type = ContentType.objects.get_for_model(SubjectProfile)
        EntityMetaDataRegistry.objects.create(target_table=subject_type, allowed_category=self.category, created_by=self.anna)
        self.subject = SubjectProfile.objects.create(identifier='LP-001', created_by=self.anna)
        MetaDataGroupInstance.objects.create(group=self.form, content_type=subject_type, object_id=self.subject.id,
                                             created_by=self.anna)
        self.location = Location.objects.create(name='Lernpfad: Labor 1')

    def test_the_whole_way_is_cleaned_up(self):
        counts = self.client.get('/api/tutorial/learning/').data['counts']
        for kind in ('stimuli', 'playlists', 'runs', 'additional', 'registry', 'form_categories', 'locations', 'forms', 'subjects'):
            self.assertEqual(counts[kind], 1, kind)
        answer = self.client.delete('/api/tutorial/learning/')
        self.assertEqual(answer.status_code, 200, answer.data)
        for model in (Stimulus, Playlist, PresentationRun, MetaDataGroupCategory, EntityMetaDataRegistry,
                      MetaDataGroupInstance, MetaDataGroup, Location, SubjectProfile):
            self.assertFalse(model.objects.exists(), model.__name__)

    def test_what_real_work_still_uses_stays(self):
        real_playlist = Playlist.objects.create(name='Echte Playlist', created_by=self.anna)
        PlaylistStimulus.objects.create(playlist=real_playlist, stimulus=self.stimulus, order=1)
        MetaDataGroup.objects.create(name='Echtes Formular', category=self.category, created_by=self.anna)
        Event.objects.create(name='Echte Studie', location=self.location)
        deleted, kept = learning.remove(self.anna)
        self.assertTrue(Stimulus.objects.filter(pk=self.stimulus.pk).exists())
        self.assertTrue(MetaDataGroupCategory.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Location.objects.filter(pk=self.location.pk).exists())
        self.assertFalse(Playlist.objects.filter(pk=self.playlist.pk).exists())
        self.assertEqual(learning.preview(self.anna)['counts']['locations'], 0)
        self.assertTrue(any('Entspannen' in entry for entry in kept))

    def test_without_the_right_categories_and_locations_stay(self):
        lead = make_user('lena', role_keys=['experimenter'])
        counts = learning.preview(lead)['counts']
        self.assertEqual(counts['form_categories'], 0)
        self.assertEqual(counts['locations'], 0)
