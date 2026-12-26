from collections import Counter

from django.db.models import Count

from eeg_api.models import EventDeviceModel, EventGroupPageGroup, EventSubjectAssignment, Session
from eeg_api.services.sessions.session_progress import session_statuses

ORDER = ('design', 'subjects', 'sessions')


def roadmap(event):
    phases = list(EventGroupPageGroup.objects.filter(event_group__event=event)
                  .annotate(page_count=Count('page_group__pages'))
                  .values_list('id', 'event_group_id', 'page_count'))
    groups = event.groups.count()
    empty_groups = groups - len({group_id for _, group_id, _ in phases})
    phases_of_group = Counter(group_id for _, group_id, pages in phases if pages)
    usable = sum(phases_of_group.values())

    assigned = list(EventSubjectAssignment.objects.filter(event=event).values_list('subject_id', 'group_id'))
    subjects = {subject for subject, _ in assigned}
    ungrouped = subjects - {subject for subject, group in assigned if group}
    expected = sum(phases_of_group.get(group, 0) for _, group in assigned if group)

    sessions = list(Session.objects.filter(phase__event_group__event=event)
                    .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
    states = session_statuses(sessions)
    visits = {'complete': set(), 'started': set()}
    for session in sessions:
        visits.setdefault(states[session.id]['state'], set()).add((session.subject_id, session.phase_id))
    complete = visits['complete']
    started = visits['started'] - complete

    pool = EventDeviceModel.objects.filter(event=event).count()

    done = {
        'design': usable > 0,
        'subjects': bool(subjects),
        'sessions': expected > 0 and len(complete) >= expected,
    }
    unfinished = {'design': bool(empty_groups) or len(phases) > usable, 'subjects': bool(ungrouped)}
    following = next((key for key in ORDER if not done[key]), 'evaluate')

    def state(key):
        if key == following:
            return 'next'
        if key in done:
            return 'done' if done[key] and not unfinished.get(key) else 'open'
        if key == 'devices':
            return 'done' if pool else 'optional'
        return 'ready' if complete else 'open'

    return {
        'event': {'id': event.id, 'name': event.name, 'is_practice': event.is_practice},
        'next': following,
        'steps': [
            {'key': 'design', 'state': state('design'), 'groups': groups, 'phases': usable,
             'empty_phases': len(phases) - usable, 'empty_groups': empty_groups},
            {'key': 'subjects', 'state': state('subjects'), 'assigned': len(subjects), 'ungrouped': len(ungrouped)},
            {'key': 'devices', 'state': state('devices'), 'pool': pool},
            {'key': 'sessions', 'state': state('sessions'), 'expected': expected, 'complete': len(complete),
             'started': len(started)},
            {'key': 'evaluate', 'state': state('evaluate'), 'complete': len(complete)},
        ],
    }
