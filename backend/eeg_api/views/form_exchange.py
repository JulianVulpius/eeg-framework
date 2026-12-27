import json
import re

from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.file_names import name_download
from eeg_api.models import MetaDataGroup
from eeg_api.query_params import is_yes
from eeg_api.serializers.form_file import FormFileError, export_form, read_file
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.forms.form_exchange import import_form, plan

MAX_BYTES = 2 * 1024 * 1024


def file_name(name):
    safe = re.sub(r'[^\w\- ]+', '', name, flags=re.UNICODE).strip().replace(' ', '_')[:80] or 'formular'
    return f'{safe}.eeg-form.json'


class FormExportView(APIView):
    permission_area = 'metadata'

    def get(self, request, pk):
        group = MetaDataGroup.objects.filter(pk=pk).first()
        if group is None:
            return Response({'detail': 'Form not found.'}, status=status.HTTP_404_NOT_FOUND)
        body = json.dumps(export_form(group), ensure_ascii=False, indent=2)
        response = HttpResponse(body, content_type='application/json; charset=utf-8')
        return name_download(response, file_name(group.name))


class FormImportView(APIView):
    permission_area = 'metadata'

    def post(self, request):
        data = request.data if hasattr(request.data, 'get') else {}
        content = data.get('content')
        if isinstance(content, str):
            if len(content.encode('utf-8')) > MAX_BYTES:
                return Response({'code': 'too_big', 'detail': 'A form file has at most 2 MB.'},
                                status=status.HTTP_400_BAD_REQUEST)
            try:
                content = json.loads(content)
            except (ValueError, RecursionError):
                return Response({'code': 'not_a_form', 'detail': 'This is not a form file of the EEG Framework.'},
                                status=status.HTTP_400_BAD_REQUEST)
        try:
            spec = read_file(content)
        except FormFileError as exc:
            return Response({'code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if is_yes(data.get('dry_run')):
            return Response({'dry_run': True, **plan(spec)})
        group, steps = import_form(spec, get_profile(request.user).language)
        reused = sum(1 for question in steps['questions'] if question['action'] == 'reuse')
        log_action(request, 'create', label=f'Form from file: {group.name}', target_type='MetaDataGroup',
                   target_id=group.id, details={'questions': len(steps['questions']), 'reused': reused})
        return Response({'dry_run': False, 'id': group.id, **steps}, status=status.HTTP_201_CREATED)


class FormDuplicateView(APIView):
    permission_area = 'metadata'

    def post(self, request, pk):
        group = MetaDataGroup.objects.filter(pk=pk).first()
        if group is None:
            return Response({'detail': 'Form not found.'}, status=status.HTTP_404_NOT_FOUND)
        copy, steps = import_form(read_file(export_form(group)), get_profile(request.user).language)
        log_action(request, 'create', label=f'Copy of a form: {copy.name}', target_type='MetaDataGroup',
                   target_id=copy.id, details={'from': group.id, 'questions': len(steps['questions'])})
        return Response({'id': copy.id, 'name': copy.name, 'questions': len(steps['questions'])},
                        status=status.HTTP_201_CREATED)
