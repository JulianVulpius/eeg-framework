import django.db.models.deletion
import django.db.models.functions.text
import django.utils.timezone
import eeg_api.models.media
import eeg_api.models.recordings
import eeg_api.models.stimulus
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ComponentCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "ComponentCategory",
            },
        ),
        migrations.CreateModel(
            name="ComponentType",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        help_text="e.g., 'Text Input Field'",
                        max_length=100,
                        unique=True,
                    ),
                ),
                ("identifier", models.CharField(max_length=50, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "ComponentType",
            },
        ),
        migrations.CreateModel(
            name="DeviceModelCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "DeviceModelCategory",
            },
        ),
        migrations.CreateModel(
            name="EEGChannel",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        help_text="Standardized channel name (e.g., 'Fp1', 'Cz')",
                        max_length=50,
                        unique=True,
                    ),
                ),
            ],
            options={
                "db_table": "EEGChannel",
            },
        ),
        migrations.CreateModel(
            name="EventCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "EventCategory",
            },
        ),
        migrations.CreateModel(
            name="FrequencyBand",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=50, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
                ("low_hz", models.FloatField()),
                ("high_hz", models.FloatField()),
            ],
            options={
                "db_table": "FrequencyBand",
            },
        ),
        migrations.CreateModel(
            name="GenericRecordingCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "GenericRecordingCategory",
            },
        ),
        migrations.CreateModel(
            name="Location",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=150, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "Location",
            },
        ),
        migrations.CreateModel(
            name="LocationCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "LocationCategory",
            },
        ),
        migrations.CreateModel(
            name="Manufacturer",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=150, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "Manufacturer",
            },
        ),
        migrations.CreateModel(
            name="ManufacturerCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "ManufacturerCategory",
            },
        ),
        migrations.CreateModel(
            name="MediaAssetCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "MediaAssetCategory",
            },
        ),
        migrations.CreateModel(
            name="MetaDataCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "MetaDataCategory",
            },
        ),
        migrations.CreateModel(
            name="MetaDataGroupCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "MetaDataGroupCategory",
            },
        ),
        migrations.CreateModel(
            name="Modality",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                (
                    "identifier",
                    models.CharField(
                        help_text="Short code, e.g. HR, EDA, RESP.",
                        max_length=30,
                        unique=True,
                    ),
                ),
                (
                    "unit",
                    models.CharField(
                        blank=True, help_text="e.g. bpm, µS, mV", max_length=30
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
            ],
            options={
                "db_table": "Modality",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="PageCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "PageCategory",
            },
        ),
        migrations.CreateModel(
            name="PageGroupCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "PageGroupCategory",
            },
        ),
        migrations.CreateModel(
            name="PlaylistCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "PlaylistCategory",
            },
        ),
        migrations.CreateModel(
            name="Role",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                (
                    "key",
                    models.SlugField(
                        blank=True,
                        help_text="Set for roles created by the system (admin, study_lead ...).",
                        null=True,
                        unique=True,
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
                ("is_admin", models.BooleanField(default=False)),
                ("permissions", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "Role",
                "ordering": ["-is_admin", "name"],
            },
        ),
        migrations.CreateModel(
            name="StimulusCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "StimulusCategory",
            },
        ),
        migrations.CreateModel(
            name="SubjectProfileInfoCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "SubjectProfileInfoCategory",
            },
        ),
        migrations.CreateModel(
            name="TriggerGroupCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
            ],
            options={
                "db_table": "TriggerGroupCategory",
            },
        ),
        migrations.CreateModel(
            name="AnalysisAddon",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=100)),
                ("description", models.TextField(blank=True, default="")),
                (
                    "kind",
                    models.CharField(
                        choices=[("source", "source"), ("step", "step")],
                        default="step",
                        max_length=10,
                    ),
                ),
                ("html", models.TextField()),
                ("checksum", models.CharField(blank=True, default="", max_length=12)),
                ("manifest", models.JSONField(blank=True, default=dict)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["name", "id"],
            },
        ),
        migrations.CreateModel(
            name="AuditLogEntry",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("username", models.CharField(blank=True, default="", max_length=150)),
                ("action", models.CharField(db_index=True, max_length=50)),
                (
                    "target_type",
                    models.CharField(blank=True, default="", max_length=100),
                ),
                ("target_id", models.CharField(blank=True, default="", max_length=64)),
                (
                    "target_label",
                    models.CharField(blank=True, default="", max_length=255),
                ),
                ("details", models.JSONField(blank=True, default=dict)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="audit_entries",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "AuditLogEntry",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.CreateModel(
            name="Component",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                ("parameter", models.JSONField(blank=True, default=dict)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.componentcategory",
                    ),
                ),
                (
                    "component_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.componenttype",
                    ),
                ),
            ],
            options={
                "db_table": "Component",
            },
        ),
        migrations.CreateModel(
            name="DeviceModel",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=150, unique=True)),
                ("is_eeg", models.BooleanField(default=True)),
                ("is_active", models.BooleanField(default=True)),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="device_models",
                        to="eeg_api.devicemodelcategory",
                    ),
                ),
            ],
            options={
                "db_table": "DeviceModel",
            },
        ),
        migrations.CreateModel(
            name="DeviceModelEEGChannel",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("position", models.PositiveIntegerField(blank=True, null=True)),
                (
                    "device_model",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.devicemodel",
                    ),
                ),
                (
                    "eeg_channel",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.eegchannel",
                    ),
                ),
            ],
            options={
                "db_table": "DeviceModel_EEGChannel",
                "ordering": [
                    models.OrderBy(models.F("position"), nulls_last=True),
                    "eeg_channel__name",
                ],
                "unique_together": {("device_model", "eeg_channel")},
            },
        ),
        migrations.AddField(
            model_name="devicemodel",
            name="channels",
            field=models.ManyToManyField(
                related_name="device_models",
                through="eeg_api.DeviceModelEEGChannel",
                to="eeg_api.eegchannel",
            ),
        ),
        migrations.CreateModel(
            name="Event",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150, unique=True)),
                ("description", models.TextField(blank=True, null=True)),
                ("event_start", models.DateTimeField(blank=True, null=True)),
                ("event_end", models.DateTimeField(blank=True, null=True)),
                (
                    "show_poster_in_runner",
                    models.BooleanField(
                        default=False,
                        help_text="Show the poster as a start screen when a new session is opened in the runner.",
                    ),
                ),
                ("is_practice", models.BooleanField(default=False)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.eventcategory",
                    ),
                ),
                (
                    "location",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="events",
                        to="eeg_api.location",
                    ),
                ),
            ],
            options={
                "db_table": "Event",
            },
        ),
        migrations.CreateModel(
            name="AnalysisRecipe",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True, default="")),
                ("steps", models.JSONField(blank=True, default=list)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "event",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="analysis_recipes",
                        to="eeg_api.event",
                    ),
                ),
            ],
            options={
                "ordering": ["name", "id"],
            },
        ),
        migrations.CreateModel(
            name="EventDeviceModel",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "device_model",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="event_pools",
                        to="eeg_api.devicemodel",
                    ),
                ),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="device_pool",
                        to="eeg_api.event",
                    ),
                ),
            ],
            options={
                "db_table": "Event_DeviceModel",
                "unique_together": {("event", "device_model")},
            },
        ),
        migrations.CreateModel(
            name="EventGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="groups",
                        to="eeg_api.event",
                    ),
                ),
            ],
            options={
                "db_table": "EventGroup",
            },
        ),
        migrations.CreateModel(
            name="EventGroupPageGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("order", models.PositiveIntegerField(default=1)),
                (
                    "event_group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.eventgroup",
                    ),
                ),
            ],
            options={
                "db_table": "EventGroup_PageGroup",
                "ordering": ["order", "id"],
            },
        ),
        migrations.CreateModel(
            name="EventRole",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100)),
                (
                    "description",
                    models.TextField(
                        blank=True,
                        default="",
                        help_text="What the role does in the study.",
                    ),
                ),
                ("permissions", models.JSONField(blank=True, default=dict)),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="roles",
                        to="eeg_api.event",
                    ),
                ),
            ],
            options={
                "db_table": "EventRole",
                "unique_together": {("event", "name")},
            },
        ),
        migrations.CreateModel(
            name="LabGuide",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("title", models.CharField(max_length=200)),
                ("summary", models.CharField(blank=True, default="", max_length=300)),
                ("text", models.TextField()),
                ("published", models.BooleanField(default=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["title", "id"],
            },
        ),
        migrations.AddField(
            model_name="location",
            name="category",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="eeg_api.locationcategory",
            ),
        ),
        migrations.CreateModel(
            name="MailLogEntry",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                (
                    "to_address",
                    models.CharField(blank=True, default="", max_length=254),
                ),
                ("template", models.CharField(max_length=50)),
                ("language", models.CharField(default="de", max_length=5)),
                ("subject", models.CharField(blank=True, default="", max_length=255)),
                ("body", models.TextField(blank=True, default="")),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("saved", "Saved as file"),
                            ("sent", "Sent"),
                            ("printed", "Printed to console"),
                            ("disabled", "Mail is switched off"),
                            ("no_address", "No e-mail address"),
                            ("failed", "Failed"),
                        ],
                        max_length=20,
                    ),
                ),
                ("error", models.TextField(blank=True, default="")),
                ("file_name", models.CharField(blank=True, default="", max_length=255)),
                (
                    "recipient",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="mail_log",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "triggered_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "MailLogEntry",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.AddField(
            model_name="devicemodel",
            name="manufacturer",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="device_models",
                to="eeg_api.manufacturer",
            ),
        ),
        migrations.AddField(
            model_name="manufacturer",
            name="category",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="manufacturers",
                to="eeg_api.manufacturercategory",
            ),
        ),
        migrations.CreateModel(
            name="MediaAsset",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                (
                    "file",
                    models.FileField(
                        upload_to=eeg_api.models.media.media_directory_path
                    ),
                ),
                (
                    "media_type",
                    models.CharField(
                        choices=[
                            ("IMAGE", "Image"),
                            ("DOCUMENT", "Document"),
                            ("VIDEO", "Video"),
                            ("AUDIO", "Audio"),
                        ],
                        default="IMAGE",
                        max_length=15,
                    ),
                ),
                ("original_filename", models.CharField(max_length=255)),
                ("alt_text", models.CharField(blank=True, max_length=255, null=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="assets",
                        to="eeg_api.mediaassetcategory",
                    ),
                ),
            ],
            options={
                "db_table": "MediaAsset",
            },
        ),
        migrations.AddField(
            model_name="event",
            name="logo",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="event_logos",
                to="eeg_api.mediaasset",
            ),
        ),
        migrations.AddField(
            model_name="event",
            name="poster",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="event_posters",
                to="eeg_api.mediaasset",
            ),
        ),
        migrations.CreateModel(
            name="MetaDataDefinition",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "expected_data_type",
                    models.CharField(
                        choices=[
                            ("STRING", "String / Text"),
                            ("INTEGER", "Integer Number"),
                            ("FLOAT", "Floating Point Number"),
                            ("BOOLEAN", "True / False"),
                            ("JSON", "JSON Object"),
                            ("SCALE", "Scale (Likert)"),
                            ("CHOICE", "Single choice"),
                            ("RANKING", "Ranking"),
                            ("MULTI_CHOICE", "Multiple choice"),
                            ("DATE", "Date"),
                            ("DATETIME", "Date and time"),
                        ],
                        default="STRING",
                        max_length=20,
                    ),
                ),
                ("min_value", models.FloatField(blank=True, null=True)),
                ("max_value", models.FloatField(blank=True, null=True)),
                ("max_length", models.PositiveIntegerField(blank=True, null=True)),
                ("choices", models.JSONField(blank=True, default=list)),
                ("exclusive_choices", models.JSONField(blank=True, default=list)),
                (
                    "scale_min_label",
                    models.CharField(blank=True, default="", max_length=100),
                ),
                (
                    "scale_max_label",
                    models.CharField(blank=True, default="", max_length=100),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.metadatacategory",
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "MetaDataDefinition",
            },
        ),
        migrations.CreateModel(
            name="MetaDataGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.metadatagroupcategory",
                    ),
                ),
            ],
            options={
                "db_table": "MetaDataGroup",
            },
        ),
        migrations.CreateModel(
            name="MetaDataGroupDefinition",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("order", models.PositiveIntegerField()),
                ("is_required", models.BooleanField(default=True)),
                (
                    "definition",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.metadatadefinition",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.metadatagroup",
                    ),
                ),
            ],
            options={
                "db_table": "MetaDataGroup_MetaDataDefinition",
                "ordering": ["order"],
            },
        ),
        migrations.AddField(
            model_name="metadatagroup",
            name="definitions",
            field=models.ManyToManyField(
                related_name="groups",
                through="eeg_api.MetaDataGroupDefinition",
                to="eeg_api.metadatadefinition",
            ),
        ),
        migrations.CreateModel(
            name="MetaDataGroupInstance",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                (
                    "creation_source",
                    models.CharField(
                        choices=[
                            ("MANUAL", "Manual Registry Assignment"),
                            ("COMPONENT", "Automated Component / Session"),
                            ("DEVICE", "Device Settings / Specs"),
                            ("DEVICE_DEFAULT_SETTINGS", "Device Default Settings"),
                            ("DEVICE_PHASE", "Device Phase Defaults"),
                            ("DEVICE_INSTANCE", "Device Instance Setup"),
                        ],
                        default="MANUAL",
                        max_length=30,
                    ),
                ),
                ("object_id", models.PositiveIntegerField()),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "component",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="metadata_instances",
                        to="eeg_api.component",
                    ),
                ),
                (
                    "content_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="contenttypes.contenttype",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.metadatagroup",
                    ),
                ),
            ],
            options={
                "db_table": "MetaDataGroupInstance",
            },
        ),
        migrations.CreateModel(
            name="EventGroupPageGroupDevice",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "expected_channels",
                    models.JSONField(
                        blank=True,
                        default=list,
                        help_text='List of expected channel names selected from Master, e.g., ["Fp1", "Fp2", "Cz"]',
                    ),
                ),
                (
                    "device_from_pool",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="phase_configs",
                        to="eeg_api.eventdevicemodel",
                    ),
                ),
                (
                    "phase",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="device_configs",
                        to="eeg_api.eventgrouppagegroup",
                    ),
                ),
                (
                    "metadata_instance",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="phase_device_config",
                        to="eeg_api.metadatagroupinstance",
                    ),
                ),
            ],
            options={
                "db_table": "EventGroupPageGroup_Device",
            },
        ),
        migrations.AddField(
            model_name="devicemodel",
            name="default_settings",
            field=models.OneToOneField(
                blank=True,
                help_text="Factory default variables (Cloned downstream)",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="settings_for_device_model",
                to="eeg_api.metadatagroupinstance",
            ),
        ),
        migrations.AddField(
            model_name="devicemodel",
            name="hardware_specs",
            field=models.OneToOneField(
                blank=True,
                help_text="Immutable hardware facts (Never cloned downstream)",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="specs_for_device_model",
                to="eeg_api.metadatagroupinstance",
            ),
        ),
        migrations.CreateModel(
            name="MetaDataValue",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("value", models.TextField()),
                (
                    "definition",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.metadatadefinition",
                    ),
                ),
                (
                    "instance",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="values",
                        to="eeg_api.metadatagroupinstance",
                    ),
                ),
            ],
            options={
                "db_table": "MetaDataValue",
            },
        ),
        migrations.CreateModel(
            name="Page",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "scope",
                    models.CharField(
                        choices=[
                            ("ALL", "All (Subject & Admin)"),
                            ("SUBJECT", "Subject Only"),
                            ("ADMIN", "Admin Only"),
                        ],
                        default="ALL",
                        max_length=20,
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.pagecategory",
                    ),
                ),
            ],
            options={
                "db_table": "Page",
            },
        ),
        migrations.CreateModel(
            name="PageComponent",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("order", models.PositiveIntegerField()),
                (
                    "component",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.component",
                    ),
                ),
                (
                    "page",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, to="eeg_api.page"
                    ),
                ),
            ],
            options={
                "db_table": "Page_Component",
                "ordering": ["order"],
            },
        ),
        migrations.AddField(
            model_name="page",
            name="components",
            field=models.ManyToManyField(
                related_name="pages",
                through="eeg_api.PageComponent",
                to="eeg_api.component",
            ),
        ),
        migrations.CreateModel(
            name="PageGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.pagegroupcategory",
                    ),
                ),
            ],
            options={
                "db_table": "PageGroup",
            },
        ),
        migrations.CreateModel(
            name="EventPageGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, to="eeg_api.event"
                    ),
                ),
                (
                    "page_group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.pagegroup",
                    ),
                ),
            ],
            options={
                "db_table": "Event_PageGroup",
            },
        ),
        migrations.AddField(
            model_name="eventgrouppagegroup",
            name="page_group",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE, to="eeg_api.pagegroup"
            ),
        ),
        migrations.AddField(
            model_name="eventgroup",
            name="page_groups",
            field=models.ManyToManyField(
                blank=True,
                related_name="event_groups",
                through="eeg_api.EventGroupPageGroup",
                to="eeg_api.pagegroup",
            ),
        ),
        migrations.AddField(
            model_name="event",
            name="page_groups",
            field=models.ManyToManyField(
                related_name="events",
                through="eeg_api.EventPageGroup",
                to="eeg_api.pagegroup",
            ),
        ),
        migrations.CreateModel(
            name="PageGroupPage",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("order", models.PositiveIntegerField()),
                (
                    "page",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, to="eeg_api.page"
                    ),
                ),
                (
                    "page_group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.pagegroup",
                    ),
                ),
            ],
            options={
                "db_table": "PageGroup_Page",
                "ordering": ["order"],
            },
        ),
        migrations.AddField(
            model_name="pagegroup",
            name="pages",
            field=models.ManyToManyField(
                related_name="page_groups",
                through="eeg_api.PageGroupPage",
                to="eeg_api.page",
            ),
        ),
        migrations.CreateModel(
            name="Playlist",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.playlistcategory",
                    ),
                ),
            ],
            options={
                "db_table": "Playlist",
            },
        ),
        migrations.CreateModel(
            name="Session",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("start_datetime", models.DateTimeField()),
                (
                    "snapshot",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text="Frozen copy of the phase content at launch (see services/sessions/snapshots.py).",
                    ),
                ),
                (
                    "notes",
                    models.TextField(
                        blank=True,
                        default="",
                        help_text="Free notes of the experimenter (incidents, deviations from the protocol ...).",
                    ),
                ),
                (
                    "subject_entry",
                    models.BooleanField(
                        default=False,
                        help_text='The subject fills in the subject pages of this session with their own account ("My data"); otherwise the experimenter enters everything.',
                    ),
                ),
                (
                    "take_home",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text="Questionnaire for at home (iteration 22, services/participants/take_home.py): the key of the files made for this session and when a file was made and an answer file was read. Empty: never used.",
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "location",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="sessions",
                        to="eeg_api.location",
                    ),
                ),
                (
                    "phase",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="sessions",
                        to="eeg_api.eventgrouppagegroup",
                    ),
                ),
            ],
            options={
                "db_table": "Session",
            },
        ),
        migrations.CreateModel(
            name="PresentationRun",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("playlist_name", models.CharField(blank=True, max_length=150)),
                (
                    "settings",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text="Presentation settings and trigger role assignment at the start of the run.",
                    ),
                ),
                ("udp_target", models.CharField(blank=True, max_length=100)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("RUNNING", "Running"),
                            ("COMPLETED", "Completed"),
                            ("STOPPED", "Stopped"),
                        ],
                        default="RUNNING",
                        max_length=20,
                    ),
                ),
                ("started_at", models.DateTimeField()),
                ("ended_at", models.DateTimeField(blank=True, null=True)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "playlist",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="runs",
                        to="eeg_api.playlist",
                    ),
                ),
                (
                    "session",
                    models.ForeignKey(
                        blank=True,
                        help_text="Session this run belongs to. Empty for test runs.",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="presentation_runs",
                        to="eeg_api.session",
                    ),
                ),
            ],
            options={
                "db_table": "PresentationRun",
                "ordering": ["-started_at"],
            },
        ),
        migrations.CreateModel(
            name="DocumentConfirmation",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "component_id",
                    models.PositiveIntegerField(
                        help_text="Component id in the session snapshot."
                    ),
                ),
                (
                    "component_name",
                    models.CharField(blank=True, default="", max_length=150),
                ),
                (
                    "document_name",
                    models.CharField(blank=True, default="", max_length=255),
                ),
                (
                    "confirmed_at",
                    models.DateTimeField(default=django.utils.timezone.now),
                ),
                ("by_subject", models.BooleanField(default=False)),
                (
                    "confirmed_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "session",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="document_confirmations",
                        to="eeg_api.session",
                    ),
                ),
            ],
            options={
                "db_table": "DocumentConfirmation",
                "ordering": ["confirmed_at", "id"],
            },
        ),
        migrations.CreateModel(
            name="DeviceInstance",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                (
                    "device_snapshot",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text="Device name, manufacturer and channels at setup time (see services/sessions/snapshots.py).",
                    ),
                ),
                (
                    "final_channels",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text='JSON dict of channels and their status, e.g., {"Fp1": "GOOD", "Fz": "NOISY"}',
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "device_model",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="instances",
                        to="eeg_api.devicemodel",
                    ),
                ),
                (
                    "phase_config",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="instances",
                        to="eeg_api.eventgrouppagegroupdevice",
                    ),
                ),
                (
                    "metadata_overwrite_instance",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="session_device_instance",
                        to="eeg_api.metadatagroupinstance",
                    ),
                ),
                (
                    "session",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="device_instances",
                        to="eeg_api.session",
                    ),
                ),
            ],
            options={
                "db_table": "DeviceInstance",
            },
        ),
        migrations.CreateModel(
            name="BiosignalStream",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                (
                    "source",
                    models.CharField(
                        blank=True,
                        help_text="Where the data came from, e.g. 'Smartwatch (live)'.",
                        max_length=100,
                    ),
                ),
                (
                    "unit",
                    models.CharField(
                        blank=True,
                        help_text="Unit at recording time (copied from the modality).",
                        max_length=30,
                    ),
                ),
                (
                    "clock_reference",
                    models.CharField(
                        choices=[
                            ("LAPTOP", "Lab laptop (time of arrival)"),
                            ("DEVICE", "Device clock"),
                        ],
                        default="LAPTOP",
                        max_length=10,
                    ),
                ),
                ("started_at", models.DateTimeField()),
                ("ended_at", models.DateTimeField(blank=True, null=True)),
                ("notes", models.TextField(blank=True, default="")),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "device_instance",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="biosignal_streams",
                        to="eeg_api.deviceinstance",
                    ),
                ),
                (
                    "modality",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="streams",
                        to="eeg_api.modality",
                    ),
                ),
                (
                    "session",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="biosignal_streams",
                        to="eeg_api.session",
                    ),
                ),
            ],
            options={
                "db_table": "BiosignalStream",
                "ordering": ["started_at", "id"],
            },
        ),
        migrations.CreateModel(
            name="Stimulus",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=255, unique=True)),
                (
                    "type",
                    models.CharField(
                        choices=[
                            ("AUDIO", "Audio"),
                            ("IMAGE", "Image"),
                            ("VIDEO", "Video"),
                            ("CUSTOM", "Custom"),
                        ],
                        default="AUDIO",
                        max_length=10,
                    ),
                ),
                (
                    "file",
                    models.FileField(
                        blank=True,
                        null=True,
                        upload_to=eeg_api.models.stimulus.stimulus_directory_path,
                    ),
                ),
                (
                    "duration",
                    models.FloatField(
                        blank=True,
                        help_text="Duration in seconds (millisecond precision). Empty = untimed / manual advance.",
                        null=True,
                    ),
                ),
                ("description", models.TextField(blank=True, null=True)),
                (
                    "trigger_code",
                    models.CharField(
                        blank=True,
                        default="",
                        help_text="Own start trigger value (e.g. 11 = happy face). Empty = generic start trigger.",
                        max_length=50,
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.stimuluscategory",
                    ),
                ),
            ],
            options={
                "db_table": "Stimulus",
            },
        ),
        migrations.CreateModel(
            name="PlaylistStimulus",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "order",
                    models.PositiveIntegerField(
                        help_text="Order of the stimulus in the playlist"
                    ),
                ),
                (
                    "playlist",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.playlist",
                    ),
                ),
                (
                    "stimulus",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.stimulus",
                    ),
                ),
            ],
            options={
                "db_table": "Playlist_Stimulus",
                "ordering": ["order"],
            },
        ),
        migrations.AddField(
            model_name="playlist",
            name="stimuli",
            field=models.ManyToManyField(
                related_name="playlists",
                through="eeg_api.PlaylistStimulus",
                to="eeg_api.stimulus",
            ),
        ),
        migrations.CreateModel(
            name="SubjectProfile",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("identifier", models.CharField(max_length=100, unique=True)),
                ("firstname", models.CharField(blank=True, max_length=150, null=True)),
                ("lastname", models.CharField(blank=True, max_length=150, null=True)),
                ("birthday", models.DateField(blank=True, null=True)),
                (
                    "gender",
                    models.CharField(
                        blank=True,
                        choices=[("M", "Male"), ("F", "Female"), ("O", "Other")],
                        max_length=2,
                        null=True,
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="subject_profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "SubjectProfile",
            },
        ),
        migrations.AddField(
            model_name="session",
            name="subject",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sessions",
                to="eeg_api.subjectprofile",
            ),
        ),
        migrations.CreateModel(
            name="EventSubjectAssignment",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subject_assignments",
                        to="eeg_api.event",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subjects",
                        to="eeg_api.eventgroup",
                    ),
                ),
                (
                    "subject",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="event_assignments",
                        to="eeg_api.subjectprofile",
                    ),
                ),
            ],
            options={
                "db_table": "EventSubjectAssignment",
            },
        ),
        migrations.CreateModel(
            name="SubjectProfileInfo",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("title", models.CharField(default="Allgemeine Info", max_length=200)),
                ("description", models.TextField()),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "subject",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="profile_infos",
                        to="eeg_api.subjectprofile",
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.subjectprofileinfocategory",
                    ),
                ),
            ],
            options={
                "db_table": "SubjectProfileInfo",
            },
        ),
        migrations.CreateModel(
            name="SystemSettings",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("categories_required", models.BooleanField(default=False)),
                ("idle_logout_minutes", models.PositiveIntegerField(default=30)),
                ("max_failed_logins", models.PositiveIntegerField(default=5)),
                ("lock_minutes", models.PositiveIntegerField(default=5)),
                ("audit_retention_days", models.PositiveIntegerField(default=0)),
                ("mail_retention_days", models.PositiveIntegerField(default=0)),
                ("last_cleanup_at", models.DateTimeField(blank=True, null=True)),
                ("auto_backup", models.BooleanField(default=True)),
                ("auto_backup_days", models.PositiveIntegerField(default=1)),
                ("auto_backup_keep", models.PositiveIntegerField(default=14)),
                ("auto_backup_media", models.BooleanField(default=True)),
                ("password_min_length", models.PositiveIntegerField(default=8)),
                ("password_require_digit", models.BooleanField(default=False)),
                ("password_require_mixed_case", models.BooleanField(default=False)),
                ("password_require_special", models.BooleanField(default=False)),
                ("username_min_length", models.PositiveIntegerField(default=3)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("display_defaults", models.JSONField(blank=True, default=dict)),
                ("bands_from_masterdata", models.BooleanField(default=False)),
                ("hidden_modules", models.JSONField(blank=True, default=list)),
                (
                    "changed_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "SystemSettings",
            },
        ),
        migrations.CreateModel(
            name="TriggerDefinition",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100)),
                ("trigger_character", models.CharField(max_length=50)),
            ],
            options={
                "db_table": "TriggerDefinition",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("name", "trigger_character"),
                        name="unique_trigger_name_value",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="TriggerEvent",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "sequence",
                    models.PositiveIntegerField(
                        help_text="Position of the entry within the run (1, 2, 3 ...)."
                    ),
                ),
                (
                    "kind",
                    models.CharField(
                        choices=[("trigger", "Trigger"), ("event", "Event")],
                        default="event",
                        max_length=10,
                    ),
                ),
                ("trigger_value", models.CharField(blank=True, max_length=50)),
                ("message", models.TextField(blank=True)),
                ("status", models.CharField(blank=True, max_length=20)),
                (
                    "client_time",
                    models.DateTimeField(
                        help_text="Browser time when the entry was created (ms precision)."
                    ),
                ),
                ("run_elapsed_s", models.FloatField(blank=True, null=True)),
                ("roundtrip_ms", models.FloatField(blank=True, null=True)),
                ("engine_wall_ns", models.CharField(blank=True, max_length=24)),
                ("lsl_time", models.FloatField(blank=True, null=True)),
                ("error", models.TextField(blank=True)),
                ("is_warning", models.BooleanField(default=False)),
                (
                    "run",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="events",
                        to="eeg_api.presentationrun",
                    ),
                ),
            ],
            options={
                "db_table": "TriggerEvent",
                "ordering": ["sequence"],
            },
        ),
        migrations.CreateModel(
            name="TriggerGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=150)),
                ("description", models.TextField(blank=True, null=True)),
                ("default_roles", models.JSONField(blank=True, default=dict)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="eeg_api.triggergroupcategory",
                    ),
                ),
            ],
            options={
                "db_table": "TriggerGroup",
            },
        ),
        migrations.CreateModel(
            name="Recording",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                (
                    "slot_label",
                    models.CharField(
                        blank=True,
                        help_text="Name of the upload slot at upload time.",
                        max_length=150,
                    ),
                ),
                (
                    "recording_type",
                    models.CharField(
                        choices=[
                            ("EEG", "EEG"),
                            ("HEART_RATE", "Heart rate"),
                            ("GENERIC", "Document / other"),
                            ("LSL", "LSL / XDF (several streams)"),
                        ],
                        default="EEG",
                        max_length=20,
                    ),
                ),
                (
                    "file",
                    models.FileField(
                        max_length=255,
                        upload_to=eeg_api.models.recordings.recording_directory_path,
                    ),
                ),
                ("description", models.TextField(blank=True, null=True)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "category",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="recordings",
                        to="eeg_api.genericrecordingcategory",
                    ),
                ),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "component",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="recordings",
                        to="eeg_api.component",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "device_instance",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="recordings",
                        to="eeg_api.deviceinstance",
                    ),
                ),
                (
                    "session",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="recordings",
                        to="eeg_api.session",
                    ),
                ),
                (
                    "trigger_group",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="recordings",
                        to="eeg_api.triggergroup",
                    ),
                ),
            ],
            options={
                "db_table": "Recording",
                "ordering": ["created_at", "id"],
            },
        ),
        migrations.AddField(
            model_name="presentationrun",
            name="trigger_group",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="runs",
                to="eeg_api.triggergroup",
            ),
        ),
        migrations.CreateModel(
            name="TriggerGroupDefinition",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "definition",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.triggerdefinition",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.triggergroup",
                    ),
                ),
            ],
            options={
                "db_table": "TriggerGroup_TriggerDefinition",
            },
        ),
        migrations.AddField(
            model_name="triggergroup",
            name="triggers",
            field=models.ManyToManyField(
                related_name="trigger_groups",
                through="eeg_api.TriggerGroupDefinition",
                to="eeg_api.triggerdefinition",
            ),
        ),
        migrations.CreateModel(
            name="TriggerHotkeyMapping",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("key_code", models.CharField(max_length=50)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "definition",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.triggerdefinition",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="hotkey_mappings",
                        to="eeg_api.triggergroup",
                    ),
                ),
            ],
            options={
                "db_table": "TriggerHotkeyMapping",
            },
        ),
        migrations.CreateModel(
            name="TriggerPair",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100)),
                (
                    "end_trigger",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pair_ends",
                        to="eeg_api.triggerdefinition",
                    ),
                ),
                (
                    "start_trigger",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pair_starts",
                        to="eeg_api.triggerdefinition",
                    ),
                ),
            ],
            options={
                "db_table": "TriggerPair",
            },
        ),
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "role_valid_until",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        help_text="{role id: 'YYYY-MM-DD'} - a role ends after that day.",
                    ),
                ),
                ("must_change_password", models.BooleanField(default=False)),
                (
                    "language",
                    models.CharField(
                        choices=[("de", "Deutsch"), ("en", "English")],
                        default="de",
                        max_length=5,
                    ),
                ),
                (
                    "kiosk_pin",
                    models.CharField(
                        blank=True,
                        default="",
                        help_text="Hashed PIN to leave the subject mode (Django password hasher).",
                        max_length=128,
                    ),
                ),
                ("failed_logins", models.PositiveSmallIntegerField(default=0)),
                ("locked_until", models.DateTimeField(blank=True, null=True)),
                ("tutorial", models.JSONField(blank=True, default=dict)),
                ("preferences", models.JSONField(blank=True, default=dict)),
                (
                    "roles",
                    models.ManyToManyField(
                        blank=True, related_name="profiles", to="eeg_api.role"
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "UserProfile",
            },
        ),
        migrations.CreateModel(
            name="BiosignalSample",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "timestamp",
                    models.DateTimeField(help_text="Laptop time of arrival."),
                ),
                ("value", models.FloatField()),
                (
                    "device_timestamp",
                    models.FloatField(
                        blank=True,
                        help_text="Device time in seconds, if sent.",
                        null=True,
                    ),
                ),
                (
                    "stream",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="samples",
                        to="eeg_api.biosignalstream",
                    ),
                ),
            ],
            options={
                "db_table": "BiosignalSample",
                "ordering": ["timestamp", "id"],
                "indexes": [
                    models.Index(
                        fields=["stream", "timestamp"], name="biosignal_stream_time_idx"
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="EventStaffAssignment",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "valid_until",
                    models.DateField(
                        blank=True,
                        help_text="The study role ends after this day.",
                        null=True,
                    ),
                ),
                (
                    "event_group",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="staff",
                        to="eeg_api.eventgroup",
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="assignments",
                        to="eeg_api.eventrole",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="event_roles",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "EventStaffAssignment",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("event_group__isnull", True)),
                        fields=("user", "role"),
                        name="unique_global_staff_role",
                    )
                ],
                "unique_together": {("user", "role", "event_group")},
            },
        ),
        migrations.CreateModel(
            name="EventGallery",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("display_order", models.IntegerField(default=0)),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="gallery",
                        to="eeg_api.event",
                    ),
                ),
                (
                    "media",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.mediaasset",
                    ),
                ),
            ],
            options={
                "db_table": "Event_MediaAsset",
                "ordering": ["display_order"],
                "unique_together": {("event", "media")},
            },
        ),
        migrations.CreateModel(
            name="EntityMetaDataRegistry",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("changed_at", models.DateTimeField(auto_now=True)),
                ("description", models.TextField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("is_required", models.BooleanField(default=False)),
                (
                    "changed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_changed",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="%(class)s_created",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "target_table",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="contenttypes.contenttype",
                    ),
                ),
                (
                    "allowed_category",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="eeg_api.metadatagroupcategory",
                    ),
                ),
            ],
            options={
                "db_table": "EntityMetaDataRegistry",
                "unique_together": {("target_table", "allowed_category")},
            },
        ),
        migrations.AddConstraint(
            model_name="metadatagroupdefinition",
            constraint=models.UniqueConstraint(
                fields=("group", "definition"), name="unique_definition_per_group"
            ),
        ),
        migrations.AlterUniqueTogether(
            name="metadatagroupdefinition",
            unique_together={("group", "order")},
        ),
        migrations.AddConstraint(
            model_name="metadatagroup",
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower("name"),
                name="unique_metadata_group_name_ci",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="eventgrouppagegroupdevice",
            unique_together={("phase", "device_from_pool")},
        ),
        migrations.AddConstraint(
            model_name="metadatavalue",
            constraint=models.UniqueConstraint(
                fields=("instance", "definition"),
                name="unique_value_per_instance_definition",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="pagecomponent",
            unique_together={("page", "order")},
        ),
        migrations.AlterUniqueTogether(
            name="eventpagegroup",
            unique_together={("event", "page_group")},
        ),
        migrations.AlterUniqueTogether(
            name="eventgrouppagegroup",
            unique_together={("event_group", "page_group")},
        ),
        migrations.AlterUniqueTogether(
            name="eventgroup",
            unique_together={("event", "name")},
        ),
        migrations.AlterUniqueTogether(
            name="pagegrouppage",
            unique_together={("page_group", "order")},
        ),
        migrations.AddConstraint(
            model_name="documentconfirmation",
            constraint=models.UniqueConstraint(
                fields=("session", "component_id"), name="unique_document_confirmation"
            ),
        ),
        migrations.AlterUniqueTogether(
            name="playliststimulus",
            unique_together={("playlist", "order")},
        ),
        migrations.AddConstraint(
            model_name="session",
            constraint=models.UniqueConstraint(
                fields=("subject", "phase"), name="unique_session_per_subject_phase"
            ),
        ),
        migrations.AddConstraint(
            model_name="eventsubjectassignment",
            constraint=models.UniqueConstraint(
                condition=models.Q(("group__isnull", True)),
                fields=("event", "subject"),
                name="unique_pool_assignment_per_event",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="eventsubjectassignment",
            unique_together={("event", "subject", "group")},
        ),
        migrations.AddConstraint(
            model_name="triggerevent",
            constraint=models.UniqueConstraint(
                fields=("run", "sequence"), name="unique_event_sequence_per_run"
            ),
        ),
        migrations.AddConstraint(
            model_name="recording",
            constraint=models.UniqueConstraint(
                condition=models.Q(("component__isnull", False)),
                fields=("session", "component"),
                name="unique_recording_per_slot",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="triggergroupdefinition",
            unique_together={("group", "definition")},
        ),
        migrations.AlterUniqueTogether(
            name="triggerhotkeymapping",
            unique_together={("group", "key_code")},
        ),
    ]
