from django.db import models
from django.conf import settings

class AuditBaseModel(models.Model):
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="%(class)s_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="%(class)s_changed"
    )
    changed_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from eeg_api.audit import get_current_user
        user = get_current_user()
        if user is not None:
            if self._state.adding:
                self.created_by = user
            self.changed_by = user
            update_fields = kwargs.get('update_fields')
            if update_fields is not None and 'changed_by' not in update_fields:
                kwargs['update_fields'] = list(update_fields) + ['changed_by']
        super().save(*args, **kwargs)
