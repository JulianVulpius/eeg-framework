from django.conf import settings
from django.db import models
from django.db.utils import OperationalError, ProgrammingError
from django.utils import timezone

OPTIONAL_MODULES = ('presentation', 'markers', 'biosignals', 'heartrate', 'take_home', 'analysis_builder', 'data_import')


class SystemSettings(models.Model):
    categories_required = models.BooleanField(default=False)
    idle_logout_minutes = models.PositiveIntegerField(default=30)
    max_failed_logins = models.PositiveIntegerField(default=5)
    lock_minutes = models.PositiveIntegerField(default=5)
    logout_on_close = models.BooleanField(default=False)
    audit_retention_days = models.PositiveIntegerField(default=0)
    mail_retention_days = models.PositiveIntegerField(default=0)
    trash_retention_days = models.PositiveIntegerField(default=90)
    trash_counts_from = models.DateField(default=timezone.localdate)
    last_cleanup_at = models.DateTimeField(null=True, blank=True)
    auto_backup = models.BooleanField(default=True)
    auto_backup_days = models.PositiveIntegerField(default=1)
    auto_backup_keep = models.PositiveIntegerField(default=14)
    auto_backup_media = models.BooleanField(default=True)
    password_min_length = models.PositiveIntegerField(default=8)
    password_require_digit = models.BooleanField(default=False)
    password_require_mixed_case = models.BooleanField(default=False)
    password_require_special = models.BooleanField(default=False)
    username_min_length = models.PositiveIntegerField(default=3)
    lab_networks = models.JSONField(default=list, blank=True)
    participant_entrance = models.BooleanField(default=False)
    entrance_address = models.CharField(max_length=200, blank=True, default='')
    invitation_address = models.CharField(max_length=200, blank=True, default='')
    display_defaults = models.JSONField(default=dict, blank=True)
    bands_from_masterdata = models.BooleanField(default=False)
    hidden_modules = models.JSONField(default=list, blank=True)
    changed_at = models.DateTimeField(auto_now=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')

    class Meta:
        db_table = 'SystemSettings'

    def __str__(self):
        return 'System settings'

    @classmethod
    def load(cls):
        obj = cls.objects.filter(pk=1).first()
        if obj is None:
            obj, _created = cls.objects.get_or_create(pk=1)
        return obj

    def public(self):
        return {'categories_required': self.categories_required, 'idle_logout_minutes': self.idle_logout_minutes,
                'hidden_modules': [module for module in (self.hidden_modules or []) if module in OPTIONAL_MODULES]}

    def password_rules(self):
        return {'min_length': self.password_min_length, 'require_digit': self.password_require_digit,
                'require_mixed_case': self.password_require_mixed_case,
                'require_special': self.password_require_special, 'username_min_length': self.username_min_length}

    @classmethod
    def public_or_defaults(cls):
        try:
            return cls.load().public()
        except (OperationalError, ProgrammingError):
            return {'categories_required': False, 'idle_logout_minutes': 30, 'hidden_modules': []}
