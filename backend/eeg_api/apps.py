from django.apps import AppConfig


class EegApiConfig(AppConfig):
    name = 'eeg_api'

    def ready(self):
        from . import server_guard, signals  # noqa: F401
        server_guard.connect(self)
