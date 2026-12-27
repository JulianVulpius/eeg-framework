import re

from django.http import HttpResponse, StreamingHttpResponse

CHUNK = 64 * 1024
WANTED = re.compile(r'bytes=(?!-$)(\d{0,15})-(\d{0,15})')


def _first_and_last(wanted, size):
    first, last = wanted.groups()
    if not first:
        return max(0, size - int(last or 0)), size - 1
    return int(first), min(int(last or size), size - 1)


def _read(file, amount):
    with file:
        while amount > 0 and (piece := file.read(min(amount, CHUNK))):
            amount -= len(piece)
            yield piece


def wanted_part(request, response):
    if response.status_code != 200:
        return response
    response['Accept-Ranges'] = 'bytes'
    wanted = WANTED.fullmatch(request.headers.get('Range', ''))
    is_same_file = request.headers.get('If-Range') in (None, response['Last-Modified'])
    if request.method != 'GET' or wanted is None or not is_same_file:
        return response
    size = int(response['Content-Length'])
    first, last = _first_and_last(wanted, size)
    if first > last:
        response.file_to_stream.close()
        return HttpResponse(status=416, headers={'Content-Range': f'bytes */{size}'})
    response.file_to_stream.seek(first)
    return StreamingHttpResponse(_read(response.file_to_stream, last - first + 1), status=206, headers={
        **response.headers, 'Content-Range': f'bytes {first}-{last}/{size}', 'Content-Length': str(last - first + 1)})
