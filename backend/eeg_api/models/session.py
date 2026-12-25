from django.db import models

from .base import AuditBaseModel
from .event import EventGroupPageGroup
from .masterdata import Location
from .subject import SubjectProfile


class Session(AuditBaseModel):
    subject = models.ForeignKey(SubjectProfile, on_delete=models.PROTECT, related_name='sessions')
    phase = models.ForeignKey(EventGroupPageGroup, on_delete=models.PROTECT, related_name='sessions')
    start_datetime = models.DateTimeField()
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sessions'
    )
    snapshot = models.JSONField(
        default=dict, blank=True,
        help_text="Frozen copy of the phase content at launch (see services/sessions/snapshots.py)."
    )
    notes = models.TextField(
        blank=True, default='',
        help_text="Free notes of the experimenter (incidents, deviations from the protocol ...)."
    )
    subject_entry = models.BooleanField(
        default=False,
        help_text="The subject fills in the subject pages of this session with their own account "
                  "(\"My data\"); otherwise the experimenter enters everything."
    )
    finished_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When somebody reached the end of the session and finished it."
    )
    take_home = models.JSONField(
        default=dict, blank=True,
        help_text="Questionnaire for at home (iteration 22, services/participants/take_home.py): the key of the files made for "
                  "this session and when a file was made and an answer file was read. Empty: never used."
    )

    class Meta:
        db_table = 'Session'
        constraints = [
            models.UniqueConstraint(fields=['subject', 'phase'], name='unique_session_per_subject_phase'),
        ]

    @property
    def event_group(self):
        return self.phase.event_group

    @property
    def event_group_id(self):
        return self.phase.event_group_id

    @property
    def page_group(self):
        return self.phase.page_group

    @property
    def page_group_id(self):
        return self.phase.page_group_id

    @property
    def event(self):
        return self.phase.event_group.event

    @property
    def event_id(self):
        return self.phase.event_group.event_id

    def __str__(self):
        return (f"Session {self.id}: {self.subject.identifier} - {self.event.name} / "
                f"{self.event_group.name} ({self.page_group.name})")
