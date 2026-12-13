from rest_framework import serializers

from eeg_api.models import LabGuide
from eeg_api.permissions import user_can
from eeg_api.views.base import AtomicModelViewSet

MAX_TEXT = 100_000
MAX_GUIDES = 200


def _name_of(user):
    if user is None:
        return ''
    return user.get_full_name() or user.get_username()


class LabGuideSerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = LabGuide
        fields = ['id', 'title', 'summary', 'text', 'published', 'changed_by_name', 'created_at', 'changed_at']
        read_only_fields = ['created_at', 'changed_at']

    def get_changed_by_name(self, obj):
        return _name_of(obj.changed_by or obj.created_by)

    def validate_title(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError('A title is required.')
        return value

    def validate_summary(self, value):
        return (value or '').strip()

    def validate_text(self, value):
        value = (value or '').replace('\r\n', '\n').replace('\x00', '')
        if not value.strip():
            raise serializers.ValidationError('The guide has no text yet.')
        if len(value) > MAX_TEXT:
            raise serializers.ValidationError(f'The guide is too long: at most {MAX_TEXT} characters.', code='too_long')
        return value

    def validate(self, attrs):
        if self.instance is None and LabGuide.objects.count() >= MAX_GUIDES:
            raise serializers.ValidationError(f'At most {MAX_GUIDES} guides.')
        return attrs


class LabGuideViewSet(AtomicModelViewSet):
    serializer_class = LabGuideSerializer

    def get_queryset(self):
        guides = LabGuide.objects.select_related('created_by', 'changed_by').all()
        if not user_can(self.request.user, 'guides', 'edit'):
            guides = guides.filter(published=True)
        return guides
