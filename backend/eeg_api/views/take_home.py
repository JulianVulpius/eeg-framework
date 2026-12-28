import io
import zipfile

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.file_names import name_download
from eeg_api.models import Event, Session
from eeg_api.parsers import BodyParser
from eeg_api.permissions import can_in_scope, practice_filter, require_own_row, visible_studies
from eeg_api.query_params import parse_id
from eeg_api.serializers.session import SessionLaunchSerializer
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.imports.answer_files import answer_sources, code_parts
from eeg_api.services.participants import invitations, mail_drafts, take_home
from eeg_api.services.participants.take_home_answers import read_answers
from eeg_api.services.sessions.snapshots import build_session_snapshot


def _problem(code, message, http=status.HTTP_400_BAD_REQUEST, **params):
    return Response({'error_code': 'TAKE_HOME', 'code': code, 'params': params, 'detail': message}, status=http)


class _Refused(Exception):

    def __init__(self, response):
        super().__init__()
        self.response = response


def _chosen(request):
    items = request.data.get('items') if isinstance(request.data, dict) else None
    if not isinstance(items, list) or not items:
        raise _Refused(_problem('nothing_chosen', 'Choose at least one subject.'))
    if len(items) > take_home.MAX_FILES:
        raise _Refused(_problem('too_many', f'At most {take_home.MAX_FILES} files at once.', max=take_home.MAX_FILES))
    launches, seen = [], set()
    for item in items:
        launch = SessionLaunchSerializer(data={'subject': (item or {}).get('subject'), 'phase': (item or {}).get('phase')}
                                         if isinstance(item, dict) else {})
        if not launch.is_valid():
            raise _Refused(_problem('item_invalid', 'A chosen subject does not fit the appointment (any more). '
                                    'Load the page again.'))
        subject, phase = launch.validated_data['subject'], launch.validated_data['phase']
        group = phase.event_group
        if not can_in_scope(request.user, 'sessions', 'edit', (group.event_id, group.pk)):
            raise _Refused(_problem('no_right', 'No right to create sessions in this study/group.',
                                    http=status.HTTP_403_FORBIDDEN))
        require_own_row(request.user, subject, 'view')
        if (subject.pk, phase.pk) not in seen:
            seen.add((subject.pk, phase.pk))
            launches.append((subject, phase))
    return launches


def _session_for(request, subject, phase):
    session, created = Session.objects.get_or_create(
        subject=subject, phase=phase, defaults={'start_datetime': timezone.now()})
    require_own_row(request.user, session, 'edit')
    if created:
        session.snapshot = build_session_snapshot(session)
        session.save(update_fields=['snapshot'])
    return session


def _pack(files, launches, mail=None):
    buffer, used = io.BytesIO(), set()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, text in files:
            stem, number = name[:-len('.html')], 2
            while name.lower() in used:
                name, number = f'{stem}_{number}.html', number + 1
            used.add(name.lower())
            archive.writestr(name, text)
            if mail:
                archive.writestr(mail_drafts.draft_name(name), mail_drafts.draft(*mail, name, text))
    orders = {phase.order for _subject, phase in launches}
    return (f"Frageboegen_Termin{orders.pop()}.zip" if len(orders) == 1 else 'Frageboegen.zip'), buffer.getvalue()


class TakeHomeOverviewView(APIView):
    permission_area = 'sessions'

    def get(self, request):
        event_id = parse_id(request.query_params.get('event'))
        studies = practice_filter(visible_studies(Event.objects.all(), request.user), request.user)
        event = studies.filter(pk=event_id).first() if event_id else None
        if event is None:
            return _problem('study_missing', 'Choose a study.')
        return Response(take_home.overview(event, request.user))


