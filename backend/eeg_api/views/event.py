from django.db import transaction
from django.db.models import Count, IntegerField, Max, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from eeg_api.models import (
    Event, EventDeviceModel, EventGallery, EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice, EventRole,
    EventStaffAssignment, EventSubjectAssignment, MetaDataGroupInstance, Session,
)
from eeg_api.permissions import (
    can_in_scope, events_where, forbidden, practice_filter, require_field_rights, require_own_row, user_can,
    visible_assignments, visible_studies,
)
from eeg_api.query_params import body_id, body_text, filter_by_ids, parse_id
from eeg_api.serializers.event import (
    EventDeviceModelSerializer, EventGallerySerializer, EventGroupPageGroupDeviceSerializer, EventGroupSerializer,
    EventRoleSerializer, EventSerializer, EventStaffAssignmentSerializer, EventSubjectAssignmentSerializer,
)
from eeg_api.services.accounts.audit_log import log_action, target_label
from eeg_api.services.forms.answer_values import clone_metadata_group_instance
from eeg_api.services.studies import my_studies
from eeg_api.services.studies.copies import copy_event
from eeg_api.services.studies.roadmap import roadmap
from eeg_api.views.base import AtomicModelViewSet


EVENT_FIELD_TABS = {
    'logo': 'studies.media', 'poster': 'studies.media', 'show_poster_in_runner': 'studies.media',
    'page_groups': 'studies.flow', 'devices': 'studies.devices',
}


def _scoped(queryset, user, area, event_path, group_path=None):
    where = events_where(user, area, 'view')
    if where is None:
        return queryset
    events, groups = where
    query = Q(**{f'{event_path}__in': events})
    if group_path is not None:
        query |= Q(**{f'{group_path}__in': groups})
    return queryset.filter(query)


class EventViewSet(AtomicModelViewSet):
    queryset = Event.objects.select_related('created_by').order_by('-created_at')
    serializer_class = EventSerializer

    def get_queryset(self):
        return practice_filter(visible_studies(super().get_queryset(), self.request.user), self.request.user)

    def perform_update(self, serializer):
        event = serializer.instance
        require_field_rights(self.request.user, event, serializer.validated_data, EVENT_FIELD_TABS,
                             'studies.general', (event.pk, None), current={
                                 'page_groups': lambda e: list(e.page_groups.values_list('id', flat=True)),
                                 'devices': lambda e: list(EventDeviceModel.objects.filter(event=e)
                                                           .values_list('device_model_id', flat=True)),
                             })
        super().perform_update(serializer)

    @action(detail=False, methods=['get'])
    def mine(self, request):
        return Response(my_studies.overview(self.get_queryset(), request.user))

    @action(detail=True, methods=['get'])
    def roadmap(self, request, pk=None):
        return Response(roadmap(self.get_object()))

    @action(detail=True, methods=['post'])
    def copy(self, request, pk=None):
        event = self.get_object()
        if not user_can(request.user, 'studies', 'edit'):
            raise PermissionDenied('Copying a study creates a new study: the right "studies: edit" is needed.')
        if event.is_practice:
            raise ValidationError({'detail': 'The practice study of the tours cannot be copied.',
                                   'error_code': 'PRACTICE_STUDY'})
        name = body_text(request.data, 'name').strip()
        if len(name) > Event._meta.get_field('name').max_length:
            raise ValidationError({'name': 'The name is too long (at most 150 characters).'})
        if name and Event.objects.filter(name__iexact=name).exists():
            raise ValidationError({'name': 'A study with this name already exists.', 'error_code': 'NAME_EXISTS'})
        copy, counts = copy_event(event, name=name)
        log_action(request, 'study_copied', target=copy, details={'from': event.name, **counts})
        data = self.get_serializer(copy).data
        data['copied'] = counts
        return Response(data, status=status.HTTP_201_CREATED)


