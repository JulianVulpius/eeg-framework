import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import F
from django.utils import timezone

from eeg_api.models import Role, UserProfile

MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 5
PASSWORD_ALPHABET = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
PASSWORD_SPECIALS = '!?#%+-='


def default_language():
    wanted = getattr(settings, 'EEG_DEFAULT_LANGUAGE', '')
    return wanted if wanted in UserProfile.Language.values else UserProfile.Language.DE


def get_profile(user):
    profile, _created = UserProfile.objects.get_or_create(user=user, defaults={'language': default_language()})
    return profile


def generate_password(length=None, rules=None):
    from eeg_api.password_policy import current_rules, is_special, password_problems
    rules = rules or current_rules()
    length = max(length or 12, rules['min_length'])
    alphabet = PASSWORD_ALPHABET + (PASSWORD_SPECIALS if rules['require_special'] else '')
    while True:
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        if any(c.isdigit() for c in password) and any(c.islower() for c in password) \
                and any(c.isupper() for c in password) \
                and (not rules['require_special'] or any(is_special(c) for c in password)) \
                and not password_problems(password, rules):
            return password


def display_name(user):
    if user is None:
        return ''
    return f"{user.first_name} {user.last_name}".strip() or user.get_username()


def admin_role():
    role = Role.objects.filter(is_admin=True).order_by('id').first()
    if role is None:
        role = Role.objects.create(name='Administrator', key='admin', is_admin=True,
                                   description='May do everything. Cannot be changed.')
    return role


def active_admin_count(exclude_user_id=None):
    User = get_user_model()
    users = User.objects.filter(is_active=True)
    if exclude_user_id is not None:
        users = users.exclude(pk=exclude_user_id)
    supers = set(users.filter(is_superuser=True).values_list('pk', flat=True))
    by_role = set(users.filter(profile__roles__is_admin=True).values_list('pk', flat=True))
    return len(supers | by_role)


def lock_remaining_seconds(profile):
    if profile.locked_until and profile.locked_until > timezone.now():
        return int((profile.locked_until - timezone.now()).total_seconds()) + 1
    return 0


def lockout_rules():
    from eeg_api.models import SystemSettings
    try:
        system = SystemSettings.load()
        return max(1, system.max_failed_logins), max(1, system.lock_minutes)
    except Exception:
        return MAX_FAILED_LOGINS, LOCK_MINUTES


def register_failed_login(profile):
    max_failed, lock_minutes = lockout_rules()
    row = UserProfile.objects.filter(pk=profile.pk)
    row.update(failed_logins=F('failed_logins') + 1)
    locked = bool(row.filter(failed_logins__gte=max_failed).update(
        failed_logins=0, locked_until=timezone.now() + timedelta(minutes=lock_minutes)))
    profile.refresh_from_db(fields=['failed_logins', 'locked_until'])
    return locked


def register_successful_login(profile):
    if profile.failed_logins or profile.locked_until:
        profile.failed_logins = 0
        profile.locked_until = None
        profile.save(update_fields=['failed_logins', 'locked_until'])
