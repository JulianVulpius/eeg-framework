from django.core.management.base import BaseCommand
from django.db.utils import OperationalError, ProgrammingError

from eeg_api.models import SystemSettings
from eeg_api.services.participants import enrolment
from eeg_api.services.system import retention


class Command(BaseCommand):
    help = "Removes audit log / outbox entries and trash folders older than the retention in the system settings."

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help="Only show what would be removed.")

    def handle(self, *args, **options):
        try:
            system = SystemSettings.load()
        except (OperationalError, ProgrammingError):
            self.stdout.write("cleanup_logs: database not migrated yet, skipped (run manage.py migrate).")
            return
        if not options['dry_run']:
            forgotten = enrolment.forget_old()
            if forgotten:
                self.stdout.write(f"cleanup_logs: removed {forgotten} registrations that nobody had accepted.")
        if not (system.audit_retention_days or system.mail_retention_days or system.trash_retention_days):
            self.stdout.write("cleanup_logs: no retention set (Administration -> Settings), nothing removed.")
            return
        info = retention.preview(system)
        if options['dry_run']:
            self.stdout.write(f"Would remove {info['audit_entries']} audit log entries and {info['mail_entries']} "
                              f"outbox entries ({info['eml_files']} .eml files), {info['trash_files']} files in the trash.")
            return
        result = retention.apply(system=system, source='command')
        self.stdout.write(self.style.SUCCESS(
            f"cleanup_logs: removed {result['audit_entries']} audit log entries, {result['mail_entries']} outbox "
            f"entries, {result['eml_files']} .eml files and {result['trash_files']} files in the trash" +
            (f" ({result['eml_errors'] + result['trash_left']} files could not be deleted)"
             if result['eml_errors'] or result['trash_left'] else "") + "."))
