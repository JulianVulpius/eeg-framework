import re

from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api import network, preferences
from eeg_api.models import SystemSettings
from eeg_api.models.system_settings import OPTIONAL_MODULES
from eeg_api.password_policy import LIMITS
from eeg_api.permissions import forbidden, user_can
from eeg_api.services import retention
from eeg_api.services.accounts import display_name
from eeg_api.services.audit_log import log_action
from eeg_api.services.invitations import bases as invitation_bases

MAX_NETWORKS = 20
RANGES = {
    'idle_logout_minutes': (5, 480),
    'max_failed_logins': (3, 20),
    'lock_minutes': (1, 1440),
    'auto_backup_days': (1, 30),
    'auto_backup_keep': (1, 100),
    **LIMITS,
}


class SystemSettingsSerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SystemSettings
        fields = ['categories_required', 'idle_logout_minutes', 'max_failed_logins', 'lock_minutes',
                  'audit_retention_days', 'mail_retention_days', 'auto_backup', 'auto_backup_days', 'auto_backup_keep',
                  'auto_backup_media', 'password_min_length', 'password_require_digit', 'password_require_mixed_case',
                  'password_require_special', 'username_min_length', 'display_defaults', 'bands_from_masterdata',
                  'hidden_modules', 'lab_networks', 'participant_entrance', 'invitation_address', 'last_cleanup_at',
                  'changed_at', 'changed_by_name']
        read_only_fields = ['last_cleanup_at', 'changed_at', 'changed_by_name']

    def get_changed_by_name(self, obj):
        return display_name(obj.changed_by) if obj.changed_by_id else ''

    def validate(self, attrs):
        errors = {field: [f'Allowed: {low}-{high}.'] for field, (low, high) in RANGES.items()
                  if field in attrs and not low <= attrs[field] <= high}
        for field, clean in CLEANERS.items():
            if field in attrs:
                try:
                    attrs[field] = clean(attrs[field])
                except _Invalid as exc:
                    errors[field] = exc.args[0]
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class _Invalid(Exception):
    pass


def _retention_days(value):
    if value and not retention.MIN_DAYS <= value <= retention.MAX_DAYS:
        raise _Invalid([f'0 (keep for ever) or {retention.MIN_DAYS}-{retention.MAX_DAYS} days.'])
    return value


def _hidden_modules(value):
    if not isinstance(value, list) or any(module not in OPTIONAL_MODULES for module in value):
        raise _Invalid([f"A list of: {', '.join(OPTIONAL_MODULES)}."])
    return [module for module in OPTIONAL_MODULES if module in value]


def _lab_networks(value):
    networks = [network.parse_network(text) for text in value] if isinstance(value, list) else [None]
    if len(networks) > MAX_NETWORKS or None in networks:
        raise _Invalid(['Write networks like 192.168.1.0/24.'])
    return [str(entry) for entry in networks]


def _invitation_address(value):
    address = (value or '').strip().rstrip('/')
    if address and not re.fullmatch(r'https?://[A-Za-z0-9.\-\[\]:]+', address):
        raise _Invalid(['Write an address like http://192.168.1.10:8002.'])
    return address


def _display_defaults(value):
    cleaned, problems = preferences.cleaned_standard(value)
    if problems:
        raise _Invalid(problems)
    return cleaned


CLEANERS = {
    'audit_retention_days': _retention_days, 'mail_retention_days': _retention_days, 'hidden_modules': _hidden_modules,
    'lab_networks': _lab_networks, 'invitation_address': _invitation_address, 'display_defaults': _display_defaults,
}


def backup_state():
    from datetime import datetime, timezone as dt_timezone
    from eeg_api.management.commands.backup_data import backup_folder, free_space, list_backups

    def describe(entry):
        if not entry:
            return None
        return {'name': entry['name'], 'size': entry['size'], 'auto': entry['auto'],
                'created_at': datetime.fromtimestamp(entry['mtime'], tz=dt_timezone.utc).isoformat()}
    folder = backup_folder()
    entries = list_backups(folder)
    autos = [e for e in entries if e['auto']]
    return {'folder': str(folder), 'count': len(entries), 'auto_count': len(autos),
            'last': describe(entries[0] if entries else None), 'last_auto': describe(autos[0] if autos else None),
            'total_size': sum(e['size'] for e in entries), 'free_space': free_space(folder)}


def installation_state():
    from django.conf import settings
    chosen = settings.DATABASES['default']
    database = f"PostgreSQL: {chosen['NAME']} ({chosen['HOST']}:{chosen['PORT']})" if settings.EEG_SERVER else chosen.get('NAME')
    return {'version': settings.EEG_VERSION, 'installed': settings.EEG_INSTALLED,
            'program_folder': str(settings.BASE_DIR.parent),
            'data_folder': str(settings.DATA_DIR) if settings.DATA_DIR else '',
            'database': str(database) if database else ''}


def entrance_state(request):
    from django.conf import settings
    return {'port': settings.EEG_PARTICIPANT_PORT, 'open': settings.EEG_PARTICIPANT_OPEN, 'lan': settings.EEG_LAN,
            'address_used': (invitation_bases() or [''])[0], 'suggested': network.suggested_networks(),
            'place': network.place_of(request),
            'address': str(network.client_address(request) or '')}


def _payload(system, request):
    return {**SystemSettingsSerializer(system).data, 'retention': retention.preview(system), 'backups': backup_state(),
            'installation': installation_state(), 'access': entrance_state(request)}


class SystemSettingsView(APIView):
    permission_any_areas = ['settings', 'areas']

    def get(self, request):
        return Response(_payload(SystemSettings.load(), request))

    def put(self, request):
        system = SystemSettings.load()
        before = SystemSettingsSerializer(system).data
        serializer = SystemSettingsSerializer(system, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            if before.get(field) == SystemSettingsSerializer().fields[field].to_representation(value):
                continue
            area = 'areas' if field == 'hidden_modules' else 'settings'
            if not user_can(request.user, area, 'edit'):
                raise forbidden('PERMISSION_DENIED', f'Missing right: {area} (edit).')
        system = serializer.save(changed_by=request.user)
        after = SystemSettingsSerializer(system).data
        changes = {k: [before[k], after[k]] for k in SystemSettingsSerializer.Meta.fields
                   if k not in SystemSettingsSerializer.Meta.read_only_fields and before[k] != after[k]}
        if changes:
            log_action(request, 'settings_changed', label='System settings', details=changes)
        return Response(_payload(system, request))

    patch = put


class RetentionView(APIView):
    permission_area = 'settings'

    def get(self, request):
        return Response(retention.preview())

    def post(self, request):
        result = retention.apply(request)
        return Response({'result': result, 'retention': retention.preview()})
