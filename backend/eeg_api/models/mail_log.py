from django.conf import settings
from django.db import models


class MailLogEntry(models.Model):
    class Status(models.TextChoices):
        SAVED = 'saved', 'Saved as file'
        SENT = 'sent', 'Sent'
        PRINTED = 'printed', 'Printed to console'
        DISABLED = 'disabled', 'Mail is switched off'
        NO_ADDRESS = 'no_address', 'No e-mail address'
        FAILED = 'failed', 'Failed'

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='mail_log')
    to_address = models.CharField(max_length=254, blank=True, default='')
    template = models.CharField(max_length=50)
    language = models.CharField(max_length=5, default='de')
    subject = models.CharField(max_length=255, blank=True, default='')
    body = models.TextField(blank=True, default='')
    status = models.CharField(max_length=20, choices=Status.choices)
    error = models.TextField(blank=True, default='')
    file_name = models.CharField(max_length=255, blank=True, default='')
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')

    class Meta:
        db_table = 'MailLogEntry'
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f"{self.template} -> {self.to_address or '-'} ({self.status})"
