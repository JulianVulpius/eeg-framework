import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from eeg_api.services.accounts import two_factor
from eeg_api.services.accounts.accounts import admin_role, get_profile


class Command(BaseCommand):
    help = 'Create an administrator or reset an account to administrator with a new password.'

    def add_arguments(self, parser):
        parser.add_argument('--username', help='User name (asked if missing).')

    def handle(self, *args, **options):
        User = get_user_model()
        username = (options.get('username') or input('User name: ')).strip()
        if not username:
            raise CommandError('A user name is required.')
        user = User.objects.filter(username=username).first()
        for _attempt in range(3):
            password = getpass.getpass('Password: ')
            if password != getpass.getpass('Password (again): '):
                self.stderr.write('The passwords do not match.')
                continue
            try:
                validate_password(password, user or User(username=username))
            except ValidationError as exc:
                self.stderr.write(' '.join(exc.messages))
                continue
            break
        else:
            raise CommandError('No valid password entered.')

        if user is None:
            user = User.objects.create_user(username=username, password=password)
            action = 'created'
        else:
            user.set_password(password)
            user.is_active = True
            user.save(update_fields=['password', 'is_active'])
            action = 'updated'
        profile = get_profile(user)
        profile.roles.add(admin_role())
        profile.must_change_password = False
        profile.failed_logins = 0
        profile.locked_until = None
        profile.save(update_fields=['must_change_password', 'failed_logins', 'locked_until'])
        two_factor.switch_off(profile)
        self.stdout.write(self.style.SUCCESS(f"Administrator '{username}' {action}."))
