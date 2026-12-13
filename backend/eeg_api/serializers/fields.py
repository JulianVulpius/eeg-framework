from rest_framework import serializers

from eeg_api.services.accounts import display_name


class CreatorField(serializers.Field):

    def __init__(self, **kwargs):
        kwargs.setdefault('source', 'created_by')
        kwargs['read_only'] = True
        super().__init__(**kwargs)

    def to_representation(self, value):
        return display_name(value) or None


AUDIT_FIELDS = ['created_by', 'changed_by', 'created_at', 'changed_at']
