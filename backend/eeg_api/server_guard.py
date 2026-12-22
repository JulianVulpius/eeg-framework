from django.conf import settings
from django.core.management.base import CommandError
from django.db.models.signals import post_migrate, pre_migrate


def check_before(sender, using, **kwargs):
    if using != 'default' or not settings.EEG_SERVER:
        return
    from eeg_api.management.commands.server_check import explain
    from eeg_api.services import server_link
    try:
        server_link.guard()
    except server_link.ServerError as exc:
        raise CommandError('\n'.join(explain(exc)))


def note_after(sender, using, **kwargs):
    if using != 'default' or not settings.EEG_SERVER:
        return
    from eeg_api.services import server_link
    if server_link.version_state(settings.EEG_VERSION, server_link.stored_version()) in ('new', 'update'):
        server_link.store_version(settings.EEG_VERSION)


def connect(app_config):
    pre_migrate.connect(check_before, sender=app_config, dispatch_uid='eeg_server_guard_before')
    post_migrate.connect(note_after, sender=app_config, dispatch_uid='eeg_server_guard_after')
