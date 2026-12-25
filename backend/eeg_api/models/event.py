from django.conf import settings
from django.db import models

from .base import AuditBaseModel
from .masterdata import Location
from .page import PageGroup
from .subject import SubjectProfile


class EventCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'EventCategory'

    def __str__(self):
        return self.name


class Event(AuditBaseModel):
    name = models.CharField(max_length=150, unique=True)
    category = models.ForeignKey(EventCategory, on_delete=models.PROTECT, null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    event_start = models.DateTimeField(null=True, blank=True)
    event_end = models.DateTimeField(null=True, blank=True)

    logo = models.ForeignKey('eeg_api.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True, related_name='event_logos')
    poster = models.ForeignKey('eeg_api.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='event_posters')
    show_poster_in_runner = models.BooleanField(
        default=False, help_text="Show the poster as a start screen when a new session is opened in the runner."
    )
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    is_practice = models.BooleanField(default=False)

    page_groups = models.ManyToManyField(
        PageGroup,
        through='EventPageGroup',
        related_name='events'
    )

    class Meta:
        db_table = 'Event'

    def __str__(self):
        return self.name


class EventGallery(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='gallery')
    media = models.ForeignKey('eeg_api.MediaAsset', on_delete=models.CASCADE)
    display_order = models.IntegerField(default=0)

    class Meta:
        unique_together = ('event', 'media')
        ordering = ['display_order']
        db_table = 'Event_MediaAsset'


class EventPageGroup(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    page_group = models.ForeignKey(PageGroup, on_delete=models.CASCADE)

    class Meta:
        db_table = 'Event_PageGroup'
        unique_together = ('event', 'page_group')

    def __str__(self):
        return f"{self.event.name} -> {self.page_group.name}"


class EventRole(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='roles')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='', help_text="What the role does in the study.")
    permissions = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'EventRole'
        unique_together = ('event', 'name')

    def __str__(self):
        return f"{self.name} ({self.event.name})"


class EventGroup(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='groups')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)

    page_groups = models.ManyToManyField(
        PageGroup,
        through='EventGroupPageGroup',
        related_name='event_groups',
        blank=True
    )

    class Meta:
        db_table = 'EventGroup'
        unique_together = ('event', 'name')

    def __str__(self):
        return f"{self.name} ({self.event.name})"


class EventGroupPageGroup(models.Model):
    event_group = models.ForeignKey(EventGroup, on_delete=models.CASCADE)
    page_group = models.ForeignKey(PageGroup, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = 'EventGroup_PageGroup'
        unique_together = ('event_group', 'page_group')
        ordering = ['order', 'id']

    @property
    def event(self):
        return self.event_group.event

    def __str__(self):
        return f"{self.event_group.name} -> {self.page_group.name} (#{self.order})"


class EventSubjectAssignment(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='subject_assignments')
    subject = models.ForeignKey(SubjectProfile, on_delete=models.CASCADE, related_name='event_assignments')
    group = models.ForeignKey(EventGroup, on_delete=models.CASCADE, null=True, blank=True, related_name='subjects')

    class Meta:
        db_table = 'EventSubjectAssignment'
        unique_together = ('event', 'subject', 'group')
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'subject'],
                condition=models.Q(group__isnull=True),
                name='unique_pool_assignment_per_event',
            ),
        ]

    def __str__(self):
        group_name = self.group.name if self.group else "unassigned"
        return f"{self.subject.identifier} -> {group_name} @ {self.event.name}"


class EventStaffAssignment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='event_roles')
    role = models.ForeignKey(EventRole, on_delete=models.CASCADE, related_name='assignments')
    event_group = models.ForeignKey(EventGroup, on_delete=models.CASCADE, null=True, blank=True, related_name='staff')
    valid_until = models.DateField(null=True, blank=True, help_text="The study role ends after this day.")

    class Meta:
        db_table = 'EventStaffAssignment'
        unique_together = ('user', 'role', 'event_group')
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'role'],
                condition=models.Q(event_group__isnull=True),
                name='unique_global_staff_role',
            ),
        ]

    def __str__(self):
        scope = f"group: {self.event_group.name}" if self.event_group else "global"
        return f"{self.user} as {self.role.name} ({scope}) @ {self.role.event.name}"


class EventDeviceModel(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='device_pool')
    device_model = models.ForeignKey('eeg_api.DeviceModel', on_delete=models.CASCADE, related_name='event_pools')

    class Meta:
        unique_together = ('event', 'device_model')
        db_table = 'Event_DeviceModel'

    def __str__(self):
        return f"{self.device_model.name} allowed in {self.event.name}"


class EventGroupPageGroupDevice(models.Model):
    phase = models.ForeignKey(EventGroupPageGroup, on_delete=models.CASCADE, related_name='device_configs')
    device_from_pool = models.ForeignKey(EventDeviceModel, on_delete=models.CASCADE, related_name='phase_configs')

    metadata_instance = models.OneToOneField(
        'eeg_api.MetaDataGroupInstance',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='phase_device_config'
    )

    expected_channels = models.JSONField(
        default=list,
        blank=True,
        help_text='List of expected channel names selected from Master, e.g., ["Fp1", "Fp2", "Cz"]'
    )

    class Meta:
        db_table = 'EventGroupPageGroup_Device'
        unique_together = ('phase', 'device_from_pool')

    def __str__(self):
        return f"Config for {self.device_from_pool.device_model.name} in {self.phase}"
