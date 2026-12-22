import base64
import inspect
import io
import json
import math
import os
import sys
import traceback
import warnings

os.environ['MPLBACKEND'] = 'AGG'
warnings.simplefilter('ignore')

import numpy as np

ADDON = 'addon.py'
WRAPPER = {'rows', 'columns', 'table', 'tables', 'pictures', 'figures', 'chart', 'warnings'}
_addon = {}


def _same(a, b):
    return str('' if a is None else a).strip().casefold() == str('' if b is None else b).strip().casefold()


class Settings(dict):
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)


class Marker(Settings):
    pass


class File:
    def __init__(self, name, text):
        self.name = name
        self.text = text


class Recording:
    def __init__(self, head, times, values):
        self.signal = head.get('signal', '')
        self.type = head.get('type', '')
        self.srate = float(head.get('srate') or 0)
        self.unit = head.get('unit', '')
        self.channels = list(head.get('channels') or [])
        self.markers = [Marker(entry) for entry in head.get('markers') or []]
        self.times = np.frombuffer(times, dtype=np.float64)
        self.data = np.frombuffer(values, dtype=np.float32).reshape(len(self.channels), -1).astype(np.float64)
        self.duration = float(self.times[-1] - self.times[0]) if len(self.times) else 0.0

    def index_at(self, time):
        return int(np.searchsorted(self.times, time))

    def channel(self, name):
        for index, known in enumerate(self.channels):
            if _same(known, name):
                return self.data[index]
        return None

    def markers_of(self, name):
        return [marker for marker in self.markers if _same(marker.label, name) or _same(marker.value, name)]

    def between(self, name, start, end):
        series = self.channel(name)
        return np.empty(0) if series is None else series[self.index_at(start):self.index_at(end)]

    def to_mne(self, montage='standard_1020'):
        import mne
        mne.set_log_level('ERROR')
        if self.srate <= 0:
            raise ValueError('to_mne() braucht ein Signal mit fester Abtastrate / needs a signal with a fixed sampling rate.')
        factor = 1e-6 if self.signal == 'eeg' else 1.0
        raw = mne.io.RawArray(self.data * factor, mne.create_info(self.channels, self.srate, 'eeg' if self.signal == 'eeg' else 'misc'))
        if montage and self.signal == 'eeg':
            raw.set_montage(montage, match_case=False, on_missing='ignore')
        inside = [marker for marker in self.markers if 0 <= self.index_at(marker.time) < len(self.times)]
        if inside:
            raw.set_annotations(mne.Annotations([self.index_at(marker.time) / self.srate for marker in inside], 0,
                                                [marker.label or marker.value for marker in inside]))
        return raw


def _plain(value):
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, np.ndarray):
        return [_plain(entry) for entry in value.tolist()]
    if isinstance(value, dict):
        return {str(key): _plain(entry) for key, entry in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_plain(entry) for entry in value]
    text = str(value)
    return None if text in ('NaT', '<NA>') else text


def _is_frame(value):
    return 'pandas' in sys.modules and isinstance(value, sys.modules['pandas'].DataFrame)


def _table(value, columns=None):
    if _is_frame(value):
        if any(name is not None for name in value.index.names):
            value = value.reset_index()
        labels = value.attrs.get('labels') or {}
        names = [str(name) for name in value.columns]
        rows = [dict(zip(names, (_plain(cell) for cell in row))) for row in value.itertuples(index=False, name=None)]
        return {'columns': columns or [{'key': name, 'label': labels.get(name, name)} for name in names], 'rows': rows}
    if isinstance(value, dict) and 'rows' in value:
        return _table(value['rows'], value.get('columns'))
    if isinstance(value, dict):
        value = [value]
    rows = [_plain(dict(row)) for row in value]
    return {'columns': columns or [], 'rows': rows}


def _picture(name, figure):
    if hasattr(figure, 'figure') and not hasattr(figure, 'savefig'):
        figure = figure.figure
    target = io.BytesIO()
    figure.savefig(target, format='png', dpi=110, bbox_inches='tight')
    return {'name': str(name or ''), 'src': 'data:image/png;base64,' + base64.b64encode(target.getvalue()).decode('ascii')}


