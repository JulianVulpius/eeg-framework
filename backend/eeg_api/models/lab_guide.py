from django.db import models

from .base import AuditBaseModel


class LabGuide(AuditBaseModel):
    title = models.CharField(max_length=200)
    summary = models.CharField(max_length=300, blank=True, default='')
    text = models.TextField()
    published = models.BooleanField(default=True)

    class Meta:
        ordering = ['title', 'id']

    def __str__(self):
        return self.title
