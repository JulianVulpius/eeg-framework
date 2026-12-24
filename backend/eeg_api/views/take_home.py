import io
import zipfile

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.parsers import BodyParser
from eeg_api.models import Event, Session
from eeg_api.permissions import can_in_scope, require_visible_session
from eeg_api.query_params import parse_id
from eeg_api.serializers.session import SessionLaunchSerializer
from eeg_api.services import take_home
from eeg_api.services.audit_log import log_action
from eeg_api.services.snapshots import build_session_snapshot
from eeg_api.views.event import practice_filter


def _problem(code, message, http=status.HTTP_400_BAD_REQUEST, **params):
    return Response({'error_code': 'TAKE_HOME', 'code': code, 'params': params, 'detail': message}, status=http)


class TakeHomeOverviewView(APIView):
    permission_area = 'sessions'

    def get(self, request):
        event_id = parse_id(request.query_params.get('event'))
        event = practice_filter(Event.objects.all(), request.user).filter(pk=event_id).first() if event_id else None
        if event is None:
            return _problem('study_missing', 'Choose a study.')
        return Response(take_home.overview(event, request.user))


class TakeHomeFilesView(APIView):
    permission_area = 'sessions'
    study_scope_per_row = True
    parser_classes = [BodyParser]

    def post(self, request):
        items = request.data.get('items') if isinstance(request.data, dict) else None
        if not isinstance(items, list) or not items:
            return _problem('nothing_chosen', 'Choose at least one subject.')
        if len(items) > take_home.MAX_FILES:
            return _problem('too_many', f'At most {take_home.MAX_FILES} files at once.', max=take_home.MAX_FILES)
        launches, seen = [], set()
        for item in items:
            launch = SessionLaunchSerializer(data={'subject': (item or {}).get('subject'),
                                                   'phase': (item or {}).get('phase')}
                                             if isinstance(item, dict) else {})
            if not launch.is_valid():
                return _problem('item_invalid', 'A chosen subject does not fit the appointment (any more). '
                                'Load the page again.')
            subject, phase = launch.validated_data['subject'], launch.validated_data['phase']
            group = phase.event_group
            if not can_in_scope(request.user, 'sessions', 'edit', (group.event_id, group.pk)):
                return _problem('no_right', 'No right to create sessions in this study/group.',
                                http=status.HTTP_403_FORBIDDEN)
            require_visible_session(request.user, subject, 'view')
            if (subject.pk, phase.pk) not in seen:
                seen.add((subject.pk, phase.pk))
                launches.append((subject, phase))

        files, sessions = [], []
        try:
            with transaction.atomic():
                for subject, phase in launches:
                    session, created = Session.objects.get_or_create(
                        subject=subject, phase=phase, defaults={'start_datetime': timezone.now()})
                    require_visible_session(request.user, session, 'edit')
                    if created:
                        session.snapshot = build_session_snapshot(session)
                        session.save(update_fields=['snapshot'])
                    files.append(take_home.build_file(session, request.user, request.data.get('reply_to'),
                                                      request.data.get('note')))
                    sessions.append(session.pk)
        except take_home.TakeHomeError as exc:
            return _problem(exc.code, str(exc), **exc.params)

        log_action(request, 'export', label=f'Take-home questionnaire ({len(files)})', target_type='TakeHome',
                   details={'sessions': sessions, 'files': len(files)})
        if len(files) == 1:
            name, text = files[0]
            response = HttpResponse(text, content_type='text/html; charset=utf-8')
        else:
            buffer, used = io.BytesIO(), set()
            with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
                for name, text in files:
                    stem, number = name[:-len('.html')], 2
                    while name.lower() in used:
                        name, number = f'{stem}_{number}.html', number + 1
                    used.add(name.lower())
                    archive.writestr(name, text)
            orders = {phase.order for _subject, phase in launches}
            name = f"Frageboegen_Termin{orders.pop()}.zip" if len(orders) == 1 else 'Frageboegen.zip'
            response = HttpResponse(buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{name}"'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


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

        sources = [(upload.name, upload.read(take_home.MAX_ANSWER_BYTES + 1)) for upload in uploads]
        if text.strip():
            parts = [part for part in text.split(take_home.CODE_START)[1:]] if take_home.CODE_START in text else []
            if parts:
                sources += [(f'code {index}', take_home.CODE_START + part) for index, part in enumerate(parts, 1)]
            else:
                sources.append(('code 1', text))
        if not sources:
            return _problem('nothing_given', 'Choose an answer file or paste an answer code.')

        rows = [take_home.read_answer(request, raw, name, mode=mode, dry_run=dry_run) for name, raw in sources]
        good = [row for row in rows if row['status'] == 'ok']
        return Response({
            'dry_run': dry_run, 'mode': mode, 'rows': rows,
            'summary': {'files': len(rows), 'ok': len(good), 'error': len(rows) - len(good),
                        'save': sum(row['summary']['save'] for row in good),
                        'kept': sum(row['summary']['kept'] for row in good)},
        })
