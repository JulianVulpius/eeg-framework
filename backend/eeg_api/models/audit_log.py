from django.conf import settings
from django.db import models


class AuditLogEntry(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='audit_entries')
    username = models.CharField(max_length=150, blank=True, default='')
    action = models.CharField(max_length=50, db_index=True)
    target_type = models.CharField(max_length=100, blank=True, default='')
    target_id = models.CharField(max_length=64, blank=True, default='')
    target_label = models.CharField(max_length=255, blank=True, default='')
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = 'AuditLogEntry'
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.username or '-'} {self.action} {self.target_label}"
