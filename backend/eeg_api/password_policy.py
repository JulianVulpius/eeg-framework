from django.core.exceptions import ValidationError
from django.db.utils import OperationalError, ProgrammingError

DEFAULTS = {'min_length': 8, 'require_digit': False, 'require_mixed_case': False, 'require_special': False,
            'username_min_length': 3}
LIMITS = {'password_min_length': (6, 64), 'username_min_length': (1, 30)}


def current_rules():
    from eeg_api.models import SystemSettings
    try:
        return SystemSettings.load().password_rules()
    except (OperationalError, ProgrammingError):
        return dict(DEFAULTS)


def is_special(char):
    return not char.isalnum() and not char.isspace()


def password_problems(password, rules=None):
    rules = rules or current_rules()
    password = password or ''
    problems = []
    if len(password) < rules['min_length']:
        problems.append(f"The password needs at least {rules['min_length']} characters.")
    if rules['require_digit'] and not any(c.isdigit() for c in password):
        problems.append('The password needs at least one digit.')
    if rules['require_mixed_case'] and not (any(c.islower() for c in password) and any(c.isupper() for c in password)):
        problems.append('The password needs upper and lower case letters.')
    if rules['require_special'] and not any(is_special(c) for c in password):
        problems.append('The password needs at least one special character (e.g. ! ? # %).')
    return problems


def username_problems(username, rules=None):
    rules = rules or current_rules()
    if len((username or '').strip()) < rules['username_min_length']:
        return [f"The user name needs at least {rules['username_min_length']} characters."]
    return []


class PolicyPasswordValidator:

    def validate(self, password, user=None):
        problems = password_problems(password)
        if problems:
            raise ValidationError(problems, code='password_policy')

    def get_help_text(self):
        rules = current_rules()
        parts = [f"at least {rules['min_length']} characters"]
        if rules['require_digit']:
            parts.append('a digit')
        if rules['require_mixed_case']:
            parts.append('upper and lower case letters')
        if rules['require_special']:
            parts.append('a special character')
        return 'Your password needs ' + ', '.join(parts) + '.'
