from django.conf import settings
from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True)
    key = models.SlugField(max_length=50, unique=True, null=True, blank=True,
                           help_text="Set for roles created by the system (admin, study_lead ...).")
    description = models.TextField(blank=True, default='')
    is_admin = models.BooleanField(default=False)
    permissions = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    changed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'Role'
        ordering = ['-is_admin', 'name']

    def __str__(self):
        return self.name


class UserProfile(models.Model):

    class Language(models.TextChoices):
        DE = 'de', 'Deutsch'
        EN = 'en', 'English'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    roles = models.ManyToManyField(Role, blank=True, related_name='profiles')
    role_valid_until = models.JSONField(default=dict, blank=True,
                                        help_text="{role id: 'YYYY-MM-DD'} - a role ends after that day.")
    must_change_password = models.BooleanField(default=False)
    language = models.CharField(max_length=5, choices=Language.choices, default=Language.DE)
    kiosk_pin = models.CharField(max_length=128, blank=True, default='',
                                 help_text="Hashed PIN to leave the subject mode (Django password hasher).")
    failed_logins = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    tutorial = models.JSONField(default=dict, blank=True)
    preferences = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'UserProfile'

    def __str__(self):
        return f"Profile of {self.user}"
