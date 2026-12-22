from django.db import models

from .base import AuditBaseModel


class AnalysisRecipe(AuditBaseModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    event = models.ForeignKey('Event', on_delete=models.SET_NULL, null=True, blank=True, related_name='analysis_recipes')
    steps = models.JSONField(default=list, blank=True)
    pictures = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['name', 'id']

    def __str__(self):
        return self.name


class AnalysisAddon(AuditBaseModel):
    KINDS = (('source', 'source'), ('step', 'step'), ('recording', 'recording'))

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    kind = models.CharField(max_length=10, choices=KINDS, default='step')
    html = models.TextField()
    checksum = models.CharField(max_length=12, blank=True, default='')
    manifest = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['name', 'id']

    def __str__(self):
        return self.name
