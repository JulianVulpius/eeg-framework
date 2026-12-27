from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models.functions import Lower

from .base import AuditBaseModel


class MetaDataCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'MetaDataCategory'

    def __str__(self):
        return self.name


class MetaDataDefinition(AuditBaseModel):
    class DataType(models.TextChoices):
        STRING = 'STRING', 'String / Text'
        INTEGER = 'INTEGER', 'Integer Number'
        FLOAT = 'FLOAT', 'Floating Point Number'
        BOOLEAN = 'BOOLEAN', 'True / False'
        JSON = 'JSON', 'JSON Object'
        SCALE = 'SCALE', 'Scale (Likert)'
        CHOICE = 'CHOICE', 'Single choice'
        RANKING = 'RANKING', 'Ranking'
        MULTI_CHOICE = 'MULTI_CHOICE', 'Multiple choice'
        DATE = 'DATE', 'Date'
        DATETIME = 'DATETIME', 'Date and time'

    category = models.ForeignKey(MetaDataCategory, on_delete=models.PROTECT, null=True, blank=True)
    name = models.CharField(max_length=500)
    description = models.TextField(blank=True, null=True)

    expected_data_type = models.CharField(
        max_length=20,
        choices=DataType.choices,
        default=DataType.STRING
    )

    min_value = models.FloatField(null=True, blank=True)
    max_value = models.FloatField(null=True, blank=True)
    max_length = models.PositiveIntegerField(null=True, blank=True)
    choices = models.JSONField(default=list, blank=True)
    exclusive_choices = models.JSONField(default=list, blank=True)
    scale_min_label = models.CharField(max_length=100, blank=True, default='')
    scale_max_label = models.CharField(max_length=100, blank=True, default='')

    class Meta:
        db_table = 'MetaDataDefinition'

    def __str__(self):
        return f"{self.name} ({self.expected_data_type})"


class MetaDataGroupCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'MetaDataGroupCategory'

    def __str__(self):
        return self.name


class MetaDataGroup(AuditBaseModel):
    category = models.ForeignKey(MetaDataGroupCategory, on_delete=models.PROTECT, null=True, blank=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)

    definitions = models.ManyToManyField(
        MetaDataDefinition,
        through='MetaDataGroupDefinition',
        related_name='groups'
    )

    class Meta:
        db_table = 'MetaDataGroup'
        constraints = [
            models.UniqueConstraint(Lower('name'), name='unique_metadata_group_name_ci'),
        ]

    def __str__(self):
        return self.name


class MetaDataGroupDefinition(models.Model):
    group = models.ForeignKey(MetaDataGroup, on_delete=models.CASCADE)
    definition = models.ForeignKey(MetaDataDefinition, on_delete=models.CASCADE)
    order = models.PositiveIntegerField()
    is_required = models.BooleanField(default=True)
    condition = models.JSONField(
        null=True, blank=True,
        help_text="Asked only if an earlier question of the form has this answer; empty: always asked.")

    class Meta:
        db_table = 'MetaDataGroup_MetaDataDefinition'
        ordering = ['order']
        unique_together = ('group', 'order')
        constraints = [
            models.UniqueConstraint(fields=['group', 'definition'], name='unique_definition_per_group'),
        ]

    def __str__(self):
        return f"{self.group.name} - {self.definition.name} (Pos: {self.order})"


class MetaDataGroupInstance(AuditBaseModel):
    class CreationSource(models.TextChoices):
        MANUAL = 'MANUAL', 'Manual Registry Assignment'
        COMPONENT = 'COMPONENT', 'Automated Component / Session'
        DEVICE = 'DEVICE', 'Device Settings / Specs'
        DEVICE_DEFAULT_SETTINGS = 'DEVICE_DEFAULT_SETTINGS', 'Device Default Settings'
        DEVICE_PHASE = 'DEVICE_PHASE', 'Device Phase Defaults'
        DEVICE_INSTANCE = 'DEVICE_INSTANCE', 'Device Instance Setup'

    group = models.ForeignKey(MetaDataGroup, on_delete=models.PROTECT)

    creation_source = models.CharField(
        max_length=30,
        choices=CreationSource.choices,
        default=CreationSource.MANUAL
    )

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    parent_entity = GenericForeignKey('content_type', 'object_id')

    component = models.ForeignKey(
        'eeg_api.Component', on_delete=models.DO_NOTHING, db_constraint=False, null=True, blank=True,
        related_name='metadata_instances'
    )
    repeat = models.PositiveSmallIntegerField(
        default=0, help_text="0 for the first time the component appears in the appointment, 1 for the second ...")

    class Meta:
        db_table = 'MetaDataGroupInstance'
        constraints = [
            models.UniqueConstraint(
                fields=['content_type', 'object_id', 'component', 'repeat', 'group'],
                condition=models.Q(component__isnull=False),
                name='unique_answers_per_place',
            ),
        ]

    def __str__(self):
        return f"Instance of {self.group.name} ({self.creation_source}) for {self.content_type.model} ID {self.object_id}"


class MetaDataValue(models.Model):
    instance = models.ForeignKey(MetaDataGroupInstance, on_delete=models.CASCADE, related_name='values')
    definition = models.ForeignKey(MetaDataDefinition, on_delete=models.PROTECT)

    value = models.TextField()

    class Meta:
        db_table = 'MetaDataValue'
        constraints = [
            models.UniqueConstraint(
                fields=['instance', 'definition'],
                name='unique_value_per_instance_definition',
            ),
        ]

    def __str__(self):
        return f"{self.definition.name}: {self.value}"


MANUAL_METADATA_TABLES = (
    'location', 'session',
    'event', 'playlist', 'stimulus', 'triggergroup', 'manufacturer', 'frequencyband', 'eegchannel',
    'subjectprofile',
)


class EntityMetaDataRegistry(AuditBaseModel):
    target_table = models.ForeignKey(ContentType, on_delete=models.CASCADE)

    allowed_category = models.ForeignKey(MetaDataGroupCategory, on_delete=models.CASCADE)

    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_required = models.BooleanField(default=False)

    class Meta:
        unique_together = ('target_table', 'allowed_category')
        db_table = 'EntityMetaDataRegistry'

    def __str__(self):
        return f"{self.target_table.model} -> {self.allowed_category.name}"
