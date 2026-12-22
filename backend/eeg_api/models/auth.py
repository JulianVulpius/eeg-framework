from django.conf import settings
from django.db import models


class Role(models.Model):

    class LoginPlace(models.TextChoices):
        ANYWHERE = 'anywhere', 'Anywhere'
        LAB = 'lab', 'Lab network'
        COMPUTER = 'computer', 'Lab computer'

    name = models.CharField(max_length=100, unique=True)
    key = models.SlugField(max_length=50, unique=True, null=True, blank=True,
                           help_text="Set for roles created by the system (admin, study_lead ...).")
    description = models.TextField(blank=True, default='')
    is_admin = models.BooleanField(default=False)
    permissions = models.JSONField(default=dict, blank=True)
    require_two_factor = models.BooleanField(default=False)
    login_place = models.CharField(max_length=10, choices=LoginPlace.choices, default=LoginPlace.ANYWHERE)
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
    totp_secret = models.CharField(max_length=64, blank=True, default='')
    totp_last_step = models.BigIntegerField(default=0)
    totp_since = models.DateTimeField(null=True, blank=True)
    recovery_codes = models.JSONField(default=list, blank=True)
    external_id = models.CharField(max_length=255, blank=True, default='')
    technical = models.BooleanField(default=False)

    class Meta:
        db_table = 'UserProfile'

    def __str__(self):
        return f"Profile of {self.user}"


class Invitation(models.Model):
    session = models.OneToOneField('eeg_api.Session', on_delete=models.CASCADE, related_name='invitation')
    code = models.CharField(max_length=20, unique=True)
    valid_until = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    first_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'Invitation'

    def __str__(self):
        return f'Invitation of session {self.session_id}'
