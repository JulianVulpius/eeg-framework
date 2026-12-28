from django.http import FileResponse, HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.file_names import name_download
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.exports.bids import BidsExport
from eeg_api.services.exports.session_export import FILE_TYPES, FORMATS, TABLES, SessionExport, file_name
from eeg_api.services.exports.xlsx_output import CONTENT_TYPE
from eeg_api.services.sessions.session_selection import filter_sessions, ids_of


def _download(content, name):
    if not isinstance(content, str):
        kind = CONTENT_TYPE if name.endswith('.xlsx') else 'application/zip'
        return FileResponse(content, content_type=kind, as_attachment=True, filename=name)
    return name_download(HttpResponse(content, content_type='text/csv; charset=utf-8'), name)


class SessionExportView(APIView):
    permission_area = 'export'

    def get(self, request):
        params = request.query_params
        layout = params.get('layout', 'wide')
        if layout not in FORMATS:
            return Response({"layout": f"Choose one of: {', '.join(FORMATS)}."}, status=400)
        file_type = params.get('file_type') or params.get('delimiter')
        file_type = file_type if file_type in FILE_TYPES else 'semicolon'
        sessions = filter_sessions(params)

        if layout == 'bids':
            bids = BidsExport(sessions, originals=params.get('originals') != '0')
            if params.get('preview'):
                return Response(bids.summary())
            self._log(request, layout)
            return _download(bids.zip_file(), file_name(sessions, layout, 'zip'))

        export = SessionExport(sessions, ids_of(params.get('forms')))
        if params.get('preview'):
            return Response(export.summary())
        if file_type == 'xlsx' and export.too_large_for_excel(layout):
            return Response({'detail': 'This export does not fit into an Excel file. Choose CSV.'}, status=400)
        ending = 'xlsx' if file_type == 'xlsx' else 'csv'
        if params.get('codebook'):
            return _download(export.codebook_file(layout, file_type), file_name(sessions, layout, ending, explained=True))
        self._log(request, layout)
        if layout in TABLES:
            return _download(export.file(layout, file_type), file_name(sessions, layout, ending))
        return _download(export.zip_file(file_type), file_name(sessions, layout, 'zip'))

    @staticmethod
    def _log(request, layout):
        filters = {key: value for key, value in request.query_params.items() if key != 'preview' and value}
        log_action(request, 'export', label=f'Sessions ({layout})', target_type='SessionExport', details={'filters': filters})
