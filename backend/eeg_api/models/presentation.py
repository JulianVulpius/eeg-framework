from django.db import models
from django.utils import timezone

from .base import AuditBaseModel


class PresentationRun(AuditBaseModel):

    class Status(models.TextChoices):
        RUNNING = 'RUNNING', 'Running'
        COMPLETED = 'COMPLETED', 'Completed'
        STOPPED = 'STOPPED', 'Stopped'

    session = models.ForeignKey(
        'eeg_api.Session', on_delete=models.CASCADE, null=True, blank=True,
        related_name='presentation_runs',
        help_text="Session this run belongs to. Empty for test runs."
    )
    playlist = models.ForeignKey('eeg_api.Playlist', on_delete=models.SET_NULL, null=True, blank=True, related_name='runs')
    trigger_group = models.ForeignKey('eeg_api.TriggerGroup', on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='runs')
    playlist_name = models.CharField(max_length=150, blank=True)
    component_id = models.PositiveIntegerField(
        null=True, blank=True, help_text="Component id in the session snapshot; empty: started without a plan.")
    repeat = models.PositiveSmallIntegerField(
        default=0, help_text="0 for the first time the component appears in the appointment, 1 for the second ...")
    settings = models.JSONField(
        default=dict, blank=True,
        help_text="Presentation settings and trigger role assignment at the start of the run."
    )
    udp_target = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'PresentationRun'
        ordering = ['-started_at']

    def __str__(self):
        target = f"Session {self.session_id}" if self.session_id else "test run"
        return f"Run {self.id} ({self.playlist_name or '-'}, {target})"

    def keep_events(self, events):
        for event in events:
            TriggerEvent.objects.update_or_create(run=self, sequence=event['sequence'], defaults=event)

    def end(self, status):
        if self.status == self.Status.RUNNING:
            self.status, self.ended_at = status, timezone.now()
            self.save(update_fields=['status', 'ended_at', 'changed_at'])


class TriggerEvent(models.Model):

    class Kind(models.TextChoices):
        TRIGGER = 'trigger', 'Trigger'
        EVENT = 'event', 'Event'

    run = models.ForeignKey(PresentationRun, on_delete=models.CASCADE, related_name='events')
    sequence = models.PositiveIntegerField(help_text="Position of the entry within the run (1, 2, 3 ...).")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.EVENT)
    trigger_value = models.CharField(max_length=50, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, blank=True)
    client_time = models.DateTimeField(help_text="Browser time when the entry was created (ms precision).")
    run_elapsed_s = models.FloatField(null=True, blank=True)
    roundtrip_ms = models.FloatField(null=True, blank=True)
    engine_wall_ns = models.CharField(max_length=24, blank=True)
    lsl_time = models.FloatField(null=True, blank=True)
    error = models.TextField(blank=True)
    is_warning = models.BooleanField(default=False)

    class Meta:
        db_table = 'TriggerEvent'
        ordering = ['sequence']
        constraints = [
            models.UniqueConstraint(fields=['run', 'sequence'], name='unique_event_sequence_per_run'),
        ]

    def __str__(self):
        return f"Run {self.run_id} #{self.sequence}: {self.message}"
