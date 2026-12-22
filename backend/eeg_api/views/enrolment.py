from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import Enrolment, Event, EventGroup, Registration, SubjectProfile
from eeg_api.permissions import can_in_scope, user_can, visible_subjects
from eeg_api.query_params import body_id, body_ids, body_text, id_param, parse_id
from eeg_api.services import enrolment, invitations
from eeg_api.services.audit_log import log_action
from eeg_api.views.event import practice_filter

MAX_AT_ONCE = 100


def _require(request, area, event, group):
    if not can_in_scope(request.user, area, 'edit', (event.pk, group.pk if group else None)):
        exc = PermissionDenied('Missing right for this study.')
        exc.error_code = 'PERMISSION_DENIED'
        raise exc


def _group(event, number):
    if number is None:
        return None
    group = EventGroup.objects.filter(pk=number, event=event).first()
    if group is None:
        raise ValidationError({'group': ['The group belongs to a different study.']})
    return group


def _link(row):
    return {
        'id': row.pk, 'group': row.group_id, 'group_name': row.group.name if row.group_id else '', 'fields': row.fields,
        'consent_text': row.consent_text, 'code': invitations.shown(row.code),
        'addresses': invitations.addresses(row.code),
        'created_at': row.created_at, 'valid_until': row.valid_until, 'ended': row.valid_until <= timezone.now()}


def overview(event, user):
    enrolment.forget_old()
    names = user_can(user, 'personal_data', 'view')
    links = list(Enrolment.objects.filter(event=event).select_related('group').order_by('-pk'))
    rows = Registration.objects.filter(enrolment__event=event)
    waiting = [{
        'id': row.pk, 'number': row.number, 'link': row.enrolment_id, 'consented_at': row.consented_at,
        'gender': row.gender, 'birthday': row.birthday if names else None,
        **{name: getattr(row, name) if names else '' for name in ('firstname', 'lastname')},
    } for row in rows.filter(state=Registration.State.WAITING).order_by('pk')]
    seen = visible_subjects(SubjectProfile.objects.all(), user).values('pk')
    done = rows.filter(state=Registration.State.ACCEPTED, subject__in=seen).select_related('subject')
    accepted = [{
        'id': row.pk, 'number': row.number, 'link': row.enrolment_id, 'consented_at': row.consented_at,
        'accepted_at': row.accepted_at, 'identifier': row.subject.identifier, 'session': row.session_id,
    } for row in done.order_by('-accepted_at')]
    return {'study': event.name, 'links': [_link(row) for row in links], 'waiting': waiting, 'accepted': accepted,
            'names_hidden': not names, 'next_identifier': enrolment.next_identifier(event),
            'reachable': bool(invitations.bases())}


class EnrolmentView(APIView):
    permission_area = 'studies.subjects'
    study_scope_per_row = True

    def _event(self, request, number):
        return get_object_or_404(practice_filter(Event.objects.all(), request.user), pk=number)

    def get(self, request):
        return Response(overview(self._event(request, id_param(request.query_params, 'event')), request.user))

    def post(self, request):
        event = self._event(request, body_id(request.data, 'event', required=True))
        group = _group(event, body_id(request.data, 'group'))
        _require(request, self.permission_area, event, group)
        days = parse_id(request.data.get('days', invitations.DEFAULT_DAYS))
        low, high = invitations.DAYS
        if days is None or not low <= days <= high:
            raise ValidationError({'days': [f'Allowed: {low}-{high}.']})
        text = body_text(request.data, 'consent_text').strip()
        if not text or len(text) > enrolment.MAX_TEXT:
            raise ValidationError({'consent_text': ['Please enter the text people agree to.']})
        fields = request.data.get('fields') or []
        if not isinstance(fields, list) or any(name not in enrolment.FIELDS for name in fields):
            raise ValidationError({'fields': [f"Allowed: {', '.join(enrolment.FIELDS)}."]})
        row = enrolment.create(event, group, days, fields, text)
        log_action(request, 'enrolment_created', target=event,
                   details={'days': days, 'fields': row.fields, **({'group': group.name} if group else {})})
        return Response(overview(event, request.user), status=status.HTTP_201_CREATED)


class EnrolmentEndView(APIView):
    permission_area = 'studies.subjects'
    study_scope_per_row = True

    def post(self, request, pk):
        row = get_object_or_404(Enrolment.objects.select_related('event', 'group'), pk=pk)
        _require(request, self.permission_area, row.event, row.group)
        if row.valid_until <= timezone.now():
            raise ValidationError({'detail': 'This link has already ended.'})
        row.valid_until = timezone.now()
        row.save(update_fields=['valid_until', 'changed_at'])
        log_action(request, 'enrolment_ended', target=row.event)
        return Response(overview(row.event, request.user))


class RegistrationView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True

    def post(self, request):
        action = body_text(request.data, 'action')
        if action not in ('accept', 'decline'):
            raise ValidationError({'action': ['Use accept or decline.']})
        numbers = body_ids(request.data, 'ids') or []
        rows = list(Registration.objects.filter(pk__in=numbers[:MAX_AT_ONCE])
                    .select_related('enrolment__event', 'enrolment__group').order_by('pk'))
        if not rows or len({row.enrolment.event_id for row in rows}) != 1:
            raise ValidationError({'detail': 'Someone from the team has already dealt with this registration.'})
        event = rows[0].enrolment.event
        chosen = 'group' in request.data
        group = _group(event, body_id(request.data, 'group')) if chosen else None
        targets = [(row, group if chosen else row.enrolment.group) for row in rows]
        for _row, target in targets:
            _require(request, self.permission_area, event, target)
        identifier = body_text(request.data, 'identifier').strip()[:100]
        try:
            names = enrolment.following(identifier, len(rows))
        except enrolment.EnrolmentError as exc:
            raise ValidationError({exc.field: [str(exc)]})
        for (row, target), name in zip(targets, names):
            self._apply(request, action, row, target, name, single=len(rows) == 1)
        return Response(overview(event, request.user))

    def _apply(self, request, action, row, group, identifier, single):
        event = row.enrolment.event
        if action == 'decline':
            if Registration.objects.filter(pk=row.pk, state=Registration.State.WAITING).delete()[0]:
                log_action(request, 'registration_declined', target=event, details={'number': row.number})
            return
        try:
            enrolment.accept(row, group, request.user, identifier)
        except enrolment.EnrolmentError as exc:
            if exc.field:
                raise ValidationError({exc.field: [str(exc)]})
            if single:
                raise ValidationError({'detail': str(exc), 'code': exc.code})
            return
        log_action(request, 'registration_accepted', target=row.subject,
                   details={'study': event.name, 'number': row.number, **({'group': group.name} if group else {})})
