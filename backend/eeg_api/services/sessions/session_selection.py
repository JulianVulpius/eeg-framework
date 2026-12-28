from datetime import date

from django.db.models import prefetch_related_objects
from django.utils import timezone

from eeg_api.audit import get_current_user
from eeg_api.models import Session
from eeg_api.permissions import practice_filter, visible_sessions, visible_studies, visible_subjects
from eeg_api.query_params import parse_id
from eeg_api.services.dates import age_on
from eeg_api.services.sessions.session_progress import session_statuses

ID_FILTERS = {
    'sessions': 'pk__in', 'event': 'phase__event_group__event_id__in', 'group': 'phase__event_group_id__in',
    'page_group': 'phase__page_group_id__in', 'subject': 'subject_id__in',
}


def filter_sessions(params):
    sessions = visible_rows(
        Session.objects.select_related('subject').prefetch_related('location', 'phase__event_group__event', 'phase__page_group')
    )
    chosen = {lookup: ids_of(params[name]) for name, lookup in ID_FILTERS.items() if params.get(name)}
    if not chosen:
        sessions = sessions.filter(phase__event_group__event__is_practice=False)
    for lookup, ids in chosen.items():
        sessions = sessions.filter(**{lookup: ids})
    date_from, date_to = _date(params.get('date_from')), _date(params.get('date_to'))
    if date_from:
        sessions = sessions.filter(start_datetime__date__gte=date_from)
    if date_to:
        sessions = sessions.filter(start_datetime__date__lte=date_to)
    found = _of_age(sessions.order_by('start_datetime', 'id'), parse_id(params.get('age_min')), parse_id(params.get('age_max')))
    return _complete(found) if str(params.get('complete') or '') == '1' else found


def _of_age(sessions, youngest, oldest):
    if youngest is None and oldest is None:
        return list(sessions)
    found = []
    for session in sessions:
        age = age_on(session.subject.birthday, timezone.localtime(session.start_datetime).date())
        if age is not None and (youngest is None or age >= youngest) and (oldest is None or age <= oldest):
            found.append(session)
    return found


def _complete(sessions):
    prefetch_related_objects(sessions, 'recordings', 'device_instances', 'document_confirmations')
    states = session_statuses(sessions)
    return [session for session in sessions if states[session.pk]['state'] == 'complete']


def ids_of(value):
    numbers = [parse_id(part) for part in str(value or '').split(',')]
    return [number for number in numbers if number is not None]


def _date(value):
    try:
        return date.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def _reader():
    user = get_current_user()
    return user if user is not None and user.is_authenticated else None


def visible_rows(sessions):
    user = _reader()
    if user is None:
        return sessions
    return practice_filter(visible_sessions(sessions, user), user, field='phase__event_group__event__is_practice',
                           owner='phase__event_group__event__created_by')


def visible_people(subjects):
    user = _reader()
    return subjects if user is None else visible_subjects(subjects, user)


def visible_events(studies):
    user = _reader()
    return studies if user is None else visible_studies(studies, user)
