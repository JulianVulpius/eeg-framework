from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.services.audit_log import log_action
from eeg_api.services.bids import BidsExport
from eeg_api.services.export import DELIMITERS, FORMATS, SessionExport, filter_sessions


class SessionExportView(APIView):
    permission_area = 'export'

    def get(self, request):
        params = request.query_params
        export_format = params.get('layout', 'wide')
        if export_format not in FORMATS:
            return Response({"layout": f"Choose one of: {', '.join(FORMATS)}."}, status=400)
        delimiter = DELIMITERS.get(params.get('delimiter', 'semicolon'), ';')
        stamp = f"{timezone.localtime():%Y%m%d_%H%M}"
        filters = {key: value for key, value in params.items() if key not in ('preview',) and value}

        if export_format == 'bids':
            bids = BidsExport(filter_sessions(params))
            if params.get('preview'):
                return Response(bids.summary())
            log_action(request, 'export', label='Sessions (bids)', target_type='SessionExport',
                       details={'filters': filters})
            return FileResponse(bids.zip_file(), content_type='application/zip', as_attachment=True,
                                filename=f"bids_{stamp}.zip")

        export = SessionExport(filter_sessions(params))
        if params.get('preview'):
            return Response(export.summary())

        log_action(request, 'export', label=f'Sessions ({export_format})', target_type='SessionExport',
                   details={'filters': filters})
        if export_format == 'zip':
            response = FileResponse(export.zip_file(delimiter), content_type='application/zip',
                                    as_attachment=True, filename=f"sessions_{stamp}.zip")
            return response

        content = export.wide_csv(delimiter) if export_format == 'wide' else export.long_csv(delimiter)
        response = HttpResponse(content, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="sessions_{export_format}_{stamp}.csv"'
        return response
