import json
import math
import os
import re
import time

from django.core.files.uploadedfile import SimpleUploadedFile

from eeg_api.services.signals.xdf_writer import demo_recording


def upload_xdf(client, session, seconds=30, name='rec.xdf'):
    upload = SimpleUploadedFile(name, demo_recording(seconds=seconds, start=1000.0),
                                content_type='application/octet-stream')
    response = client.post('/api/recordings/', {'session': session.id, 'recording_type': 'LSL', 'file': upload},
                           format='multipart')
    assert response.status_code == 201, response.data
    return response.data['id']


def csv_file(text, name='import.csv'):
    return SimpleUploadedFile(name, ('﻿' + text).encode('utf-8'), content_type='text/csv')


ADDON = '''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<script type="application/json" id="eeg-addon">
{"name": "Reaktionstest",
 "outputs": [{"key": "rt_mean", "label": "Mittlere Reaktionszeit (ms)", "type": "number"},
             {"key": "misses", "label": "Verpasste Reize", "type": "integer"}],
 "settings": [{"key": "trials", "label": "Durchgaenge", "type": "integer", "default": 10, "min": 1, "max": 50}],
 "triggers": [{"code": "1", "label": "Kreis"}]}
</script>
</head>
<body><div id="dot"></div>
<script>eeg.trigger('1', 'Kreis'); eeg.complete({rt_mean: 300, misses: 0});</script>
</body>
</html>'''


def file_data(html):
    match = re.search(r'<script id="daten" type="application/json">(.*?)</script>', html, re.DOTALL)
    return json.loads(match.group(1))


MINIMAL = '''<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">
{"name": "Verdoppeln", "kind": "step", "settings": [{"key": "spalte", "label": "Spalte", "type": "column", "numbers": true},
 {"key": "faktor", "label": "Faktor", "type": "number", "default": "2"}]}
</script></head><body><script>eeg.analysis(function (input) { return input.table })</script></body></html>'''


def bdf(seconds=20, rate=250, width=3, begin=0):
    labels = ['EEG 1', 'EEG 2', 'BAT', 'STATUS', 'BDF Annotations' if width == 3 else 'EDF Annotations']
    amounts, top = [rate, rate, rate, rate, 40], 2 ** (8 * width - 1) - 1
    scales = [(-1000, 1000), (-1000, 1000), (0, 100), (-top - 1, top), (-top - 1, top)]

    def cells(values, size):
        return ''.join(str(value).ljust(size)[:size] for value in values)
    head = (b'\xffBIOSEMI' if width == 3 else b'0       ') + (
        cells(['X'], 80) + cells(['X'], 80) + '01.01.2612.00.00' + cells([256 * 6], 8) + cells(['24BIT'], 44) + cells([seconds], 8)
        + cells([1], 8) + cells([5], 4) + cells(labels, 16) + cells([''] * 5, 80) + cells(['uV', 'mV', '%', '', ''], 8)
        + cells([low for low, _ in scales], 8) + cells([high for _, high in scales], 8) + cells([-top - 1] * 5, 8) + cells([top] * 5, 8)
        + cells([''] * 5, 80) + cells(amounts, 8) + cells([''] * 5, 32)).encode('latin-1')
    body = bytearray()
    for second in range(seconds):
        for channel in range(2):
            for i in range(rate):
                value = 20 * math.sin(2 * math.pi * 10 * (second + i / rate)) / (1 if channel == 0 else 1000)
                body += int(round((value + 1000) / 2000 * (2 * top + 1) - top - 1)).to_bytes(width, 'little', signed=True)
        body += (0).to_bytes(width, 'little') * rate
        for i in range(rate):
            body += (7 if second == 5 and i < 4 else 0).to_bytes(width, 'little')
        note = f'+{second + begin}\x14\x14\x00' + (f'+{8.5 + begin}\x14Eyes closed\x14\x00' if second == 8 else '')
        body += note.encode().ljust(40 * width, b'\x00')
    return head + bytes(body)


def write(folder, name, data, age_s=60):
    path = os.path.join(folder, name)
    with open(path, 'wb') as handle:
        handle.write(data)
    past = time.time() - age_s
    os.utime(path, (past, past))
    return path
