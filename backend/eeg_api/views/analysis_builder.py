import json

from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import AnalysisAddon, AnalysisRecipe
from eeg_api.permissions import user_can
from eeg_api.services.addons import AddonError
from eeg_api.services.analysis_addons import check_analysis_addon
from eeg_api.services.analysis_table import answers_table
from eeg_api.services.export import filter_sessions
from eeg_api.views.analysis import _event, _missing_event
from eeg_api.views.base import AtomicModelViewSet

STEP_TYPES = ('source', 'filter', 'columns', 'compute', 'reshape', 'summarize', 'join', 'sort', 'chart', 'test', 'addon')
MAX_STEPS = 40
MAX_JSON = 2_000_000


def _name_of(user):
    if user is None:
        return ''
    return user.get_full_name() or user.get_username()


class AnalysisRecipeSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True, default='')
    created_by_name = serializers.SerializerMethodField()
    mine = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisRecipe
        fields = ['id', 'name', 'description', 'event', 'event_name', 'steps', 'created_by', 'created_by_name',
                  'created_at', 'changed_at', 'mine']
        read_only_fields = ['created_by', 'created_at', 'changed_at']

    def get_created_by_name(self, obj):
        return _name_of(obj.created_by)

    def get_mine(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        return bool(user and (obj.created_by_id == user.id or user_can(user, 'analyses', 'delete')))

    def validate_name(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('A name is required.')
        return value

    def validate_steps(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('The steps must be a list.')
        if len(value) > MAX_STEPS:
            raise serializers.ValidationError(f'At most {MAX_STEPS} building blocks.')
        if len(json.dumps(value)) > MAX_JSON:
            raise serializers.ValidationError('The analysis is too large.')
        for index, step in enumerate(value):
            if not isinstance(step, dict) or step.get('type') not in STEP_TYPES:
                raise serializers.ValidationError(f'Building block {index + 1}: unknown type.')
            if (step['type'] == 'source') != (index == 0):
                raise serializers.ValidationError('The data source comes first, and only once.')
        return value


class OwnWorkMixin:
    permission_area = 'analyses'
    own_work_endpoint = True

    def _check_author(self, entry):
        user = self.request.user
        if entry.created_by_id != user.id and not user_can(user, self.permission_area, 'delete'):
            exc = PermissionDenied('Only the author changes or deletes this - make a copy instead.')
            exc.error_code = 'OWN_RECIPES_ONLY'
            raise exc


class AnalysisRecipeViewSet(OwnWorkMixin, AtomicModelViewSet):
    serializer_class = AnalysisRecipeSerializer
    queryset = AnalysisRecipe.objects.select_related('event', 'created_by').all()

    def perform_update(self, serializer):
        self._check_author(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_author(instance)
        super().perform_destroy(instance)


class AnalysisAddonSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    mine = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisAddon
        fields = ['id', 'name', 'description', 'kind', 'html', 'checksum', 'manifest', 'created_by_name', 'mine',
                  'created_at', 'changed_at', 'notes']
        read_only_fields = ['name', 'description', 'kind', 'checksum', 'manifest', 'created_at', 'changed_at']

    def get_created_by_name(self, obj):
        return _name_of(obj.created_by)

    def get_mine(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        return bool(user and (obj.created_by_id == user.id or user_can(user, 'analyses', 'delete')))

    def get_notes(self, obj):
        return getattr(obj, '_notes', [])

    def validate_html(self, value):
        try:
            self._checked = check_analysis_addon(value)
        except AddonError as exc:
            raise serializers.ValidationError(str(exc), code=exc.code)
        return self._checked['code']

    def _fill(self, validated_data):
        checked = getattr(self, '_checked', None)
        if checked:
            manifest = checked['manifest']
            validated_data.update({'name': manifest['name'], 'description': manifest['description'],
                                   'kind': manifest['kind'], 'manifest': manifest, 'checksum': checked['checksum']})
        return checked

    def create(self, validated_data):
        checked = self._fill(validated_data)
        instance = super().create(validated_data)
        instance._notes = checked['notes'] if checked else []
        return instance

    def update(self, instance, validated_data):
        checked = self._fill(validated_data)
        instance = super().update(instance, validated_data)
        instance._notes = checked['notes'] if checked else []
        return instance


class AnalysisAddonViewSet(OwnWorkMixin, AtomicModelViewSet):
    permission_area = 'analyses'
    serializer_class = AnalysisAddonSerializer
    queryset = AnalysisAddon.objects.select_related('created_by').all()

    def perform_update(self, serializer):
        self._check_author(serializer.instance)
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        self._check_author(instance)
        super().perform_destroy(instance)


class AnalysisTableView(APIView):
    permission_area = 'reports'

    def get(self, request):
        if _event(request.query_params) is None:
            return _missing_event()
        data = answers_table(filter_sessions(request.query_params))
        return Response(data, status=status.HTTP_200_OK)
