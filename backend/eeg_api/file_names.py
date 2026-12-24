import os
import re

from django.utils.http import content_disposition_header

_RESERVED = re.compile(r'(?:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])', re.IGNORECASE)


def safe_name(text, fallback='file', limit=60):
    name = re.sub(r'[^-\w.]', '', str(text or '').strip().replace(' ', '_'))[:limit].strip('.')
    if not name:
        return fallback
    head, dot, rest = name.partition('.')
    return f'{head}_{dot}{rest}' if _RESERVED.fullmatch(head) else name


def safe_file(name, fallback='file'):
    stem, ending = os.path.splitext(os.path.basename(str(name or '').replace('\\', '/')))
    return safe_name(stem, fallback, limit=120) + re.sub(r'[^\w.]', '', ending)[:12]


def name_download(response, name):
    response['Content-Disposition'] = content_disposition_header(True, name)
    return response
