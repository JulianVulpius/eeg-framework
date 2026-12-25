import re
from datetime import date, datetime

from django.utils import timezone

_GERMAN_DATE = re.compile(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$')
_ISO_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_GERMAN_MOMENT = re.compile(r'^(\d{1,2}\.\d{1,2}\.\d{4})[ T](.+)$')
_ISO_MOMENT = re.compile(r'^\d{4}-\d{2}-\d{2}[ T]\d{1,2}:\d{2}')
_TIME = re.compile(r'^(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?$')


def age_on(birthday, day):
    if not birthday or not day:
        return None
    return day.year - birthday.year - ((day.month, day.day) < (birthday.month, birthday.day))


def parse_date_value(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or '').strip()
    german = _GERMAN_DATE.match(text)
    try:
        if german:
            day, month, year = (int(part) for part in german.groups())
            return date(year, month, day)
        return date.fromisoformat(text) if _ISO_DATE.match(text) else None
    except ValueError:
        return None


def parse_datetime_value(value):
    parsed = value if isinstance(value, datetime) else _moment_in(str(value or '').strip())
    if parsed is None:
        return None
    if parsed.tzinfo is not None:
        try:
            parsed = timezone.localtime(parsed).replace(tzinfo=None)
        except OverflowError:
            return None
    return parsed.replace(microsecond=0)


def format_datetime_value(value):
    return value.strftime('%Y-%m-%dT%H:%M:%S' if value.second else '%Y-%m-%dT%H:%M')


def _moment_in(text):
    german = _GERMAN_MOMENT.match(text)
    try:
        if german:
            return _german_moment(*german.groups())
        return datetime.fromisoformat(text.replace('Z', '+00:00')) if _ISO_MOMENT.match(text) else None
    except ValueError:
        return None


def _german_moment(day_text, clock_text):
    day, clock = parse_date_value(day_text), _TIME.match(clock_text.strip())
    if day is None or clock is None:
        return None
    hour, minute, second = (int(part or 0) for part in clock.groups())
    return datetime(day.year, day.month, day.day, hour, minute, second)
