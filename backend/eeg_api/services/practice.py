from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone

from eeg_api.models import (
    Component,
    ComponentType,
    Event,
    EventGroup,
    EventGroupPageGroup,
    EventPageGroup,
    EventRole,
    EventStaffAssignment,
    EventSubjectAssignment,
    MetaDataCategory,
    MetaDataDefinition,
    MetaDataGroup,
    MetaDataGroupCategory,
    MetaDataGroupDefinition,
    MetaDataGroupInstance,
    Page,
    PageComponent,
    PageGroup,
    PageGroupPage,
    Session,
    SubjectProfile,
)
from eeg_api.services.answer_values import upsert_metadata_values
from eeg_api.services.coded_error import CodedError
from eeg_api.services.snapshots import build_session_snapshot

PREFIX = 'Übung'
WELCOME_HTML = (
    '<h2>Willkommen zur Übung</h2>'
    '<p>Das ist eine Übungsstudie. Hier kann nichts kaputtgehen. Alles, was Sie eingeben, wird mit '
    '„Übungsstudie löschen“ wieder entfernt.</p>'
    '<p><em>This is a practice study. Everything entered here is removed again with “Delete practice study”.</em></p>'
)
CAFFEINE = ['Kaffee', 'Schwarzer Tee', 'Grüner Tee', 'Mate', 'Energydrink', 'Cola oder andere Limonade mit Koffein',
            'Schokolade oder Kakao', 'Koffeintabletten', 'Nichts davon']
QUESTIONS = [
    ('Befinden', 'SCALE', {'min_value': 1, 'max_value': 5, 'scale_min_label': 'schlecht', 'scale_max_label': 'sehr gut'}, True),
    ('Schlaf (Stunden)', 'INTEGER', {'min_value': 0, 'max_value': 16}, True),
    ('Koffein heute', 'MULTI_CHOICE', {'choices': CAFFEINE, 'exclusive_choices': ['Nichts davon']}, False),
    ('Anmerkung', 'STRING', {'max_length': 200}, False),
]
DONE_ANSWERS = {'Befinden': 4, 'Schlaf (Stunden)': 7, 'Koffein heute': ['Kaffee', 'Grüner Tee'], 'Anmerkung': 'Beispiel'}


class PracticeError(CodedError):
    pass


def label(user, text):
    return f"{PREFIX}: {text} ({user.username})"


def _component_type(identifier, name):
    found = ComponentType.objects.filter(identifier=identifier).first()
    if found:
        return found
    base, n = name, 2
    while ComponentType.objects.filter(name=name).exists():
        name, n = f"{base} {n}", n + 1
    return ComponentType.objects.create(identifier=identifier, name=name)


def _category(model, name):
    found = model.objects.filter(name__iexact=name).first()
    return found or model.objects.create(name=name)


def practice_info(profile):
    state = (profile.tutorial or {}).get('practice') or {}
    event = Event.objects.filter(pk=state.get('event'), is_practice=True).first() if state.get('event') else None
    if event is None:
        return None
    subjects = list(SubjectProfile.objects.filter(pk__in=state.get('subjects') or []).order_by('identifier')
                    .values('id', 'identifier'))
    return {'event': {'id': event.id, 'name': event.name}, 'group': state.get('group'), 'phase': state.get('phase'),
            'page_group': state.get('page_group'), 'form': state.get('form'), 'subjects': subjects,
            'created_at': state.get('created_at')}


