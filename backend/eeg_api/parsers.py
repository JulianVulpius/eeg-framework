import re

from django.conf import settings
from django.core.exceptions import RequestDataTooBig
from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser

_UNREADABLE = re.compile('[\x00\ud800-\udfff]')


def readable(value):
    if isinstance(value, str):
        return _UNREADABLE.sub('', value)
    if isinstance(value, list):
        return [readable(item) for item in value]
    if isinstance(value, dict):
        return {readable(key): readable(item) for key, item in value.items()}
    return value


class BodyParser(JSONParser):

    def parse(self, stream, media_type=None, parser_context=None):
        request = (parser_context or {}).get('request')
        if request is not None and int(request.META.get('CONTENT_LENGTH') or 0) > settings.DATA_UPLOAD_MAX_MEMORY_SIZE:
            raise RequestDataTooBig()
        try:
            data = readable(super().parse(stream, media_type, parser_context))
        except RecursionError:
            raise ParseError('Too many levels.')
        if data is None:
            return {}
        view = (parser_context or {}).get('view')
        if isinstance(data, dict) or isinstance(data, list) and getattr(view, 'action', None) in getattr(view, 'list_actions', ()):
            return data
        raise ParseError('Expected an object ({...}).')
