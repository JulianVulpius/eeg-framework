import json
import re

from django.db.models import TextField
from django.db.models.functions import Cast

from eeg_api.models import Component, Session
from eeg_api.services.batches import batches
from eeg_api.services.sessions.session_progress import is_complete, load_progress_data
from eeg_api.services.sessions.snapshots import needed_templates

MOMENT = re.compile(r'"captured_at": "[^"]*"')


def open_sessions_needing(template):
    showing = _sessions_showing((type(template), template.pk))
    if not isinstance(template, Component):
        showing = [session for session in showing if session.finished_at is None]
    progress = load_progress_data(showing)
    waiting = [session.id for session in showing if not is_complete(session, progress[session.id])]
    sessions = Session.objects.defer('snapshot').select_related('subject', 'phase__event_group__event', 'phase__page_group')
    found = [session for ids in batches(waiting) for session in sessions.filter(pk__in=ids)]
    return sorted(found, key=lambda session: session.start_datetime, reverse=True)


def _sessions_showing(template):
    showing, snapshot_of = [], {}
    for session in Session.objects.defer('snapshot').annotate(kept=Cast('snapshot', TextField())).iterator():
        text = MOMENT.sub('"captured_at": ""', session.kept, count=1)
        if text not in snapshot_of:
            snapshot = json.loads(text)
            snapshot_of[text] = snapshot if template in needed_templates(snapshot) else None
        if snapshot_of[text]:
            session.snapshot = snapshot_of[text]
            showing.append(session)
    return showing
