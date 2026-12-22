import base64
import hashlib
import hmac
import secrets
import time
from urllib.parse import quote, urlencode

from django.utils import timezone

from eeg_api.models import UserProfile

ISSUER = 'EEG Framework'
PERIOD = 30
DIGITS = 6
WINDOW = 1
RECOVERY_COUNT = 8
RECOVERY_ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'


def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode('ascii')


def code_at(secret, step):
    key = base64.b32decode(secret, casefold=True)
    digest = hmac.new(key, int(step).to_bytes(8, 'big'), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = int.from_bytes(digest[offset:offset + 4], 'big') & 0x7FFFFFFF
    return str(number % 10 ** DIGITS).zfill(DIGITS)


def current_step(now=None):
    return int((time.time() if now is None else now) // PERIOD)


def matching_step(secret, code, now=None):
    code = ''.join(char for char in str(code or '') if not char.isspace())
    if len(code) != DIGITS or not code.isascii() or not code.isdigit():
        return None
    middle = current_step(now)
    found = None
    for step in range(middle - WINDOW, middle + WINDOW + 1):
        if hmac.compare_digest(code_at(secret, step), code):
            found = step
    return found


def address(secret, username):
    label = quote(f'{ISSUER}:{username}', safe=':')
    return f'otpauth://totp/{label}?' + urlencode({'secret': secret, 'issuer': ISSUER}, quote_via=quote)


def _plain(code):
    return ''.join(char for char in str(code or '').lower() if char.isalnum())


def _hashed(code, profile):
    return hashlib.sha256(f'{profile.user_id}:{_plain(code)}'.encode('utf-8')).hexdigest()


def new_recovery_codes():
    def part():
        return ''.join(secrets.choice(RECOVERY_ALPHABET) for _ in range(5))
    return [f'{part()}-{part()}' for _ in range(RECOVERY_COUNT)]


def enabled(profile):
    return bool(profile is not None and profile.totp_secret)


def required(profile):
    from eeg_api.permissions import active_roles
    return any(role.require_two_factor for role in active_roles(profile))


def must_set_up(profile, session=None):
    if profile is None or enabled(profile) or not required(profile):
        return False
    return not (session is not None and session.get('sso_second_factor'))


def switch_on(profile, secret, step):
    codes = new_recovery_codes()
    profile.totp_secret, profile.totp_last_step, profile.totp_since = secret, step, timezone.now()
    profile.recovery_codes = [_hashed(code, profile) for code in codes]
    profile.save(update_fields=['totp_secret', 'totp_last_step', 'totp_since', 'recovery_codes'])
    return codes


def renew_recovery_codes(profile):
    codes = new_recovery_codes()
    profile.recovery_codes = [_hashed(code, profile) for code in codes]
    profile.save(update_fields=['recovery_codes'])
    return codes


def switch_off(profile):
    profile.totp_secret, profile.totp_last_step, profile.totp_since, profile.recovery_codes = '', 0, None, []
    profile.save(update_fields=['totp_secret', 'totp_last_step', 'totp_since', 'recovery_codes'])


def use_code(profile, code, now=None):
    if not enabled(profile):
        return None
    step = matching_step(profile.totp_secret, code, now)
    if step is not None:
        fresh = UserProfile.objects.filter(pk=profile.pk, totp_secret=profile.totp_secret, totp_last_step__lt=step)
        if fresh.update(totp_last_step=step):
            profile.totp_last_step = step
            return 'code'
        return None
    if len(_plain(code)) != 10:
        return None
    wanted, before = _hashed(code, profile), list(profile.recovery_codes or [])
    if wanted not in before:
        return None
    left = [item for item in before if item != wanted]
    from django.db import transaction
    with transaction.atomic():
        locked = UserProfile.objects.select_for_update().get(pk=profile.pk)
        if wanted not in (locked.recovery_codes or []):
            return None
        locked.recovery_codes = [item for item in locked.recovery_codes if item != wanted]
        locked.save(update_fields=['recovery_codes'])
    profile.recovery_codes = left
    return 'recovery'


def state(profile, session=None):
    return {'enabled': enabled(profile), 'required': required(profile), 'since': profile.totp_since,
            'recovery_left': len(profile.recovery_codes or []), 'must_set_up': must_set_up(profile, session)}
