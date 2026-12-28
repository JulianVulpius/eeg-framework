from django.db import models

from .base import AuditBaseModel
from .subject import SubjectProfile


class Enrolment(AuditBaseModel):
    event = models.ForeignKey('eeg_api.Event', on_delete=models.CASCADE, related_name='enrolments')
    group = models.ForeignKey('eeg_api.EventGroup', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    code = models.CharField(max_length=20, unique=True)
    valid_until = models.DateTimeField()
    fields = models.JSONField(default=list, blank=True)
    consent_text = models.TextField()
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'Enrolment'

    def __str__(self):
        return f'Enrolment link of {self.event}'


class Registration(models.Model):

    class State(models.TextChoices):
        WAITING = 'waiting', 'Waiting'
        ACCEPTED = 'accepted', 'Accepted'

    enrolment = models.ForeignKey(Enrolment, on_delete=models.CASCADE, related_name='registrations')
    number = models.PositiveIntegerField()
    token_hash = models.CharField(max_length=64, unique=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.WAITING)
    firstname = models.CharField(max_length=150, blank=True, default='')
    lastname = models.CharField(max_length=150, blank=True, default='')
    birthday = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=SubjectProfile.Gender.choices, blank=True, default='')
    consented_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    subject = models.ForeignKey(SubjectProfile, on_delete=models.CASCADE, null=True, blank=True,
                                related_name='registrations')
    session = models.ForeignKey('eeg_api.Session', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    class Meta:
        db_table = 'Registration'
        constraints = [models.UniqueConstraint(fields=['enrolment', 'number'], name='registration_number_once')]

    @property
    def own_session(self):
        return self.session if self.session_id and self.session.subject_id == self.subject_id else None

    def __str__(self):
        return f'Registration {self.number}'
