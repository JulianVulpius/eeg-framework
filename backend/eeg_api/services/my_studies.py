from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Max, Q
from django.utils import timezone

from eeg_api.models import (
    EventStaffAssignment,
    MetaDataGroupInstance,
    PresentationRun,
    Recording,
    Registration,
    Session,
)

EVENT_OF_SESSION = 'phase__event_group__event_id'


def own_studies(queryset, user):
    today = timezone.localdate()
    staff = EventStaffAssignment.objects.filter(user=user).filter(
        Q(valid_until__isnull=True) | Q(valid_until__gte=today)).values('role__event_id')
    return queryset.filter(Q(created_by=user) | Q(pk__in=staff))


def last_activity(events):
    latest = {event.pk: max(event.created_at, event.changed_at) for event in events}

    def note(rows):
        for event_id, moment in rows:
            if moment is not None and event_id in latest and moment > latest[event_id]:
                latest[event_id] = moment

    ids = list(latest)
    sessions = Session.objects.filter(**{f'{EVENT_OF_SESSION}__in': ids})
    note(sessions.values_list(EVENT_OF_SESSION).annotate(Max('changed_at')))
    for model in (Recording, PresentationRun):
        path = f'session__{EVENT_OF_SESSION}'
        note(model.objects.filter(**{f'{path}__in': ids}).values_list(path).annotate(Max('changed_at')))
    event_of = dict(sessions.values_list('pk', EVENT_OF_SESSION))
    answers = (MetaDataGroupInstance.objects.filter(content_type=ContentType.objects.get_for_model(Session))
               .values_list('object_id').annotate(Max('changed_at')))
    note((event_of.get(session_id), moment) for session_id, moment in answers)
    return latest


def overview(queryset, user):
    own = list(own_studies(queryset, user))
    events = own or list(queryset)
    latest = last_activity(events)
    events.sort(key=lambda event: (event.is_practice, -latest[event.pk].timestamp()))
    waiting = dict(Registration.objects.filter(state=Registration.State.WAITING, enrolment__event__in=events)
                   .values_list('enrolment__event_id').annotate(Count('pk')))
    return {'own': bool(own), 'studies': [{
        'id': event.pk, 'name': event.name, 'is_practice': event.is_practice, 'last_activity': latest[event.pk],
        'waiting': waiting.get(event.pk, 0)} for event in events]}
