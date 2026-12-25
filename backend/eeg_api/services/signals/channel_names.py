import re

TRIGGER_COLUMNS = ('trig', 'trigger', 'triggers', 'marker', 'markers', 'event', 'events')
COUNTER_COLUMNS = ('cnt', 'counter', 'sample', 'samples', 'sample_index')
DELTA_COLUMNS = ('dt',)
STATUS_COLUMNS = (*TRIGGER_COLUMNS, 'status')
TIME_COLUMNS = ('time', 'timestamp', 'timestamps', 'zeit', 'zeitstempel', 'seconds', 'sekunden', 'lsl_timestamp', 't')
SILENT_COLUMNS = {*STATUS_COLUMNS, *COUNTER_COLUMNS, *DELTA_COLUMNS, *TIME_COLUMNS, 'bat', 'battery', 'battery level',
                  'valid', 'validation', 'validation indicator'}
_EXTRA = re.compile(r'^(?:acc|gyr|mag|battery|counter|valid|trigger|marker|timestamp|sample|packet|status|stim|sti\b)', re.I)


def is_extra_channel(name):
    text = str(name or '').strip().lower()
    return text.split('(')[0].strip() in SILENT_COLUMNS or bool(_EXTRA.match(text))
