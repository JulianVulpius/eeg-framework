from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response

from eeg_api.models import (
    DocumentConfirmation, Invitation, Location, MetaDataDefinition, MetaDataGroup, MetaDataGroupInstance, MetaDataValue,
    PresentationRun, Session, TriggerEvent,
)
from eeg_api.permissions import (
    check_written, invited_session, is_subject_only, practice_filter, require_visible_session, visible_sessions,
)
from eeg_api.query_params import body_id, filter_by_ids, id_param, parse_id
from eeg_api.serializers.presentation import TriggerEventSerializer
from eeg_api.serializers.session import SessionLaunchSerializer, SessionSerializer
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.accounts.notifications import entry_summary, notify
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.forms.conditions import shown_questions
from eeg_api.services.forms.required_forms import required_form_status
from eeg_api.services.participants import invitations
from eeg_api.services.sessions.session_blueprint import generate_blueprint, session_presentation
from eeg_api.services.sessions.session_progress import BEFORE_RESET, counted_runs, session_status, session_statuses
from eeg_api.services.sessions.session_report import generate_report
from eeg_api.services.sessions.session_service import ensure_snapshot, form_instance
from eeg_api.services.sessions.snapshots import (
    build_session_snapshot, places, snapshot_component, snapshot_document_components, snapshot_form_components,
)
from eeg_api.views.base import AtomicModelViewSet


def _is_blank(value):
    return value is None or value == [] or str(value).strip() == ''


def _subject_places(snapshot):
    return {(comp.get('id'), repeat) for page, comp, repeat in places(snapshot) if (page.get('scope') or 'ALL') != 'ADMIN'}


def _place(data):
    try:
        return int(data.get('component_id')), max(0, int(data.get('repeat') or 0))
    except (TypeError, ValueError):
        raise ValidationError({"component_id": "Expected a component id."})


def _questions_of_form(session, group, place, user):
    snapshot = ensure_snapshot(session)
    entry = snapshot_form_components(snapshot).get(place)
    if entry is None or entry['form'].get('group_id') != group.id:
        raise ValidationError({"component_id": "This form component is not part of the session."})
    if is_subject_only(user) and place not in _subject_places(snapshot):
        raise ValidationError({"component_id": "This form is filled in by the study team."})
    return entry['form'].get('definitions', [])


def _without_deleted(questions, values):
    asked = {question['id'] for question in questions}
    gone = {str(question_id) for question_id in asked.difference(
        MetaDataDefinition.objects.filter(id__in=asked).values_list('id', flat=True))}
    if gone and isinstance(values, list):
        values = [entry for entry in values if not (isinstance(entry, dict) and str(entry.get('definition_id')) in gone)]
    left = [{**question, 'is_required': question.get('is_required', True) and not _depends_on(question, gone)}
            for question in questions if str(question['id']) not in gone]
    return left, values


def _depends_on(question, others):
    return str((question.get('condition') or {}).get('question')) in others


def _complete_answers(questions, values, stored):
    entries = [entry for entry in values if isinstance(entry, dict)] if isinstance(values, list) else []
    given = {**stored, **{str(entry.get('definition_id')): entry.get('value') for entry in entries}}
    asked = shown_questions(questions, given)
    missing = {str(question['id']): f"'{question['name']}' is required." for question in questions
               if question['id'] in asked and question.get('is_required', True) and _is_blank(given.get(str(question['id'])))}
    if missing:
        raise ValidationError({"values": missing})
    not_asked = {str(question['id']) for question in questions if question['id'] not in asked}
    if not not_asked or not isinstance(values, list):
        return values
    kept = [entry for entry in values if not (isinstance(entry, dict) and str(entry.get('definition_id')) in not_asked)]
    return kept + [{'definition_id': int(question_id), 'value': ''} for question_id in sorted(not_asked)]


