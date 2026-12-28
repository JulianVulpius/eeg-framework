from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, Event, EventGroup, EventGroupPageGroup, EventPageGroup, EventRole, EventStaffAssignment,
    EventSubjectAssignment, MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
    MetaDataGroupDefinition, MetaDataGroupInstance, Page, PageComponent, PageGroup, PageGroupPage, Session,
    SubjectProfile,
)
from eeg_api.services.coded_error import CodedError
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.sessions.snapshots import build_session_snapshot

WELCOME_HTML = (
    '<h2>Willkommen zur Übung</h2>'
    '<p>Das ist eine Übungsstudie. Hier kann nichts kaputtgehen. Alles, was Sie eingeben, wird mit '
    '„Übungsstudie löschen“ wieder entfernt.</p>'
    '<p><em>This is a practice study. Everything entered here is removed again with “Delete practice study”.</em></p>'
)
CAFFEINE = ['Kaffee', 'Schwarzer Tee', 'Grüner Tee', 'Mate', 'Energydrink', 'Cola oder andere Limonade mit Koffein',
            'Schokolade oder Kakao', 'Koffeintabletten', 'Nichts davon']
CAFFEINE_EN = ['Coffee', 'Black tea', 'Green tea', 'Mate', 'Energy drink', 'Cola or other soft drink with caffeine',
               'Chocolate or cocoa', 'Caffeine tablets', 'None of these']
TEXTS = {
    'de': {
        'prefix': 'Übung', 'study': 'Studie', 'appointment': 'Termin', 'questionnaire': 'Fragebogen',
        'welcome': 'Begrüßung', 'tour': 'Rundgang',
        'group': 'Übungsgruppe', 'role': 'Übung', 'role_about': 'Rechte in der Übungsstudie',
        'form_about': 'Fragebogen der Übungsstudie (Rundgang)', 'question_about': 'Frage der Übungsstudie',
        'appointment_about': 'Termin der Übungsstudie', 'input_category': 'Probandenangabe',
        'study_about': 'Übungsstudie der Rundgänge (im Hilfemenü unter Rundgänge). Wird mit „Übungsstudie löschen“ entfernt.',
        'mood': 'Befinden', 'mood_low': 'schlecht', 'mood_high': 'sehr gut', 'sleep': 'Schlaf (Stunden)',
        'caffeine': 'Koffein heute', 'caffeine_choices': CAFFEINE, 'remark': 'Anmerkung', 'example': 'Beispiel',
    },
    'en': {
        'prefix': 'Practice', 'study': 'Study', 'appointment': 'Appointment', 'questionnaire': 'Questionnaire',
        'welcome': 'Welcome', 'tour': 'Tour',
        'group': 'Practice group', 'role': 'Practice', 'role_about': 'Rights in the practice study',
        'form_about': 'Questionnaire of the practice study (tour)', 'question_about': 'Question of the practice study',
        'appointment_about': 'Appointment of the practice study', 'input_category': 'Subject input',
        'study_about': 'Practice study of the tours (in the help menu under Tours). “Delete practice study” removes it.',
        'mood': 'Mood', 'mood_low': 'bad', 'mood_high': 'very good', 'sleep': 'Sleep (hours)',
        'caffeine': 'Caffeine today', 'caffeine_choices': CAFFEINE_EN, 'remark': 'Remark', 'example': 'Example',
    },
}


def texts_of(profile):
    return TEXTS.get(profile.language, TEXTS['de'])


def _questions(texts):
    choices = texts['caffeine_choices']
    return [
        (texts['mood'], 'SCALE', {'min_value': 1, 'max_value': 5, 'scale_min_label': texts['mood_low'],
                                  'scale_max_label': texts['mood_high']}, True, 4),
        (texts['sleep'], 'INTEGER', {'min_value': 0, 'max_value': 16}, True, 7),
        (texts['caffeine'], 'MULTI_CHOICE', {'choices': choices, 'exclusive_choices': [choices[-1]]}, False,
         [choices[0], choices[2]]),
        (texts['remark'], 'STRING', {'max_length': 200}, False, texts['example']),
    ]


class PracticeError(CodedError):
    pass


def _named_for_practice(queryset):
    return queryset.filter(name__regex=f"^({'|'.join(texts['prefix'] for texts in TEXTS.values())})")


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


def _create_form(name, texts):
    input_category = _category(MetaDataCategory, texts['input_category'])
    form = MetaDataGroup.objects.create(
        name=name(texts['questionnaire']), category=_category(MetaDataGroupCategory, texts['questionnaire']),
        description=texts['form_about'])
    definitions, answers = [], []
    for order, (question, data_type, settings, required, answer) in enumerate(_questions(texts), start=1):
        definition = MetaDataDefinition.objects.create(
            name=name(question), expected_data_type=data_type, category=input_category,
            description=texts['question_about'], **settings)
        MetaDataGroupDefinition.objects.create(group=form, definition=definition, order=order, is_required=required)
        definitions.append(definition)
        answers.append({'definition': definition.id, 'value': answer})
    return form, definitions, answers


