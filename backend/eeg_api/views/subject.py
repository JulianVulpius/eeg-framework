from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from eeg_api.models.subject import SubjectProfile, SubjectProfileInfo
from eeg_api.password_policy import username_problems
from eeg_api.permissions import forbidden, is_admin, require_reach, user_can, visible_subjects
from eeg_api.query_params import body_id, body_text, filter_by_ids
from eeg_api.serializers.subject import SubjectProfileInfoSerializer, SubjectProfileSerializer
from eeg_api.services.accounts.accounts import generate_password, get_profile
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.accounts.notifications import entry_summary, notify
from eeg_api.views.base import AtomicModelViewSet

User = get_user_model()


class SubjectProfileViewSet(AtomicModelViewSet):
    queryset = SubjectProfile.objects.all().select_related('user').order_by('id')

    def get_queryset(self):
        return visible_subjects(super().get_queryset(), self.request.user)
    serializer_class = SubjectProfileSerializer

    @staticmethod
    def _own_account(subject):
        user = subject.user
        if user is None or user.is_superuser or get_profile(user).roles.exists() or user.event_roles.exists():
            return None
        return user

    def get_also_deleted(self, instance):
        user = self._own_account(instance)
        return [(User, [user])] if user is not None else []

    def perform_destroy(self, instance):
        user = self._own_account(instance)
        super().perform_destroy(instance)
        if user is None or user.pk == self.request.user.pk:
            return
        try:
            with transaction.atomic():
                user.delete()
        except ProtectedError:
            User.objects.filter(pk=user.pk).update(is_active=False, email='', first_name='', last_name='')

    def _require_user_management(self):
        if not user_can(self.request.user, 'users', 'edit'):
            raise forbidden('PERMISSION_DENIED', 'Linking login accounts needs the right "users: edit".')

    @staticmethod
    def _email_of(data):
        email = body_text(data, 'email').strip()
        if email:
            try:
                validate_email(email)
            except DjangoValidationError:
                raise ValidationError({'email': ['Enter a valid e-mail address.']})
        return email

    @staticmethod
    def _account_to_link(request):
        user = get_object_or_404(User, pk=body_id(request.data, 'user', required=True))
        if SubjectProfile.objects.filter(user=user).exists():
            raise ValidationError({'user': ['This account is already linked to another subject.']})
        if is_admin(user):
            raise ValidationError({'user': ['An administrator account cannot be a subject account.']})
        require_reach(request.user, user)
        return user

    @staticmethod
    def _new_account(username, password):
        if not username:
            raise ValidationError({'username': ['Required.']})
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError({'username': ['This user name is already taken.']})
        if username_problems(username):
            raise ValidationError({'username': username_problems(username)})
        user = User.objects.create_user(username=username, password=password)
        profile = get_profile(user)
        profile.must_change_password = True
        profile.save(update_fields=['must_change_password'])
        return user

    @action(detail=True, methods=['post'], url_path='account')
    def account(self, request, pk=None):
        subject = self.get_object()
        self._require_user_management()
        if subject.user_id:
            raise ValidationError({'detail': 'This subject already has an account.'})
        mode = request.data.get('mode') or 'new'
        email = self._email_of(request.data)
        if mode not in ('new', 'link'):
            raise ValidationError({'mode': ["Expected 'new' or 'link'."]})
        password = generate_password() if mode == 'new' else None
        with transaction.atomic():
            if mode == 'link':
                user = self._account_to_link(request)
            else:
                user = self._new_account((body_text(request.data, 'username') or subject.identifier).strip(), password)
            if email:
                user.email = email[:254]
                user.save(update_fields=['email'])
            subject.user = user
            subject.save(update_fields=['user', 'changed_by', 'changed_at'])
        action_name = 'subject_account_created' if mode == 'new' else 'subject_account_linked'
        log_action(request, action_name, target=subject, details={'account': user.username})
        data = {'subject': self.get_serializer(subject).data}
        if password:
            data['initial_password'] = password
        if str(request.data.get('notify', '')).lower() in ('1', 'true', 'yes'):
            data['mail'] = entry_summary(notify(user, 'account_created', {'is_subject': True}, request=request))
        return Response(data)

    @action(detail=True, methods=['post'], url_path='account/unlink')
    def account_unlink(self, request, pk=None):
        subject = self.get_object()
        self._require_user_management()
        user = subject.user
        if user is None:
            raise ValidationError({'detail': 'This subject has no account.'})
        require_reach(request.user, user)
        deactivate = str(request.data.get('deactivate', '')).lower() in ('1', 'true', 'yes')
        with transaction.atomic():
            subject.user = None
            subject.save(update_fields=['user', 'changed_by', 'changed_at'])
            if deactivate and user.pk != request.user.pk:
                user.is_active = False
                user.save(update_fields=['is_active'])
        log_action(request, 'subject_account_unlinked', target=subject,
                   details={'account': user.username, 'deactivated': deactivate})
        return Response({'subject': self.get_serializer(subject).data})


class SubjectProfileInfoViewSet(AtomicModelViewSet):
    serializer_class = SubjectProfileInfoSerializer

    def get_queryset(self):
        queryset = visible_subjects(SubjectProfileInfo.objects.all().order_by('created_at'), self.request.user,
                                    prefix='subject__')
        return filter_by_ids(queryset, self.request.query_params, {'subject': 'subject_id'})