def _pictures(value):
    if value is None:
        return []
    if isinstance(value, dict):
        pairs = [(value.get('name'), value['figure'])] if 'figure' in value else list(value.items())
    elif isinstance(value, (list, tuple)):
        pairs = []
        for entry in value:
            if isinstance(entry, dict):
                pairs.append((entry.get('name'), entry.get('figure')))
            elif isinstance(entry, tuple) and len(entry) == 2:
                pairs.append(entry if isinstance(entry[0], str) else (entry[1], entry[0]))
            else:
                pairs.append(('', entry))
    else:
        pairs = [('', value)]
    return [_picture(name, figure) for name, figure in pairs if figure is not None]


def _result(value):
    if value is None:
        raise ValueError('analyse() hat nichts zurückgegeben / returned nothing.')
    if not isinstance(value, dict) or not WRAPPER & set(value):
        return _table(value)
    out = {'warnings': [str(entry) for entry in value.get('warnings') or []]}
    if value.get('chart'):
        out['chart'] = _plain(value['chart'])
    main = value.get('table') if value.get('table') is not None else value.get('rows')
    if main is not None:
        out.update(_table(main, _plain(value.get('columns')) if value.get('columns') is not None else None))
    tables = value.get('tables')
    if tables is not None:
        pairs = tables.items() if isinstance(tables, dict) else [(entry.get('name'), entry) for entry in tables]
        out['tables'] = [{'name': str(name or ''), **_table(entry)} for name, entry in pairs]
    out['pictures'] = _pictures(value.get('pictures')) + _pictures(value.get('figures'))
    return out


def _problem(error):
    if isinstance(error, SyntaxError):
        return f'{type(error).__name__}: {error.msg} (line {error.lineno}: {(error.text or "").strip()})'
    text = f'{type(error).__name__}: {error}'
    lines = [frame for frame in traceback.extract_tb(error.__traceback__) if frame.filename == ADDON]
    if lines:
        source = _addon.get('lines', [])
        number = lines[-1].lineno
        text += f' (line {number}: {source[number - 1].strip() if 0 < number <= len(source) else ""})'
    return text[:900]


def load_addon(code):
    _addon['lines'] = code.splitlines()
    names = {'__name__': 'addon'}
    try:
        exec(compile(code, ADDON, 'exec'), names)
    except Exception as error:
        return _problem(error)
    function = names.get('analyse') or names.get('analyze')
    if not callable(function):
        return 'def analyse(...) fehlt / is missing.'
    _addon['function'] = function
    return ''


def _first_argument(data, times, values):
    if data.get('recording'):
        return Recording(data['recording'], times.to_py(), values.to_py())
    if data.get('table'):
        import pandas as pd
        columns = data['table']['columns']
        frame = pd.DataFrame(data['table']['rows'], columns=[column['key'] for column in columns])
        for column in columns:
            if column.get('type') == 'number':
                frame[column['key']] = pd.to_numeric(frame[column['key']], errors='coerce')
        frame.attrs['labels'] = {column['key']: column.get('label') or column['key'] for column in columns}
        return frame
    return [File(entry['name'], entry['text']) for entry in data.get('files') or []]


async def answer(text, times=None, values=None):
    try:
        data = json.loads(text)
        arguments = [_first_argument(data, times, values), Settings(data.get('settings') or {})]
        function = _addon['function']
        accepted = [entry for entry in inspect.signature(function).parameters.values()
                    if entry.kind in (entry.POSITIONAL_ONLY, entry.POSITIONAL_OR_KEYWORD, entry.VAR_POSITIONAL)]
        if len(accepted) == 1 and accepted[0].kind != accepted[0].VAR_POSITIONAL:
            arguments = arguments[:1]
        value = function(*arguments)
        if inspect.isawaitable(value):
            value = await value
        return json.dumps(_result(value), ensure_ascii=False, allow_nan=False)
    except Exception as error:
        return json.dumps({'problem': _problem(error)}, ensure_ascii=False)
    finally:
        if 'matplotlib.pyplot' in sys.modules:
            sys.modules['matplotlib.pyplot'].close('all')