class EventGalleryViewSet(AtomicModelViewSet):
    serializer_class = EventGallerySerializer

    def get_queryset(self):
        queryset = visible_studies(EventGallery.objects.order_by('display_order', 'id'), self.request.user, 'event')
        return filter_by_ids(queryset, self.request.query_params, {'event': 'event_id'})

    def perform_create(self, serializer):
        if 'display_order' in self.request.data:
            serializer.save()
            return
        event = serializer.validated_data['event']
        last = EventGallery.objects.filter(event=event).aggregate(last=Max('display_order'))['last']
        serializer.save(display_order=(last or 0) + 1)

    @action(detail=False, methods=['post'])
    def reorder(self, request):
        event_id = body_id(request.data, 'event')
        order = request.data.get('order')
        if not event_id or not isinstance(order, list):
            raise ValidationError({'detail': "Send 'event' and 'order' (list of gallery ids)."})
        order = [parse_id(pk) for pk in order]
        if any(pk is None for pk in order):
            raise ValidationError({'order': 'Expected a list of ids.'})
        entries = {entry.pk: entry for entry in EventGallery.objects.filter(event_id=event_id)}
        if sorted(order) != sorted(entries):
            raise ValidationError({'order': 'The list must contain every file of this gallery exactly once.'})
        with transaction.atomic():
            for position, pk in enumerate(order, start=1):
                entry = entries[pk]
                if entry.display_order != position:
                    entry.display_order = position
                    entry.save(update_fields=['display_order'])
        queryset = self.get_queryset().filter(event_id=event_id)
        return Response(self.get_serializer(queryset, many=True).data)


class EventRoleViewSet(AtomicModelViewSet):
    serializer_class = EventRoleSerializer

    def get_queryset(self):
        queryset = _scoped(EventRole.objects.all().order_by('name'), self.request.user, 'studies.roles', 'event_id')
        return filter_by_ids(queryset, self.request.query_params, {'event': 'event_id'})

    def perform_create(self, serializer):
        super().perform_create(serializer)
        role = serializer.instance
        log_action(self.request, 'role_created', target=role, details={'permissions': role.permissions})

    def perform_update(self, serializer):
        before = serializer.instance.permissions
        super().perform_update(serializer)
        role = serializer.instance
        if role.permissions != before:
            log_action(self.request, 'role_changed', target=role, details={'before': before, 'after': role.permissions})


class EventGroupViewSet(AtomicModelViewSet):
    serializer_class = EventGroupSerializer

    def get_queryset(self):
        queryset = visible_studies(EventGroup.objects.order_by('name'), self.request.user, 'event')
        return filter_by_ids(queryset, self.request.query_params, {'event': 'event_id'})

    def _phase_ids(self, group):
        return list(EventGroupPageGroup.objects.filter(event_group=group).order_by('order', 'id')
                    .values_list('page_group_id', flat=True))

    def perform_create(self, serializer):
        event = serializer.validated_data.get('event')
        if serializer.validated_data.get('page_groups') and event is not None and \
                not can_in_scope(self.request.user, 'studies.phases', 'edit', (event.pk, None)):
            raise forbidden('PERMISSION_DENIED', 'Missing right: studies.phases (edit) in this study.')
        super().perform_create(serializer)

    def perform_update(self, serializer):
        group = serializer.instance
        scope = (group.event_id, group.pk)
        data = serializer.validated_data
        if 'page_groups' in data and [phase.pk for phase in data['page_groups']] != self._phase_ids(group) and \
                not can_in_scope(self.request.user, 'studies.phases', 'edit', scope):
            raise forbidden('PERMISSION_DENIED', 'Missing right: studies.phases (edit) in this study.')
        rest = {key: value for key, value in data.items() if key != 'page_groups'}
        if any(getattr(group, key, None) != value for key, value in rest.items()) and \
                not can_in_scope(self.request.user, 'studies.groups', 'edit', scope):
            raise forbidden('PERMISSION_DENIED', 'Missing right: studies.groups (edit) in this study.')
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        member_ids = list(instance.subjects.values_list('subject_id', flat=True))
        in_other_groups = set(
            EventSubjectAssignment.objects
            .filter(event_id=instance.event_id, subject_id__in=member_ids, group__isnull=False)
            .exclude(group=instance)
            .values_list('subject_id', flat=True)
        )
        already_in_pool = set(
            EventSubjectAssignment.objects
            .filter(event_id=instance.event_id, subject_id__in=member_ids, group__isnull=True)
            .values_list('subject_id', flat=True)
        )
        label, pk = target_label(instance), instance.pk
        instance.delete()
        log_action(self.request, 'deleted', label=label, target_type='EventGroup', target_id=pk)
        EventSubjectAssignment.objects.bulk_create([
            EventSubjectAssignment(event_id=instance.event_id, subject_id=subject_id, group=None)
            for subject_id in set(member_ids) - in_other_groups - already_in_pool
        ])


