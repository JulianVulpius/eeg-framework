from eeg_api.server_messages import translate

HEADER = ('Column', 'Meaning', 'Form', 'Question', 'Type of answer', 'Possible values', 'Empty cell')
RULES = ('expected_data_type', 'min_value', 'max_value', 'choices', 'scale_min_label', 'scale_max_label', 'description')
TYPES = {
    'STRING': 'Text', 'INTEGER': 'Whole number', 'FLOAT': 'Number', 'BOOLEAN': 'Yes or no', 'JSON': 'JSON', 'SCALE': 'Scale',
    'CHOICE': 'Single choice', 'RANKING': 'Ranking', 'MULTI_CHOICE': 'Multiple choice', 'DATE': 'Date',
    'DATETIME': 'Date and time',
}
_DAY, _MOMENT = 'YYYY-MM-DD', 'YYYY-MM-DD HH:MM'
_NOT_ASKED = 'Not answered or not asked in this session'
_NO_SESSION = 'Not answered, not asked or no session for this appointment'

_WHO = {
    'subject': ('Identifier of the subject', '', ''),
    'study': ('Study', '', ''),
    'group': ('Group of the study', '', ''),
    'gender': ('Gender', 'F = female, M = male, O = other', 'Not entered'),
}
_SESSION = {
    **_WHO,
    'session_id': ('Number of the session in the app, the same in every table', '', ''),
    'phase_order': ('Position of the appointment in the group (1 = first)', '', ''),
    'page_group': ('Appointment', '', ''),
    'start': ('Start of the session', _MOMENT, ''),
}
TABLES = {
    'wide': {
        **_SESSION,
        'age_at_session': ('Age in years on the day of the session', '', 'Date of birth not entered'),
        'location': ('Location', '', 'Not entered'),
        'notes': ('Notes on the session', '', 'No notes'),
        'device_setups': ('Number of device setups in the session', '', ''),
        'recordings': ('Number of recordings in the session', '', ''),
        'documents_confirmed': ('Documents the subject confirmed as read, with the time', '', 'None'),
        'filled_at_home': ('Time at which the questionnaire for at home was filled in', _MOMENT, 'Not filled in at home'),
    },
    'subject': {
        **_WHO,
        'age_at_first_session': ('Age in years on the day of the first session in this file', '', 'Date of birth not entered'),
        'sessions': ('Number of sessions of the subject in this file', '', ''),
    },
    'long': {
        **_SESSION,
        'form': ('Form, with the component or the page if it is used more than once', '', ''),
        'component': ('Component of the study in which the form is used', '', 'Added by hand, without a component'),
        'question': ('Question', '', ''),
        'data_type': ('Type of the answer', ', '.join(TYPES), ''),
        'value': (
            'Answer. Multiple choice and ranking are a list in square brackets, a ranking begins with the first place', '', ''),
        'source': ('Where the answer comes from', 'runner = answered in the session, manual = added by hand, '
                   'home = questionnaire for at home, read back and not changed since', ''),
    },
    'devices': {
        **_SESSION,
        'device': ('Device', '', ''),
        'set_up_at': ('Time of the device setup', _MOMENT, ''),
        'expected_channels': ('Number of planned channels', '', ''),
        'channels_good': ('Number of channels rated as good', '', ''),
        'channels_not_good': ('Number of channels not rated as good', '', ''),
        'problem_channels': ('Names of the channels that are not good', '', 'None'),
        'settings': ('Settings of the device in this session', '', 'None'),
    },
    'files': {
        **_SESSION,
        'slot': ('Place in the appointment to which the recording belongs', '', 'Not assigned to a place'),
        'type': ('Type of the recording', 'EEG, HEART_RATE, LSL, GENERIC = document or other', ''),
        'category': ('Category of a document', '', 'None'),
        'device': ('Device', '', 'Not entered'),
        'file': ('Name of the file', '', ''),
        'path_in_zip': ('Place of the file in this ZIP file', '', ''),
        'description': ('Description', '', 'None'),
        'lsl_streams': ('Signals in the recording: name, channels, sampling rate, duration', '', 'Not a file with signals'),
    },
    'biosignals': {
        **_SESSION,
        'stream_id': ('Number of the pulse or signal recording', '', ''),
        'modality': ('Kind of signal, e.g. heart rate', '', ''),
        'unit': ('Unit', '', ''),
        'source': ('Source of the signal', '', ''),
        'device': ('Device', '', 'Not entered'),
        'timestamp': ('Time of the value on the clock of the lab computer', '', ''),
        'seconds_from_stream_start': ('Seconds since the start of this recording', '', ''),
        'value': ('Value', '', ''),
        'device_timestamp': ('Time of the device itself', '', 'The device sent no time'),
    },
    'markers': {
        **_SESSION,
        'run_id': ('Number of the presentation', '', ''),
        'playlist': ('Playlist', '', ''),
        'sequence': ('Position in the presentation', '', ''),
        'client_time': ('Time on the clock of the lab computer', '', ''),
        'run_elapsed_s': ('Seconds since the start of the presentation', '', ''),
        'kind': ('Kind of entry', 'trigger = marker, other values = events of the presentation', ''),
        'trigger_value': ('Marker value', '', 'No marker'),
        'message': ('Text of the entry', '', ''),
        'status': ('Whether the marker was sent', '', ''),
        'lsl_time': ('Time of the same marker in the XDF file', '', 'Not sent over LSL'),
    },
}