def create_practice(user, profile):
    info = practice_info(profile)
    if info is not None:
        return info
    username = user.username
    if Event.objects.filter(name=label(user, 'Studie')).exists():
        raise PracticeError('PRACTICE_NAME_TAKEN', f"A study named '{label(user, 'Studie')}' already exists.")
    ids = {'subjects': [], 'definitions': [], 'components': []}
    with transaction.atomic():
        input_category = _category(MetaDataCategory, 'Probandenangabe')
        form = MetaDataGroup.objects.create(
            name=label(user, 'Fragebogen'), category=_category(MetaDataGroupCategory, 'Fragebogen'),
            description='Fragebogen der Übungsstudie (Rundgang)')
        definitions = {}
        for order, (name, data_type, settings, required) in enumerate(QUESTIONS, start=1):
            definition = MetaDataDefinition.objects.create(
                name=label(user, name), expected_data_type=data_type, category=input_category,
                description='Frage der Übungsstudie', **settings)
            MetaDataGroupDefinition.objects.create(group=form, definition=definition, order=order, is_required=required)
            definitions[name] = definition
            ids['definitions'].append(definition.id)

        text_type = _component_type('TEXT_BLOCK', 'Text')
        form_type = _component_type('METADATA_FORM', 'Metadata')
        welcome = Component.objects.create(name=label(user, 'Begrüßung'), component_type=text_type,
                                           parameter={'text': WELCOME_HTML}, description='Rundgang')
        questionnaire = Component.objects.create(
            name=label(user, 'Fragebogen'), component_type=form_type,
            parameter={'metadata_group_id': form.id, 'show_title': True}, description='Rundgang')
        ids['components'] = [welcome.id, questionnaire.id]
        page = Page.objects.create(name=label(user, 'Fragebogen'), scope=Page.Scope.ALL, description='Rundgang')
        PageComponent.objects.create(page=page, component=welcome, order=1)
        PageComponent.objects.create(page=page, component=questionnaire, order=2)
        page_group = PageGroup.objects.create(name=label(user, 'Termin'), description='Termin der Übungsstudie')
        PageGroupPage.objects.create(page_group=page_group, page=page, order=1)

        now = timezone.now()
        event = Event.objects.create(
            name=label(user, 'Studie'), is_practice=True, event_start=now - timedelta(days=1),
            event_end=now + timedelta(days=30),
            description='Übungsstudie der Rundgänge (im Hilfemenü unter Rundgänge). Wird mit „Übungsstudie löschen“ entfernt.')
        EventPageGroup.objects.create(event=event, page_group=page_group)
        group = EventGroup.objects.create(event=event, name='Übungsgruppe', description='Rundgang')
        phase = EventGroupPageGroup.objects.create(event_group=group, page_group=page_group, order=1)
        role = EventRole.objects.create(event=event, name='Übung', description='Rechte in der Übungsstudie',
                                        permissions={'studies': 'delete', 'sessions': 'delete'})
        EventStaffAssignment.objects.create(user=user, role=role)

        for number in (1, 2):
            identifier = f"UEB-{username}-{number}"[:100]
            if SubjectProfile.objects.filter(identifier=identifier).exists():
                identifier = f"UEB-{user.id}-{number}-{int(now.timestamp())}"
            subject = SubjectProfile.objects.create(identifier=identifier, gender=None)
            EventSubjectAssignment.objects.create(event=event, subject=subject, group=group)
            ids['subjects'].append(subject.id)

        done = Session.objects.create(subject_id=ids['subjects'][1], phase=phase, start_datetime=now - timedelta(hours=2))
        done.snapshot = build_session_snapshot(done)
        done.save(update_fields=['snapshot'])
        instance = MetaDataGroupInstance.objects.create(
            group=form, content_type=ContentType.objects.get_for_model(Session), object_id=done.id,
            creation_source=MetaDataGroupInstance.CreationSource.COMPONENT, component=questionnaire)
        upsert_metadata_values(instance, [{'definition': definitions[name].id, 'value': value}
                                          for name, value in DONE_ANSWERS.items()])

        state = dict(profile.tutorial or {})
        state['practice'] = {
            'event': event.id, 'group': group.id, 'phase': phase.id, 'page_group': page_group.id, 'page': page.id,
            'form': form.id, 'role': role.id, 'created_at': now.isoformat(), **ids,
        }
        profile.tutorial = state
        profile.save(update_fields=['tutorial'])
    return practice_info(profile)


def _delete(queryset, kept):
    for obj in queryset:
        try:
            obj.delete()
        except ProtectedError:
            kept.append(f"{obj._meta.verbose_name} #{obj.pk}")


def delete_practice(profile):
    state = (profile.tutorial or {}).get('practice') or {}
    kept = []
    with transaction.atomic():
        event = Event.objects.filter(pk=state.get('event'), is_practice=True).first()
        if event is not None:
            sessions = Session.objects.filter(phase__event_group__event=event)
            _delete(sessions, kept)
            event.delete()
        _delete(PageGroup.objects.filter(pk=state.get('page_group'), name__startswith=PREFIX), kept)
        _delete(Page.objects.filter(pk=state.get('page'), name__startswith=PREFIX), kept)
        _delete(Component.objects.filter(pk__in=state.get('components') or [], name__startswith=PREFIX), kept)
        _delete(SubjectProfile.objects.filter(pk__in=state.get('subjects') or [], identifier__startswith='UEB-'), kept)
        form = MetaDataGroup.objects.filter(pk=state.get('form'), name__startswith=PREFIX).first()
        if form is not None and not Component.objects.filter(parameter__metadata_group_id=form.id).exists():
            _delete([form], kept)
        _delete(MetaDataDefinition.objects.filter(pk__in=state.get('definitions') or [], name__startswith=PREFIX)
                .exclude(groups__isnull=False), kept)
        new_state = dict(profile.tutorial or {})
        new_state.pop('practice', None)
        profile.tutorial = new_state
        profile.save(update_fields=['tutorial'])
    return kept
