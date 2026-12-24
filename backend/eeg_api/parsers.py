from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser


def without_nul(value):
    if isinstance(value, str):
        return value.replace('\x00', '')
    if isinstance(value, list):
        return [without_nul(item) for item in value]
    if isinstance(value, dict):
        return {without_nul(key): without_nul(item) for key, item in value.items()}
    return value


class BodyParser(JSONParser):

    def parse(self, stream, media_type=None, parser_context=None):
        data = without_nul(super().parse(stream, media_type, parser_context))
        if data is None:
            return {}
        view = (parser_context or {}).get('view')
        if isinstance(data, dict) or isinstance(data, list) and getattr(view, 'action', None) in getattr(view, 'list_actions', ()):
            return data
        raise ParseError('Expected an object ({...}).')
