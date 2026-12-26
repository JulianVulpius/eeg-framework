WIDE_COLUMNS = [
    'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'gender', 'age_at_session',
    'start', 'location', 'notes', 'device_setups', 'recordings', 'documents_confirmed',
    'filled_at_home',
]
SUBJECT_COLUMNS = ['subject', 'study', 'group', 'gender', 'age_at_first_session', 'sessions']
LONG_COLUMNS = [
    'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'start',
    'form', 'component', 'question', 'data_type', 'value', 'source',
]
DEVICE_COLUMNS = [
    'session_id', 'subject', 'device', 'set_up_at', 'expected_channels', 'channels_good',
    'channels_not_good', 'problem_channels', 'settings',
]
FILE_COLUMNS = ['session_id', 'subject', 'slot', 'type', 'category', 'device', 'file', 'path_in_zip', 'description',
                'lsl_streams']
BIOSIGNAL_COLUMNS = [
    'session_id', 'subject', 'stream_id', 'modality', 'unit', 'source', 'device',
    'timestamp', 'seconds_from_stream_start', 'value', 'device_timestamp',
]
MARKER_COLUMNS = [
    'session_id', 'subject', 'run_id', 'playlist', 'sequence', 'client_time', 'run_elapsed_s',
    'kind', 'trigger_value', 'message', 'status', 'lsl_time',
]
