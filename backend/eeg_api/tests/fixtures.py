import os
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.models import (
    Component, ComponentType, EntityMetaDataRegistry, Event, EventGroup, EventGroupPageGroup, EventPageGroup,
    EventSubjectAssignment, Location, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
    MetaDataGroupDefinition, Page, PageComponent, PageGroup, PageGroupPage, Playlist, Role, Session, SubjectProfile,
    TriggerGroup,
)
from eeg_api.services.accounts.accounts import get_profile


def logged_in_client(user=None):
    if user is None:
        User = get_user_model()
        user = User.objects.filter(username='test-admin').first() or User.objects.create_user(
            username='test-admin', password='Test-Admin-123', is_superuser=True)
    client = APIClient()
    client.force_authenticate(user)
    return client


class TempMediaMixin:

    def setUp(self):
        super().setUp()
        self.media_root = tempfile.mkdtemp(prefix='eeg_test_media_')
        self.addCleanup(shutil.rmtree, self.media_root, ignore_errors=True)
        self.cache_root = tempfile.mkdtemp(prefix='eeg_test_cache_')
        self.addCleanup(shutil.rmtree, self.cache_root, ignore_errors=True)
        media_override = override_settings(MEDIA_ROOT=self.media_root,
                                           ANALYSIS_CACHE_DIR=os.path.join(self.cache_root, 'analysis'))
        media_override.enable()
        self.addCleanup(media_override.disable)


class PortableAlias:

    def setUp(self):
        super().setUp()
        kind, allowed = type(self), type(self).databases
        kind.databases = frozenset({*allowed, 'portable'})
        self.addCleanup(setattr, kind, 'databases', allowed)


class StudyFixtureMixin:

    def setUp(self):
        super().setUp()
        self.client = logged_in_client()
        self.event = Event.objects.create(name='Test Study')
        self.group_a = EventGroup.objects.create(event=self.event, name='Placebo')
        self.group_b = EventGroup.objects.create(event=self.event, name='Standard')
        self.intro = PageGroup.objects.create(name='Intro')
        self.recording_a = PageGroup.objects.create(name='Recording A')
        self.recording_b = PageGroup.objects.create(name='Recording B')
        for pg in (self.intro, self.recording_a, self.recording_b):
            EventPageGroup.objects.create(event=self.event, page_group=pg)
        self.phase_a_intro = EventGroupPageGroup.objects.create(event_group=self.group_a, page_group=self.intro, order=1)
        self.phase_a_rec = EventGroupPageGroup.objects.create(event_group=self.group_a, page_group=self.recording_a, order=2)
        self.phase_b_intro = EventGroupPageGroup.objects.create(event_group=self.group_b, page_group=self.intro, order=1)
        self.phase_b_rec = EventGroupPageGroup.objects.create(event_group=self.group_b, page_group=self.recording_b, order=2)
        self.subject = SubjectProfile.objects.create(identifier='S001')
        EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_a)
        EventSubjectAssignment.objects.create(event=self.event, subject=self.subject, group=self.group_b)
        self.location = Location.objects.create(name='Lab 1')

    def launch(self, group, page_group, **extra):
        payload = {
            'event': self.event.id, 'event_group': group.id,
            'subject': self.subject.id, 'page_group': page_group.id, **extra
        }
        return self.client.post('/api/sessions/', payload, format='json')

    def make_session(self, phase=None, subject=None):
        return Session.objects.create(
            subject=subject or self.subject, phase=phase or self.phase_a_intro, start_datetime=timezone.now()
        )


User = get_user_model()
PASSWORD = 'Sehr-sicheres-Passwort-42'


def make_user(username, role_keys=(), roles=(), must_change=False):
    user = User.objects.create_user(username=username, password=PASSWORD)
    profile = get_profile(user)
    profile.roles.set(list(Role.objects.filter(key__in=role_keys)) + list(roles))
    profile.must_change_password = must_change
    profile.save()
    return user


def login(user):
    client = APIClient()
    assert client.login(username=user.username, password=PASSWORD)
    return client


class WorkflowFixture(StudyFixtureMixin):

    def setUp(self):
        super().setUp()
        self.playlist = Playlist.objects.create(name='Faces')
        self.markers = TriggerGroup.objects.create(name='Codes')

    def component(self, kind, name, parameter=None):
        return Component.objects.create(name=name, component_type=ComponentType.objects.get(identifier=kind), parameter=parameter or {})

    def page(self, component, scope='ALL'):
        page = Page.objects.create(name=component.name, scope=scope)
        PageComponent.objects.create(page=page, component=component, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=self.intro.pages.count() + 1)
        return page

    def presentation(self, **more):
        return self.component('PRESENTATION', 'Show faces', {
            'playlist': self.playlist.id, 'trigger_group': self.markers.id, 'required': True, **more})

    def state(self, session_id):
        return self.client.get('/api/sessions/status/').json()[str(session_id)]['state']


class PlanMixin(StudyFixtureMixin):

    def component(self, kind, name, parameter=None):
        return Component.objects.create(name=name, component_type=ComponentType.objects.get(identifier=kind), parameter=parameter or {})

    def page(self, name, *components, scope='ALL'):
        page = Page.objects.create(name=name, scope=scope)
        for order, component in enumerate(components, start=1):
            PageComponent.objects.create(page=page, component=component, order=order)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=self.intro.pages.count() + 1)
        return page

    def question(self, name, kind='INTEGER', **settings):
        return MetaDataDefinition.objects.create(name=name, expected_data_type=kind, **settings)

    def form(self, name, *questions, required=True):
        form = MetaDataGroup.objects.create(name=name)
        for order, question in enumerate(questions, start=1):
            MetaDataGroupDefinition.objects.create(group=form, definition=question, order=order, is_required=required)
        return form

    def extra_form(self, *questions):
        category = MetaDataGroupCategory.objects.create(name='Zusatz')
        form = self.form('Raum', *questions, required=False)
        form.category = category
        form.save()
        EntityMetaDataRegistry.objects.get_or_create(target_table=ContentType.objects.get_for_model(Session),
                                                     allowed_category=category, defaults={'is_active': True})
        return form
