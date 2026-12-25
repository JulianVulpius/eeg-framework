from django.db import models
from rest_framework import serializers

from eeg_api.services.accounts.accounts import display_name


class CreatorField(serializers.Field):

    def __init__(self, **kwargs):
        kwargs.setdefault('source', 'created_by')
        kwargs['read_only'] = True
        super().__init__(**kwargs)

    def to_representation(self, value):
        return display_name(value) or None


AUDIT_FIELDS = ['created_by', 'changed_by', 'created_at', 'changed_at']


def _plausible(value):
    if value is not None and not 1900 <= value.year <= 2199:
        raise serializers.ValidationError('The year must lie between 1900 and 2199.')
    return value


class PlausibleDateField(serializers.DateField):

    def to_internal_value(self, value):
        return _plausible(super().to_internal_value(value))


class PlausibleDateTimeField(serializers.DateTimeField):

    def enforce_timezone(self, value):
        return super().enforce_timezone(_plausible(value))


def use_plausible_dates():
    serializers.ModelSerializer.serializer_field_mapping.update({
        models.DateField: PlausibleDateField, models.DateTimeField: PlausibleDateTimeField})
