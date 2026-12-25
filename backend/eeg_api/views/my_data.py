from django.contrib.contenttypes.models import ContentType
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import MetaDataGroupInstance, Session
from eeg_api.permissions import subject_profile_of
from eeg_api.services.sessions.session_blueprint import generate_blueprint
from eeg_api.services.sessions.session_progress import entry_done
from eeg_api.services.sessions.session_report import ordered_answers
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import places, snapshot_form_components


class SubjectView(APIView):
    subject_endpoint = True

    def subject(self, request):
        return subject_profile_of(request.user)


def _session_row(session):
    blueprint = generate_blueprint(session, 'SUBJECT') if session.subject_entry else None
    pages = blueprint['pages'] if blueprint else []
    if not session.subject_entry:
        status = 'team'
    elif not pages:
        status = 'nothing'
    elif entry_done(session, pages):
        status = 'done'
    else:
        status = 'open'
    return {
        'id': session.id,
        'event_name': session.event.name,
        'phase_order': session.phase.order,
        'start_datetime': session.start_datetime,
        'subject_entry': session.subject_entry,
        'status': status,
        'pages_total': len(pages),
        'pages_done': sum(1 for page in pages if page.get('complete')),
    }


class MyDataView(SubjectView):
    def get(self, request):
        subject = self.subject(request)
        sessions = (Session.objects.filter(subject=subject)
                    .select_related('phase__event_group__event').order_by('-start_datetime'))
        events = {}
        for assignment in subject.event_assignments.select_related('event'):
            events[assignment.event_id] = assignment.event.name
        return Response({
            'profile': {
                'identifier': subject.identifier,
                'firstname': subject.firstname,
                'lastname': subject.lastname,
                'birthday': subject.birthday,
                'gender': subject.gender,
            },
            'studies': [{'id': pk, 'name': name} for pk, name in sorted(events.items(), key=lambda event: event[1])],
            'sessions': [_session_row(session) for session in sessions],
            'forms': _subject_forms(subject),
        })


def _subject_forms(subject):
    instances = (MetaDataGroupInstance.objects
                 .filter(content_type=ContentType.objects.get_for_model(subject), object_id=subject.pk)
                 .select_related('group').prefetch_related('values__definition').order_by('created_at', 'id'))
    forms = []
    for instance in instances:
        order = {link.definition_id: link.order for link in instance.group.metadatagroupdefinition_set.all()}
        values = sorted(instance.values.all(), key=lambda v: (order.get(v.definition_id, 10_000), v.definition.name))
        forms.append({'form': instance.group.name, 'created_at': instance.created_at,
                      'answers': [{'question': v.definition.name, 'data_type': v.definition.expected_data_type,
                                   'value': v.value} for v in values]})
    return forms


class MyAnswersView(SubjectView):
    def get(self, request, pk):
        subject = self.subject(request)
        session = get_object_or_404(Session, pk=pk, subject=subject)
        snapshot = ensure_snapshot(session)
        session_ct = ContentType.objects.get_for_model(Session)
        instances = {
            (inst.component_id, inst.repeat): inst for inst in MetaDataGroupInstance.objects.filter(
                content_type=session_ct, object_id=session.id, component__isnull=False)
        }
        forms = []
        entries = snapshot_form_components(snapshot)
        for page, comp, repeat in places(snapshot):
            entry, inst = entries.get((comp.get('id'), repeat)), instances.get((comp.get('id'), repeat))
            if (page.get('scope') or 'ALL') == 'ADMIN' or entry is None or inst is None:
                continue
            forms.append({'name': entry['label'] or comp.get('name') or '', 'answers': ordered_answers(inst, entry['form'])})
        return Response({'session': _session_row(session), 'forms': forms})
