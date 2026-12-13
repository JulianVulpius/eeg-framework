from django.apps import AppConfig


class EegApiConfig(AppConfig):
    name = 'eeg_api'

    def ready(self):
        from . import signals  # noqa: F401