class EventSubjectAssignmentViewSet(AtomicModelViewSet):
    serializer_class = EventSubjectAssignmentSerializer

    def get_queryset(self):
        sessions_in_group = (
            Session.objects.filter(subject=OuterRef('subject'), phase__event_group=OuterRef('group'))
            .order_by().values('subject').annotate(n=Count('id')).values('n')
        )
        queryset = visible_assignments(EventSubjectAssignment.objects.annotate(
            session_count=Coalesce(Subquery(sessions_in_group, output_field=IntegerField()), Value(0))
        ).order_by('id'), self.request.user)
        return filter_by_ids(queryset, self.request.query_params, {
            'event': 'event_id', 'subject': 'subject_id', 'group': 'group_id'
        })

    def _validate_and_normalize(self, serializer, instance=None):
        data = serializer.validated_data
        if 'subject' in data:
            require_own_row(self.request.user, data['subject'], 'view')
        event = data.get('event', instance.event if instance else None)
        subject = data.get('subject', instance.subject if instance else None)
        group = data.get('group', instance.group if instance else None)

        if group is not None and group.event_id != event.id:
            raise ValidationError({"group": "This group belongs to a different study."})

        others = EventSubjectAssignment.objects.filter(event=event, subject=subject)
        if instance is not None:
            others = others.exclude(pk=instance.pk)

        if group is None:
            if others.exists():
                raise ValidationError({"group": "The subject is already in this study."})
        else:
            if others.filter(group=group).exists():
                raise ValidationError({"group": "The subject is already in this group."})
            others.filter(group__isnull=True).delete()

    def perform_create(self, serializer):
        self._validate_and_normalize(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._validate_and_normalize(serializer, instance=serializer.instance)
        serializer.save()


class EventStaffAssignmentViewSet(AtomicModelViewSet):
    serializer_class = EventStaffAssignmentSerializer

    def get_queryset(self):
        queryset = _scoped(EventStaffAssignment.objects.select_related('user', 'role').order_by('id'),
                           self.request.user, 'studies.staff', 'role__event_id', 'event_group_id')
        return filter_by_ids(queryset, self.request.query_params, {'event': 'role__event_id'})

    def perform_create(self, serializer):
        super().perform_create(serializer)
        self._log_rights(serializer.instance)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        self._log_rights(serializer.instance)

    def _log_rights(self, assignment):
        group, until = assignment.event_group, assignment.valid_until
        log_action(self.request, 'user_changed', target=assignment.user, details={
            'study': assignment.role.event.name, 'roles': [assignment.role.name], **({'group': group.name} if group else {}),
            **({'valid_until': until.isoformat()} if until else {})})


class EventDeviceModelViewSet(AtomicModelViewSet):
    serializer_class = EventDeviceModelSerializer

    def get_queryset(self):
        queryset = visible_studies(EventDeviceModel.objects.all(), self.request.user, 'event')
        return filter_by_ids(queryset, self.request.query_params, {'event': 'event_id'})


class EventGroupPageGroupDeviceViewSet(AtomicModelViewSet):
    serializer_class = EventGroupPageGroupDeviceSerializer

    FILTERS = {
        'phase': 'phase_id',
        'phase__event_group': 'phase__event_group_id',
        'phase__page_group': 'phase__page_group_id',
        'phase__event_group__event': 'phase__event_group__event_id',
    }

    def get_queryset(self):
        queryset = visible_studies(EventGroupPageGroupDevice.objects.select_related(
            'phase', 'device_from_pool__device_model'
        ).annotate(in_use=Count('instances', distinct=True)).order_by('id'), self.request.user, 'phase__event_group__event')
        return filter_by_ids(queryset, self.request.query_params, self.FILTERS)

    def perform_create(self, serializer):
        phase_device_config = serializer.save()
        master_model = phase_device_config.device_from_pool.device_model

        if master_model.default_settings:
            cloned_metadata = clone_metadata_group_instance(
                source_instance=master_model.default_settings,
                target_object=phase_device_config,
                creation_source=MetaDataGroupInstance.CreationSource.DEVICE_PHASE,
            )
            phase_device_config.metadata_instance = cloned_metadata
            phase_device_config.save()
