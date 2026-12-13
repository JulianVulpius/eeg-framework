import logging
import re

from django.core.cache import cache
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger('eeg_api.browser')

REPORT_LIMIT = 20
REPORT_WINDOW = 600
FIELD_LENGTHS = {'message': 500, 'source': 30, 'info': 200, 'path': 200, 'stack': 1500}
CONTROL_CHARACTERS = re.compile(r'[\x00-\x1f\x7f  ]+')


def clean(value, length):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return ''
    return CONTROL_CHARACTERS.sub(' ', str(value)).strip()[:length]


class ClientErrorView(APIView):
    auth_endpoint = True

    def post(self, request):
        data = request.data if hasattr(request.data, 'get') else {}
        report = {name: clean(data.get(name), length) for name, length in FIELD_LENGTHS.items()}
        if report['message']:
            key = f'client-errors:{request.user.pk}'
            count = cache.get(key, 0)
            if count < REPORT_LIMIT:
                cache.set(key, count + 1, REPORT_WINDOW)
                logger.warning('Browser error (%s) at %s, user %s: %s | %s | %s',
                               report['source'] or 'unknown', report['path'] or '?', request.user.get_username(),
                               report['message'], report['info'], report['stack'])
        return Response(status=status.HTTP_204_NO_CONTENT)
