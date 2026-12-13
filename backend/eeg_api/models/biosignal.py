from django.db import models

from .base import AuditBaseModel


class Modality(models.Model):
    name = models.CharField(max_length=100, unique=True)
    identifier = models.CharField(max_length=30, unique=True, help_text="Short code, e.g. HR, EDA, RESP.")
    unit = models.CharField(max_length=30, blank=True, help_text="e.g. bpm, µS, mV")
    description = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'Modality'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.unit})" if self.unit else self.name


class BiosignalStream(AuditBaseModel):

    class Clock(models.TextChoices):
        LAPTOP = 'LAPTOP', 'Lab laptop (time of arrival)'
        DEVICE = 'DEVICE', 'Device clock'

    session = models.ForeignKey('eeg_api.Session', on_delete=models.CASCADE, related_name='biosignal_streams')
    modality = models.ForeignKey(Modality, on_delete=models.PROTECT, related_name='streams')
    device_instance = models.ForeignKey(
        'eeg_api.DeviceInstance', on_delete=models.SET_NULL, null=True, blank=True, related_name='biosignal_streams'
    )
    source = models.CharField(max_length=100, blank=True, help_text="Where the data came from, e.g. 'Smartwatch (live)'.")
    unit = models.CharField(max_length=30, blank=True, help_text="Unit at recording time (copied from the modality).")
    clock_reference = models.CharField(max_length=10, choices=Clock.choices, default=Clock.LAPTOP)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'BiosignalStream'
        ordering = ['started_at', 'id']

    def __str__(self):
        return f"{self.modality} - Session {self.session_id} ({self.started_at:%Y-%m-%d %H:%M})"


class BiosignalSample(models.Model):
    stream = models.ForeignKey(BiosignalStream, on_delete=models.CASCADE, related_name='samples')
    timestamp = models.DateTimeField(help_text="Laptop time of arrival.")
    value = models.FloatField()
    device_timestamp = models.FloatField(null=True, blank=True, help_text="Device time in seconds, if sent.")

    class Meta:
        db_table = 'BiosignalSample'
        ordering = ['timestamp', 'id']
        indexes = [models.Index(fields=['stream', 'timestamp'], name='biosignal_stream_time_idx')]
