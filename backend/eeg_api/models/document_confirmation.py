from django.conf import settings
from django.db import models
from django.utils import timezone


class DocumentConfirmation(models.Model):
    session = models.ForeignKey('eeg_api.Session', on_delete=models.CASCADE, related_name='document_confirmations')
    component_id = models.PositiveIntegerField(help_text="Component id in the session snapshot.")
    repeat = models.PositiveSmallIntegerField(
        default=0, help_text="0 for the first time the component appears in the appointment, 1 for the second ...")
    component_name = models.CharField(max_length=150, blank=True, default='')
    document_name = models.CharField(max_length=255, blank=True, default='')
    confirmed_at = models.DateTimeField(default=timezone.now)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')
    by_subject = models.BooleanField(default=False)

    class Meta:
        db_table = 'DocumentConfirmation'
        ordering = ['confirmed_at', 'id']
        constraints = [
            models.UniqueConstraint(fields=['session', 'component_id', 'repeat'], name='unique_document_confirmation'),
        ]

    def __str__(self):
        return f"{self.document_name or self.component_name} - Session {self.session_id}"