def plain(value):
    return f'{value:g}' if isinstance(value, float) else str(value)


def _scale(entry):
    low, high = entry.get('min_value'), entry.get('max_value')
    ends = ((low, entry.get('scale_min_label')), (high, entry.get('scale_max_label')))
    labels = [f'{plain(end)} = {label}' for end, label in ends if end is not None and label]
    return _range(low, high) + (f" ({', '.join(labels)})" if labels else '')


def _range(low, high):
    if low is not None and high is not None:
        return f"{plain(low)} {translate('to')} {plain(high)}"
    if low is not None:
        return f"{translate('from')} {plain(low)}"
    return f"{translate('up to')} {plain(high)}" if high is not None else ''


def _values(entry):
    kind = entry.get('expected_data_type')
    if kind == 'MULTI_CHOICE':
        return translate('1 = ticked, 0 = not ticked')
    if kind == 'RANKING':
        return translate(f"1 to {len(entry.get('choices') or [])} (1 = first place)")
    if kind == 'BOOLEAN':
        return translate('true = yes, false = no')
    if kind == 'CHOICE':
        return '; '.join(str(choice) for choice in entry.get('choices') or [])
    if kind == 'SCALE':
        return _scale(entry)
    if kind in ('DATE', 'DATETIME'):
        return translate(_DAY if kind == 'DATE' else _MOMENT)
    return _range(entry.get('min_value'), entry.get('max_value'))


def _meaning(entry, option):
    kind = entry.get('expected_data_type')
    if option is not None:
        return translate(f"Rank of the option '{option}'" if kind == 'RANKING' else f"Option '{option}' ticked")
    return (entry.get('description') or '').strip() or translate('Answer to the question')


def _either(texts):
    return ' / '.join(dict.fromkeys(text for text in texts if text))


def base_rows(table, columns):
    rows = []
    for column in columns:
        meaning, values, empty = TABLES[table][column]
        rows.append([column, *map(translate, (meaning, '', '', '', values, empty))])
    return rows


def question_row(column, form, question, option, entries, table='wide'):
    return [
        column, _either(_meaning(entry, option) for entry in entries), form, question,
        _either(translate(TYPES.get(entry.get('expected_data_type'), '')) for entry in entries),
        _either(_values(entry) for entry in entries),
        translate({'subject': _NO_SESSION, 'long': 'Without an answer there is no row'}.get(table, _NOT_ASKED)),
    ]


def start_row(column):
    return [column, translate('Start of the session'), '', '', '', translate(_MOMENT),
            translate('No session for this appointment')]


def side_by_side_row():
    return [translate('Appointment - Form - Question'),
            translate('Answers of all appointments side by side, explained under sessions_wide'),
            '', '', '', '', translate(_NO_SESSION)]


def title(layout=None):
    return translate({'wide': 'Sessions', 'subject': 'Subjects', 'long': 'Answers'}.get(layout, 'Explanation of the columns'))


def header(with_table=False):
    return [translate(name) for name in ((('Table',) if with_table else ()) + HEADER)]
