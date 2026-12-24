import csv
import io
import re
from decimal import Decimal, InvalidOperation

from django.http import HttpResponse
from django.utils.text import get_valid_filename

_FORMULA = re.compile(r"^'*[=+\-@\t\r]")
_GUARDED = re.compile(r"^''*[=+\-@\t\r]")
_NUMBER = re.compile(r'^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$')


def number(value):
    if isinstance(value, str) and _NUMBER.match(value.strip()):
        try:
            return Decimal(value.strip().replace(',', '.'))
        except InvalidOperation:
            return value
    return value


def cell(value, delimiter=';'):
    if value is None:
        return ''
    if isinstance(value, (float, Decimal)):
        text = repr(value) if isinstance(value, float) else str(value)
        return text.replace('.', ',') if delimiter == ';' else text
    if isinstance(value, str) and len(value) > 1 and _FORMULA.match(value) and not _NUMBER.match(value):
        return "'" + value
    return value


def unguarded(text):
    return text[1:] if _GUARDED.match(text) and not _NUMBER.match(text[1:]) else text


def csv_text(header, rows=(), delimiter=';', before=()):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    for row in (*before, header):
        writer.writerow([cell(value, delimiter) for value in row])
    for row in rows:
        writer.writerow([cell(value, delimiter) for value in row])
    return '\ufeff' + buffer.getvalue()


def csv_response(name, text):
    response = HttpResponse(text, content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{get_valid_filename(name)}"'
    return response
