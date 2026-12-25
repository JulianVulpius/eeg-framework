from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.permissions import MODEL_AREAS, forbidden, user_can
from eeg_api.services.exports.csv_output import csv_response, csv_text
from eeg_api.services.imports import import_csv as ic
from eeg_api.services.imports.import_result import ImportOptionError
from eeg_api.services.imports.import_run import KINDS, run_import
from eeg_api.services.imports.import_templates import template
from eeg_api.services.imports.import_undo import UndoError, undo_import

AREAS = {'subjects': 'subjects', 'answers': 'sessions', 'session-forms': 'sessions'}
OPTIONS = ('mode', 'event', 'group', 'group_id', 'create_sessions', 'model', 'columns', 'page_group', 'failed_rows')


def _problem(error_code, exc):
    return Response({'error_code': error_code, 'code': exc.code, 'params': exc.params, 'detail': str(exc),
                     'columns': getattr(exc, 'columns', {})},
                    status=status.HTTP_400_BAD_REQUEST)


class _ImportBase(APIView):
    study_scope_per_row = True

    @property
    def permission_area(self):
        kind = self.kwargs.get('kind')
        if kind == 'table-forms':
            request = self.request
            model = request.query_params.get('model') or (
                request.data.get('model') if request.method == 'POST' and hasattr(request.data, 'get') else '')
            return MODEL_AREAS.get(str(model or '').lower(), 'metadata')
        return AREAS.get(kind, 'sessions')


class ImportView(_ImportBase):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, kind):
        if kind not in KINDS:
            return Response({'detail': 'Unknown import.'}, status=status.HTTP_404_NOT_FOUND)
        if not user_can(request.user, 'import', 'edit'):
            raise forbidden('PERMISSION_DENIED', 'Missing right: import (edit).')
        upload = request.FILES.get('file')
        if upload is None:
            return Response({'error_code': 'IMPORT_FILE', 'code': 'file_missing', 'params': {},
                             'detail': 'Choose a CSV file.'}, status=status.HTTP_400_BAD_REQUEST)
        options = {key: request.data.get(key) for key in OPTIONS}
        dry_run = str(request.data.get('dry_run', '1')).strip().lower() not in ('0', 'false', 'no')
        try:
            result = run_import(kind, request, upload.read(ic.MAX_BYTES + 1), upload.name, options,
                                dry_run=dry_run or bool(options['failed_rows']))
        except ic.ImportFileError as exc:
            return _problem('IMPORT_FILE', exc)
        except ImportOptionError as exc:
            return _problem('IMPORT_OPTIONS', exc)
        return Response(result)


class ImportUndoView(_ImportBase):

    def post(self, request, kind):
        if kind not in KINDS:
            return Response({'detail': 'Unknown import.'}, status=status.HTTP_404_NOT_FOUND)
        if not user_can(request.user, 'import', 'edit'):
            raise forbidden('PERMISSION_DENIED', 'Missing right: import (edit).')
        try:
            return Response(undo_import(request, kind, request.data.get('undo')))
        except UndoError as exc:
            return _problem('IMPORT_OPTIONS', exc)


class ImportTemplateView(_ImportBase):
    def get(self, request, kind):
        if kind not in KINDS:
            return Response({'detail': 'Unknown import.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            name, header, rows = template(kind, request.query_params, request.user)
        except ImportOptionError as exc:
            return _problem('IMPORT_OPTIONS', exc)
        return csv_response(name, csv_text(header, rows))
