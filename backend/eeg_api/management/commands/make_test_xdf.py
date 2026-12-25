from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from eeg_api.models import Session, TriggerEvent
from eeg_api.services.signals.xdf_writer import demo_recording


class Command(BaseCommand):
    help = "Writes a synthetic XDF file (EEG, heart rate, markers) into the LSL folder."

    def add_arguments(self, parser):
        parser.add_argument('--seconds', type=float, default=60.0)
        parser.add_argument('--session', type=int, default=None,
                            help="use the LSL times of this session's triggers as markers")
        parser.add_argument('--no-footer', action='store_true')
        parser.add_argument('--out', default='', help='folder (default: EEG_LSL_INCOMING_DIR)')

    def handle(self, *args, **options):
        folder = Path(options['out'] or settings.EEG_LSL_INCOMING_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        seconds = max(1.0, options['seconds'])
        start, markers, label = 1000.0, None, 'demo'
        if options['session']:
            session = Session.objects.filter(pk=options['session']).select_related('subject').first()
            if session is None:
                raise CommandError(f"session {options['session']} does not exist")
            events = list(TriggerEvent.objects.filter(run__session=session, kind='trigger')
                          .exclude(lsl_time=None).order_by('lsl_time'))
            if not events:
                raise CommandError("this session has no triggers with an LSL time (was pylsl installed in the "
                                   "engine during the presentation?)")
            markers = [(event.lsl_time, event.trigger_value) for event in events]
            start = events[0].lsl_time - 2.0
            seconds = max(seconds, events[-1].lsl_time - start + 2.0)
            label = f"{session.subject.identifier}_session{session.id}"
        data = demo_recording(seconds=seconds, start=start, markers=markers, with_footers=not options['no_footer'])
        path = folder / f"{label}_{datetime.now():%Y%m%d-%H%M%S}.xdf"
        path.write_bytes(data)
        self.stdout.write(self.style.SUCCESS(f"Written: {path} ({len(data) // 1024} KB, {seconds:.0f} s)"))