class SessionViewSet(AtomicModelViewSet):
    serializer_class = SessionSerializer

    def get_queryset(self):
        queryset = visible_sessions(Session.objects.select_related(
            'subject', 'location', 'phase__event_group__event', 'phase__page_group', 'created_by'
        ).order_by('-start_datetime'), self.request.user)

        queryset = filter_by_ids(queryset, self.request.query_params, {
            'event': 'phase__event_group__event_id',
            'subject': 'subject_id',
            'page_group': 'phase__page_group_id',
            'event_group': 'phase__event_group_id',
            'phase': 'phase_id',
        })

        return practice_filter(queryset, self.request.user, field='phase__event_group__event__is_practice',
                               owner='phase__event_group__event__created_by')

    def create(self, request: Request, *args, **kwargs) -> Response:
        launch = SessionLaunchSerializer(data=request.data)
        launch.is_valid(raise_exception=True)
        data = launch.validated_data
        require_visible_session(request.user, data['subject'], 'view')

        with transaction.atomic():
            session, created = Session.objects.get_or_create(
                subject=data['subject'],
                phase=data['phase'],
                defaults={
                    'start_datetime': data.get('start_datetime') or timezone.now(),
                    'location': data.get('location'),
                    'subject_entry': data.get('subject_entry', False),
                }
            )
            if created:
                session.snapshot = build_session_snapshot(session)
                session.save(update_fields=['snapshot'])
                check_written(request, session)
            else:
                require_visible_session(request.user, session, 'view')

        serializer = self.get_serializer(session)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    def destroy(self, request: Request, *args, **kwargs) -> Response:
        session = self.get_object()
        if request.query_params.get('confirm', '').strip() != session.subject.identifier:
            raise ValidationError({"confirm": "Type the subject identifier to confirm deleting this session."})
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['get'], url_path='status')
    def states(self, request: Request) -> Response:
        sessions = list(self.get_queryset().select_related(None).prefetch_related(
            'recordings', 'device_instances', 'document_confirmations'))
        states = {str(session_id): state for session_id, state in session_statuses(sessions).items()}
        missing = required_form_status(ContentType.objects.get_for_model(Session).id,
                                       [session.id for session in sessions])['missing']
        for key, state in states.items():
            state['forms_missing'] = missing.get(key, [])
        return Response(states)

    @action(detail=True, methods=['post'], url_path='notify-subject')
    def notify_subject(self, request, pk=None):
        session = self.get_object()
        user = session.subject.user
        if user is None:
            raise ValidationError({'detail': 'The subject has no account.'})
        if not session.subject_entry:
            raise ValidationError({'detail': 'This session is not released for self entry.'})
        entry = notify(user, 'questionnaire_released', {
            'study': session.event.name, 'appointment': session.phase.order}, request=request)
        return Response({'mail': entry_summary(entry)})

    @action(detail=True, methods=['get', 'post'])
    def invitation(self, request, pk=None):
        session = self.get_object()
        if request.method == 'POST' and request.data.get('withdraw'):
            deleted, _rows = Invitation.objects.filter(session=session).delete()
            if deleted:
                log_action(request, 'invitation_deleted', target=session)
        elif request.method == 'POST':
            days = parse_id(request.data.get('days', invitations.DEFAULT_DAYS))
            low, high = invitations.DAYS
            if days is None or not low <= days <= high:
                raise ValidationError({'days': [f'Allowed: {low}-{high}.']})
            try:
                invitations.issue(session, request.user, days)
            except invitations.InvitationError as exc:
                raise ValidationError({'detail': str(exc), 'code': exc.code})
            log_action(request, 'invitation_created', target=session, details={'days': days})
        return Response(invitations.describe(session))

    @action(detail=True, methods=['get'])
    def blueprint(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        scope = request.query_params.get('scope', 'ALL').upper()
        if is_subject_only(request.user):
            blueprint = generate_blueprint(session, 'SUBJECT')
            blueprint['event_group_name'] = None
            blueprint['subject_mode'] = True
            return Response(blueprint)
        return Response(generate_blueprint(session, scope))

    @action(detail=True, methods=['get'])
    def presentation(self, request: Request, pk: int | None = None) -> Response:
        return Response(session_presentation(self.get_object()))

    @staticmethod
    def _form_instance(session, group, component_id, repeat=0, create=False):
        return form_instance(session, group, component_id, repeat, create=create)

    @action(detail=True, methods=['post', 'put'])
    def save_metadata(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        group = get_object_or_404(MetaDataGroup, id=body_id(request.data, 'group_id', required=True))
        values, place, frozen = request.data.get('values', []), (None, 0), None
        if request.data.get('component_id') not in (None, ''):
            place = _place(request.data)
            questions, values = _without_deleted(_questions_of_form(session, group, place, request.user), values)
            frozen = {question['id']: question for question in questions}
            instance = self._form_instance(session, group, *place)
            stored = {str(entry.definition_id): entry.value for entry in instance.values.all()} if instance else {}
            values = _complete_answers(questions, values, stored)
        elif is_subject_only(request.user):
            raise ValidationError({"component_id": "This form is filled in by the study team."})

        with transaction.atomic():
            Session.objects.select_for_update().filter(pk=session.pk).first()
            existed = self._form_instance(session, group, *place) is not None
            instance = self._form_instance(session, group, *place, create=True)
            upsert_metadata_values(instance, values, definition_key='definition_id', frozen=frozen)

        return Response({"status": "success", "updated": existed})

    @action(detail=True, methods=['post'])
    def finish(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        if session.finished_at is None:
            session.finished_at = timezone.now()
            session.save(update_fields=['finished_at', 'changed_at'])
        return Response({'finished_at': session.finished_at, 'state': session_status(session)['state']})

    @action(detail=True, methods=['post'], url_path='confirm-document')
    def confirm_document(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        place = _place(request.data)
        snapshot = ensure_snapshot(session)
        entry = snapshot_document_components(snapshot).get(place)
        if entry is None:
            raise ValidationError({"component_id": "This document is not part of the session."})
        if is_subject_only(request.user) and place not in _subject_places(snapshot):
            raise ValidationError({"component_id": "This document is confirmed by the study team."})
        kiosk = request.session.get('kiosk_session') if hasattr(request, 'session') else None
        by_subject = bool(session.subject.user_id and session.subject.user_id == request.user.id) \
            or (kiosk is not None and str(kiosk) == str(session.id)) or invited_session(request.user) == session.id
        confirmation, created = DocumentConfirmation.objects.get_or_create(
            session=session, component_id=place[0], repeat=place[1],
            defaults={
                'component_name': entry['name'][:150],
                'document_name': str((entry['media'] or {}).get('name') or '')[:255],
                'confirmed_by': request.user,
                'by_subject': by_subject,
            })
        return Response({"component_id": place[0], "repeat": place[1], "confirmed_at": confirmation.confirmed_at,
                         "by_subject": confirmation.by_subject, "created": created},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='addon-events')
    def addon_events(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        component_id, repeat = _place(request.data)
        snapshot = ensure_snapshot(session)
        component = snapshot_component(snapshot, component_id, repeat)
        if component is None or component.get('type') != 'ADDON':
            raise ValidationError({"component_id": "This add-on is not part of the session."})
        events = request.data.get('events') or []
        serializer = TriggerEventSerializer(data=events if isinstance(events, list) else [], many=True)
        serializer.is_valid(raise_exception=True)
        finish = request.data.get('finish')
        if finish not in (None, '', PresentationRun.Status.COMPLETED, PresentationRun.Status.STOPPED):
            raise ValidationError({"finish": "Use 'COMPLETED' or 'STOPPED'."})

        with transaction.atomic():
            run_id = body_id(request.data, 'run_id')
            if run_id is not None:
                run = get_object_or_404(PresentationRun, pk=run_id, session=session)
            else:
                params = component.get('parameters') or {}
                run = PresentationRun.objects.create(
                    session=session, playlist_name=f"Add-on: {component.get('name') or ''}"[:150],
                    component_id=component_id, repeat=repeat,
                    settings={'addon': {'component_id': component_id, 'name': component.get('name') or '',
                                        'checksum': params.get('checksum') or ''}},
                    started_at=timezone.now(), status=PresentationRun.Status.RUNNING)
            for data in serializer.validated_data:
                sequence = data.pop('sequence')
                TriggerEvent.objects.update_or_create(run=run, sequence=sequence, defaults=data)
            if finish and run.status == PresentationRun.Status.RUNNING:
                run.status = finish
                run.ended_at = timezone.now()
                run.save(update_fields=['status', 'ended_at', 'changed_at'])
        return Response({'run_id': run.pk, 'saved': len(serializer.validated_data), 'status': run.status})

    @action(detail=True, methods=['get'])
    def saved_metadata(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        session_ct = ContentType.objects.get_for_model(Session)
        group_id = id_param(request.query_params, 'group')
        component_id = id_param(request.query_params, 'component')
        repeat = parse_id(request.query_params.get('repeat')) or 0
        own_places = _subject_places(ensure_snapshot(session)) if is_subject_only(request.user) else None
        if own_places is not None and (component_id, repeat) not in own_places:
            raise ValidationError({"component_id": "This form is filled in by the study team."})

        if group_id and component_id:
            group = get_object_or_404(MetaDataGroup, id=group_id)
            instance = self._form_instance(session, group, component_id, repeat)
            instances = [instance] if instance else []
        else:
            instances = MetaDataGroupInstance.objects.filter(content_type=session_ct, object_id=session.id)
            if group_id:
                instances = instances.filter(group_id=group_id)
            instances = instances.prefetch_related('values')

        saved_data = {
            val.definition_id: val.value
            for inst in instances
            for val in inst.values.all()
        }
        return Response(saved_data)

    @action(detail=True, methods=['post'])
    def reset(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        session_ct = ContentType.objects.get_for_model(Session)

        location = session.location
        if 'location' in request.data:
            location_id = body_id(request.data, 'location')
            location = get_object_or_404(Location, id=location_id) if location_id else None

        with transaction.atomic():
            forms = MetaDataGroupInstance.objects.filter(
                content_type=session_ct,
                object_id=session.id,
                creation_source=MetaDataGroupInstance.CreationSource.COMPONENT,
            )
            log_action(request, 'deleted', target=session, details={
                'reset': True, 'forms': forms.count(), 'answers': MetaDataValue.objects.filter(instance__in=forms).count()})
            forms.delete()
            for run in counted_runs(session=session):
                run.settings = {**(run.settings or {}), BEFORE_RESET: timezone.now().isoformat()}
                run.save(update_fields=['settings'])

            session.start_datetime = timezone.now()
            session.location = location
            session.snapshot = build_session_snapshot(session)
            session.take_home = {}
            session.finished_at = None
            session.save()

        return Response({"status": "session_reset"})

    @action(detail=True, methods=['get'])
    def report(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        return Response(generate_report(session))
