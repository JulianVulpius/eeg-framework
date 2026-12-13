CHOICES = {
    'toast_position': ('top-right', 'top-center', 'top-left', 'bottom-right', 'bottom-center', 'bottom-left'),
    'toast_duration': ('normal', 'short', 'long'),
    'font_scale': ('normal', 'large', 'larger'),
    'density': ('comfortable', 'compact'),
    'motion': ('system', 'reduced'),
    'id_column': ('hidden', 'shown'),
}
DEFAULTS = {key: values[0] for key, values in CHOICES.items()}


def merged(stored, base=None):
    result = dict(DEFAULTS)
    for layer in (base, stored):
        for key, value in (layer or {}).items():
            if key in CHOICES and value in CHOICES[key]:
                result[key] = value
    return result


def changed(stored, update, base=None):
    if not isinstance(update, dict):
        return stored or {}, {'preferences': 'Expected an object of settings.'}
    base = base or DEFAULTS
    result = {key: value for key, value in (stored or {}).items() if key in CHOICES and value in CHOICES[key]}
    problems = {}
    for key, value in update.items():
        if key not in CHOICES:
            problems[key] = 'Unknown setting.'
        elif value not in CHOICES[key]:
            problems[key] = f"Allowed: {', '.join(CHOICES[key])}."
        elif value == base.get(key, DEFAULTS[key]):
            result.pop(key, None)
        else:
            result[key] = value
    return result, problems


def lab_standard():
    from django.db.utils import OperationalError, ProgrammingError
    from eeg_api.models import SystemSettings
    try:
        return merged(SystemSettings.load().display_defaults)
    except (OperationalError, ProgrammingError, AttributeError):
        return dict(DEFAULTS)


def cleaned_standard(value):
    return changed({}, value, DEFAULTS)
