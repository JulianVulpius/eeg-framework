from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS
from rest_framework.request import Request
from rest_framework.response import Response

from eeg_api.models import (
    DocumentConfirmation, Invitation, Location, MetaDataDefinition, MetaDataGroup, MetaDataGroupInstance, MetaDataValue,
    PresentationRun, Session, SubjectProfile,
)
from eeg_api.permissions import (
    check_written, forced_scope, invited_session, is_subject_only, kiosk_session_id, practice_filter, require_own_row,
    visible_sessions,
)
from eeg_api.query_params import body_id, filter_by_ids, id_param, parse_id
from eeg_api.serializers.presentation import TriggerEventSerializer
from eeg_api.serializers.session import SessionLaunchSerializer, SessionSerializer
from eeg_api.services.accounts.audit_log import log_action, log_changed_answers
from eeg_api.services.accounts.notifications import entry_summary, notify
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.services.forms.conditions import shown_questions
from eeg_api.services.forms.required_forms import required_form_status
from eeg_api.services.participants import invitations
from eeg_api.services.sessions.reassignment import describe_reassignment, reassign_session, require_shown_subject
from eeg_api.services.sessions.session_blueprint import generate_blueprint, session_presentation
from eeg_api.services.sessions.session_progress import BEFORE_RESET, counted_runs, session_status, session_statuses
from eeg_api.services.sessions.session_report import generate_report
from eeg_api.services.sessions.session_service import ensure_snapshot, form_instance
from eeg_api.services.sessions.snapshots import (
    build_session_snapshot, places_in, snapshot_component, snapshot_document_components, snapshot_form_components, still_asked,
)
from eeg_api.services.studies.deletion import is_untouched
from eeg_api.views.base import AtomicModelViewSet


def _is_blank(value):
    return value is None or value == [] or str(value).strip() == ''


def _place(data):
    try:
        return int(data.get('component_id')), max(0, int(data.get('repeat') or 0))
    except (TypeError, ValueError):
        raise ValidationError({"component_id": "Expected a component id."})


def _require_open_place(request, snapshot, place, message="This form is filled in by the study team."):
    scope = forced_scope(request)
    if scope and place not in places_in(snapshot, scope):
        raise ValidationError({"component_id": message})


def _questions_of_form(request, session, group_id, place):
    snapshot = ensure_snapshot(session)
    entry = snapshot_form_components(snapshot).get(place)
    if entry is None or entry['form'].get('group_id') != group_id:
        raise ValidationError({"component_id": "This form component is not part of the session."})
    _require_open_place(request, snapshot, place)
    return entry['form'].get('definitions', [])


def _without_deleted(questions, values):
    asked = {question['id'] for question in questions}
    existing = set(MetaDataDefinition.objects.filter(id__in=asked).values_list('id', flat=True))
    names = {str(question['id']): question['name'] for question in questions if question['id'] not in existing}
    if not names or not isinstance(values, list):
        return questions, values, {}
    given = {str(entry.get('definition_id')): entry.get('value') for entry in values if isinstance(entry, dict)}
    lost = {number: _lost_answer(name) for number, name in names.items() if not _is_blank(given.get(number))}
    kept = [entry for entry in values if not (isinstance(entry, dict) and str(entry.get('definition_id')) in names)]
    return still_asked(questions, existing), kept, lost


