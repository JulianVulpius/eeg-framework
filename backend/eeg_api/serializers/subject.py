from django.utils import timezone
from rest_framework import serializers

from eeg_api.models.subject import SubjectProfile, SubjectProfileInfo
from eeg_api.permissions import user_can
from eeg_api.same_text import fold, is_taken

PERSONAL_FIELDS = ('firstname', 'lastname', 'birthday')


class SubjectProfileSerializer(serializers.ModelSerializer):
    account = serializers.SerializerMethodField()
    personal_hidden = serializers.SerializerMethodField()

    class Meta:
        model = SubjectProfile
        fields = '__all__'
        read_only_fields = ['user', 'created_by', 'changed_by']

    def _can(self, level):
        request = self.context.get('request')
        if request is None:
            return True
        return user_can(request.user, 'personal_data', level)

    def get_account(self, obj):
        user = obj.user
        if user is None:
            return None
        account = {'id': user.id, 'username': user.username, 'is_active': user.is_active,
                   'last_login': user.last_login, 'has_email': bool(user.email)}
        if self._can('view'):
            account['email'] = user.email
        return account

    def get_personal_hidden(self, obj):
        return not self._can('view')

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self._can('view'):
            for field in PERSONAL_FIELDS:
                data[field] = None
        return data

    def validate_identifier(self, value):
        is_new = self.instance is None or fold(value) != fold(self.instance.identifier)
        if is_new and is_taken(SubjectProfile, 'identifier', value):
            raise serializers.ValidationError("This identifier is already taken.")
        return value

    def validate_birthday(self, value):
        if value is not None and value > timezone.localdate():
            raise serializers.ValidationError("The date of birth lies in the future.")
        return value

    def validate(self, attrs):
        if not self._can('edit'):
            for field in PERSONAL_FIELDS:
                attrs.pop(field, None)
        return attrs


class SubjectProfileInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectProfileInfo
        fields = '__all__'
