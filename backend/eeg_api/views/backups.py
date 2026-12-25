from django.http import FileResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.parsers import BodyParser
from eeg_api.permissions import forbidden, user_can
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.system import backups


def _require(request, level):
    if not user_can(request.user, 'backups', level):
        raise forbidden('PERMISSION_DENIED', f'Missing right: backups ({level}).')


def _problem(exc, http=status.HTTP_400_BAD_REQUEST):
    if exc.code == 'unknown':
        http = status.HTTP_404_NOT_FOUND
    return Response({'error_code': 'BACKUP', 'code': exc.code, 'params': exc.params, 'detail': str(exc)}, status=http)


class BackupListView(APIView):
    permission_area = 'backups'
    parser_classes = [BodyParser]

    def get(self, request):
        return Response(backups.overview())

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        try:
            entry = backups.create(display_name(request.user), bool(data.get('media')))
        except backups.BackupError as exc:
            return _problem(exc)
        log_action(request, 'backup_created', label=f"Backup: {entry['name']}",
                   details={'media': entry['with_media'], 'size': entry['size'], 'media_files': entry['media_files'],
                            'xdf_files': entry['xdf_files']})
        return Response({'backup': entry, **backups.overview()}, status=status.HTTP_201_CREATED)


class BackupDetailView(APIView):
    permission_area = 'backups'

    def delete(self, request, name):
        try:
            backups.delete(name)
        except backups.BackupError as exc:
            return _problem(exc)
        log_action(request, 'backup_deleted', label=f'Backup: {name}')
        return Response(backups.overview())


class BackupDownloadView(APIView):
    permission_area = 'backups'

    def get(self, request, name):
        _require(request, 'edit')
        try:
            path = backups.find(name)
        except backups.BackupError as exc:
            return _problem(exc)
        log_action(request, 'backup_downloaded', label=f'Backup: {name}', details={'size': path.stat().st_size})
        return FileResponse(open(path, 'rb'), as_attachment=True, filename=name, content_type='application/zip')


class BackupRestoreView(APIView):
    permission_area = 'backups'
    parser_classes = [BodyParser]

    def post(self, request, name):
        _require(request, 'delete')
        data = request.data if isinstance(request.data, dict) else {}
        if data.get('confirm') != name:
            return _problem(backups.BackupError('confirm', 'Type the name of the backup to confirm the restore.'))
        try:
            order = backups.order_restore(name, display_name(request.user))
        except backups.BackupError as exc:
            return _problem(exc)
        log_action(request, 'restore_ordered', label=f'Backup: {name}', details={'with_media': order['with_media']})
        return Response(backups.overview())


class BackupRestoreCancelView(APIView):
    permission_area = 'backups'

    def delete(self, request):
        _require(request, 'delete')
        overview = backups.overview()
        if backups.cancel_restore():
            name = (overview.get('pending') or {}).get('name') or '?'
            log_action(request, 'restore_cancelled', label=f'Backup: {name}')
        return Response(backups.overview())