def _lost_answer(name):
    return (f"The question '{name}' no longer exists, its answer cannot be saved. "
            "All other answers are saved. Load the page again.")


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

    def get_object(self):
        session = super().get_object()
        if self.request.method not in SAFE_METHODS:
            require_shown_subject(self.request, session)
        return session

    def create(self, request: Request, *args, **kwargs) -> Response:
        launch = SessionLaunchSerializer(data=request.data)
        launch.is_valid(raise_exception=True)
        data = launch.validated_data
        require_own_row(request.user, data['subject'], 'view')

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
                require_own_row(request.user, session, 'view')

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

    @action(detail=True, methods=['delete'])
    def discard(self, request, pk=None):
        with transaction.atomic():
            session = Session.objects.select_for_update().get(pk=self.get_object().pk)
            if not is_untouched(session):
                raise ValidationError({'detail': 'Something is already stored for this session. It can only be deleted.'})
            self.perform_destroy(session)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get', 'post'])
    def reassign(self, request, pk=None):
        session, is_asking = self.get_object(), request.method == 'GET'
        chosen = body_id(request.query_params if is_asking else request.data, 'to', required=True)
        subject = get_object_or_404(SubjectProfile, pk=chosen)
        require_own_row(request.user, subject, 'view')
        if is_asking:
            return Response(describe_reassignment(request.user, session, subject))
        shown = body_id(request.data, 'from', required=True), body_id(request.data, 'swap')
        moved = reassign_session(request, session, subject, *shown)
        return Response(self.get_serializer(moved).data)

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
            days = invitations.checked_days(request.data)
            try:
                invitations.issue(session, request.user, days)
            except invitations.InvitationError as exc:
                raise ValidationError({'detail': str(exc), 'code': exc.code})
            log_action(request, 'invitation_created', target=session, details={'days': days})
        return Response(invitations.describe(session))

    @action(detail=True, methods=['get'])
    def blueprint(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        blueprint = generate_blueprint(session, forced_scope(request) or request.query_params.get('scope', 'ALL').upper())
        if is_subject_only(request.user):
            blueprint['event_group_name'] = None
            if invited_session(request.user):
                blueprint['subject_identifier'] = blueprint['subject_id'] = None
            blueprint['subject_mode'] = True
        return Response(blueprint)

    @action(detail=True, methods=['get'])
    def presentation(self, request: Request, pk: int | None = None) -> Response:
        return Response(session_presentation(self.get_object()))

    @action(detail=True, methods=['post', 'put'])
    def save_metadata(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        group = get_object_or_404(MetaDataGroup, id=body_id(request.data, 'group_id', required=True))
        values, place, frozen, lost = request.data.get('values', []), (None, 0), None, {}
        if request.data.get('component_id') not in (None, ''):
            place = _place(request.data)
            questions, values, lost = _without_deleted(_questions_of_form(request, session, group.id, place), values)
            frozen = {question['id']: question for question in questions}
            instance = form_instance(session, group, *place)
            stored = {str(entry.definition_id): entry.value for entry in instance.values.all()} if instance else {}
            values = _complete_answers(questions, values, stored)
        else:
            _require_open_place(request, ensure_snapshot(session), place)

        with transaction.atomic():
            get_object_or_404(Session.objects.select_for_update(), pk=session.pk)
            existed = form_instance(session, group, *place) is not None
            instance = form_instance(session, group, *place, create=True)
            changed = upsert_metadata_values(instance, values, definition_key='definition_id', frozen=frozen)
            if session.finished_at or instance.created_by_id != request.user.pk:
                log_changed_answers(request, instance, changed)
        if lost:
            raise ValidationError({"values": lost})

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
        _require_open_place(request, snapshot, place, "This document is confirmed by the study team.")
        own_account = session.subject.user_id is not None and session.subject.user_id == request.user.id
        by_subject = own_account or session.id in (kiosk_session_id(request), invited_session(request.user))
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
        _require_open_place(request, snapshot, (component_id, repeat))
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
            run.keep_events(serializer.validated_data)
            if finish:
                run.end(finish)
        return Response({'run_id': run.pk, 'saved': len(serializer.validated_data), 'status': run.status})

    @action(detail=True, methods=['get'])
    def saved_metadata(self, request: Request, pk: int | None = None) -> Response:
        session = self.get_object()
        session_ct = ContentType.objects.get_for_model(Session)
        group_id = id_param(request.query_params, 'group')
        component_id = id_param(request.query_params, 'component')
        repeat = parse_id(request.query_params.get('repeat')) or 0
        if forced_scope(request):
            _questions_of_form(request, session, group_id, (component_id, repeat))

        if group_id and component_id:
            group = get_object_or_404(MetaDataGroup, id=group_id)
            instance = form_instance(session, group, component_id, repeat)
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
            session = Session.objects.select_for_update().get(pk=session.pk)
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