class TakeHomeFilesView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True
    parser_classes = [BodyParser]

    def post(self, request):
        try:
            launches = _chosen(request)
        except _Refused as exc:
            return exc.response
        mail = mail_drafts.mail_text(request.data['mail']) if request.data.get('mail') else None
        if mail and not all(mail):
            return _problem('mail_text_missing', 'The e-mail needs a subject and a text.')

        files, sessions = [], []
        try:
            with transaction.atomic():
                for subject, phase in launches:
                    session = _session_for(request, subject, phase)
                    files.append(take_home.build_file(session, request.user, request.data.get('reply_to'),
                                                      request.data.get('note')))
                    sessions.append(session.pk)
        except take_home.TakeHomeError as exc:
            return _problem(exc.code, str(exc), **exc.params)

        log_action(request, 'export', label=f'Take-home questionnaire ({len(files)})', target_type='TakeHome',
                   details={'sessions': sessions, 'files': len(files)})
        if len(files) == 1 and not mail:
            name, text = files[0]
            response = HttpResponse(text, content_type='text/html; charset=utf-8')
        else:
            name, content = _pack(files, launches, mail)
            response = HttpResponse(content, content_type='application/zip')
        name_download(response, name)
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class TakeHomeLinksView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True
    parser_classes = [BodyParser]

    def post(self, request):
        try:
            launches = _chosen(request)
        except _Refused as exc:
            return exc.response
        days = parse_id(request.data.get('days', invitations.DEFAULT_DAYS))
        low, high = invitations.DAYS
        if days is None or not low <= days <= high:
            return _problem('days_invalid', f'Allowed: {low}-{high}.', min=low, max=high)
        if not invitations.bases():
            return _problem('not_reachable', 'Phones cannot reach this computer.')

        rows, left_out = [], []
        for subject, phase in launches:
            try:
                with transaction.atomic():
                    session = _session_for(request, subject, phase)
                    if invitations.is_done(session):
                        left_out.append({'identifier': subject.identifier, 'reason': 'done'})
                        continue
                    invitation, kept = invitations.keep_or_issue(session, request.user, days)
            except invitations.InvitationError:
                left_out.append({'identifier': subject.identifier, 'reason': 'empty'})
                continue
            rows.append({'session': session.pk, 'identifier': subject.identifier, 'appointment': phase.order, 'kept': kept,
                         'code': invitations.shown(invitation.code), 'addresses': invitations.addresses(invitation.code),
                         'valid_until': invitation.valid_until})
        if rows:
            log_action(request, 'invitation_created', label=f'Links ({len(rows)})', target_type='TakeHome',
                       details={'entries': len(rows), 'days': days})
        return Response({'rows': rows, 'left_out': left_out, 'lab_network': invitations.only_in_lab_network()})


class TakeHomeAnswersView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploads = request.FILES.getlist('files')
        text = str(request.data.get('text') or '')
        if len(uploads) > take_home.MAX_FILES:
            return _problem('too_many', f'At most {take_home.MAX_FILES} files at once.', max=take_home.MAX_FILES)
        mode = 'overwrite' if str(request.data.get('mode') or '').strip().lower() == 'overwrite' else 'fill'
        dry_run = str(request.data.get('dry_run', '1')).strip().lower() not in ('0', 'false', 'no')

        try:
            sources = answer_sources(uploads)
        except take_home.TakeHomeError as exc:
            return _problem(exc.code, str(exc), **exc.params)
        if text.strip():
            sources += [(f'code {index}', part) for index, part in enumerate(code_parts(text) or [text], 1)]
        if not sources:
            return _problem('nothing_given', 'Choose an answer file or paste an answer code.')

        rows = read_answers(request, sources, mode=mode, dry_run=dry_run)
        good = [row for row in rows if row['status'] == 'ok']
        return Response({
            'dry_run': dry_run, 'mode': mode, 'rows': rows,
            'summary': {'files': len(rows), 'ok': len(good), 'error': sum(row['status'] == 'error' for row in rows),
                        'skipped': sum(row['status'] == 'skipped' for row in rows),
                        'save': sum(row['summary']['save'] for row in good),
                        'kept': sum(row['summary']['kept'] for row in good)},
        })