def _create_page(name, texts, form):
    text_type = _component_type('TEXT_BLOCK', 'Text')
    form_type = _component_type('METADATA_FORM', 'Metadata')
    welcome = Component.objects.create(name=name(texts['welcome']), component_type=text_type,
                                       parameter={'text': WELCOME_HTML}, description=texts['tour'])
    questionnaire = Component.objects.create(
        name=name(texts['questionnaire']), component_type=form_type,
        parameter={'metadata_group_id': form.id, 'show_title': True}, description=texts['tour'])
    page = Page.objects.create(name=name(texts['questionnaire']), scope=Page.Scope.ALL, description=texts['tour'])
    PageComponent.objects.create(page=page, component=welcome, order=1)
    PageComponent.objects.create(page=page, component=questionnaire, order=2)
    return page, welcome, questionnaire


def _create_study(user, name, texts, page_group, now):
    event = Event.objects.create(
        name=name(texts['study']), is_practice=True, event_start=now - timedelta(days=1),
        event_end=now + timedelta(days=30), description=texts['study_about'])
    EventPageGroup.objects.create(event=event, page_group=page_group)
    group = EventGroup.objects.create(event=event, name=texts['group'], description=texts['tour'])
    phase = EventGroupPageGroup.objects.create(event_group=group, page_group=page_group, order=1)
    role = EventRole.objects.create(event=event, name=texts['role'], description=texts['role_about'],
                                    permissions={'studies': 'delete', 'sessions': 'delete'})
    EventStaffAssignment.objects.create(user=user, role=role)
    return event, group, phase, role


def _create_subject(user, number, now):
    identifier = f"UEB-{user.username}-{number}"[:100]
    if SubjectProfile.objects.filter(identifier=identifier).exists():
        identifier = f"UEB-{user.id}-{number}-{int(now.timestamp())}"
    return SubjectProfile.objects.create(identifier=identifier, gender=None)


def _answer_form(session, form, questionnaire, answers):
    instance = MetaDataGroupInstance.objects.create(
        group=form, content_type=ContentType.objects.get_for_model(Session), object_id=session.id,
        creation_source=MetaDataGroupInstance.CreationSource.COMPONENT, component=questionnaire)
    upsert_metadata_values(instance, answers)


def create_practice(user, profile):
    info = practice_info(profile)
    if info is not None:
        return info
    texts = texts_of(profile)

    def name(text):
        return f"{texts['prefix']}: {text} ({user.username})"

    if Event.objects.filter(name=name(texts['study'])).exists():
        raise PracticeError('PRACTICE_NAME_TAKEN', f"A study named '{name(texts['study'])}' already exists.")
    with transaction.atomic():
        form, definitions, answers = _create_form(name, texts)
        page, welcome, questionnaire = _create_page(name, texts, form)
        page_group = PageGroup.objects.create(name=name(texts['appointment']), description=texts['appointment_about'])
        PageGroupPage.objects.create(page_group=page_group, page=page, order=1)

        now = timezone.now()
        event, group, phase, role = _create_study(user, name, texts, page_group, now)
        subjects = [_create_subject(user, number, now) for number in (1, 2)]
        for subject in subjects:
            EventSubjectAssignment.objects.create(event=event, subject=subject, group=group)

        done = Session.objects.create(subject=subjects[1], phase=phase, start_datetime=now - timedelta(hours=2))
        done.snapshot = build_session_snapshot(done)
        done.save(update_fields=['snapshot'])
        _answer_form(done, form, questionnaire, answers)

        state = dict(profile.tutorial or {})
        state['practice'] = {
            'event': event.id, 'group': group.id, 'phase': phase.id, 'page_group': page_group.id, 'page': page.id,
            'form': form.id, 'role': role.id, 'created_at': now.isoformat(),
            'subjects': [subject.id for subject in subjects],
            'definitions': [definition.id for definition in definitions],
            'components': [welcome.id, questionnaire.id],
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
        _delete(_named_for_practice(PageGroup.objects.filter(pk=state.get('page_group'))), kept)
        _delete(_named_for_practice(Page.objects.filter(pk=state.get('page'))), kept)
        _delete(_named_for_practice(Component.objects.filter(pk__in=state.get('components') or [])), kept)
        _delete(SubjectProfile.objects.filter(pk__in=state.get('subjects') or [], identifier__startswith='UEB-'), kept)
        form = _named_for_practice(MetaDataGroup.objects.filter(pk=state.get('form'))).first()
        if form is not None and not Component.objects.filter(parameter__metadata_group_id=form.id).exists():
            _delete([form], kept)
        _delete(_named_for_practice(MetaDataDefinition.objects.filter(pk__in=state.get('definitions') or []))
                .exclude(groups__isnull=False), kept)
        new_state = dict(profile.tutorial or {})
        new_state.pop('practice', None)
        profile.tutorial = new_state
        profile.save(update_fields=['tutorial'])
    return kept
