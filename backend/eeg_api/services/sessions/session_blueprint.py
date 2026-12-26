from collections import Counter
from typing import Any

from eeg_api.models import PresentationRun, Session
from eeg_api.services.sessions.session_progress import load_progress_data, page_progress, resume_page_index
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import place_name, places

RUNNER_KEYS = ("id", "name", "type", "parameters", "form", "media", "gallery", "addon_media", "presentation")


def generate_blueprint(session: Session, scope: str = 'ALL') -> dict[str, Any]:
    snapshot, event = ensure_snapshot(session), session.event
    progress = load_progress_data([session])[session.id]
    pages = _pages(session, snapshot, scope, progress)
    states = page_progress(session, pages, progress)
    logo = event.logo if event.logo_id else None
    poster = event.poster if event.poster_id and event.show_poster_in_runner else None
    return {
        "session_id": session.id,
        "turn": Session.objects.filter(phase=session.phase_id, pk__lte=session.pk).count(),
        "resume_page_index": resume_page_index(states),
        "event_id": session.event_id,
        "event_name": snapshot.get('event', {}).get('name') or event.name,
        "event_group_id": session.event_group_id,
        "event_group_name": snapshot.get('event_group', {}).get('name') or session.event_group.name,
        "subject_identifier": session.subject.identifier,
        "page_group_id": session.page_group_id,
        "page_group_name": snapshot.get('phase', {}).get('page_group_name') or session.page_group.name,
        "phase_id": session.phase_id,
        "phase_order": session.phase.order,
        "event_logo": logo.file.url if logo and logo.file else None,
        "event_poster": poster.file.url if poster and poster.file else None,
        "snapshot_captured_at": snapshot.get('captured_at'),
        "pages": [{**page, **state} for page, state in zip(pages, states)],
    }


def _pages(session, snapshot, scope, progress):
    confirmed_at = {(entry.component_id, entry.repeat): entry.confirmed_at.isoformat()
                    for entry in session.document_confirmations.all()}
    seen, pages = Counter(), []
    for page in snapshot.get('pages', []):
        components = []
        for component in page.get('components', []):
            repeat = seen[component.get('id')]
            seen[component.get('id')] += 1
            components.append(_runner_component(component, repeat, confirmed_at, progress))
        is_for_team = (page.get('scope') or 'ALL') == 'ADMIN'
        if scope == 'ADMIN' and not is_for_team or scope == 'SUBJECT' and is_for_team:
            continue
        pages.append({"id": page["id"], "name": page["name"], "components": components})
    return pages


def _runner_component(component, repeat, confirmed_at, progress):
    entry = {key: component[key] for key in RUNNER_KEYS if key in component}
    entry['repeat'] = repeat
    if component.get('type') == 'GALLERY':
        entry['type'] = 'MEDIA'
    elif component.get('type') == 'DOCUMENT':
        entry['confirmed_at'] = confirmed_at.get((component.get('id'), repeat))
    elif component.get('type') == 'PRESENTATION':
        entry['shown'] = progress.was_shown(component, repeat)
    return entry


def session_presentation(session) -> dict[str, Any]:
    snapshot = ensure_snapshot(session)
    progress = load_progress_data([session])[session.id]
    planned = []
    for _page, component, repeat in places(snapshot):
        if component.get('type') != 'PRESENTATION':
            continue
        settings = component.get('parameters') or {}
        planned.append({'component_id': component.get('id'), 'repeat': repeat,
                        'name': place_name(snapshot, component.get('id'), repeat),
                        'playlist': settings.get('playlist'), 'trigger_group': settings.get('trigger_group'),
                        'flow': settings.get('flow'), 'shown': progress.was_shown(component, repeat)})
    last = None if planned else (
        PresentationRun.objects.filter(session__phase__page_group_id=session.page_group_id, playlist__isnull=False)
        .order_by('-started_at').values('playlist', 'trigger_group').first())
    return {'planned': planned, 'last': last}
