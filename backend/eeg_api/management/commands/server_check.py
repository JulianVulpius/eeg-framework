from collections import defaultdict

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from eeg_api.services.system import server_link

TEXTS = {
    'host': ('Der Datenbankserver {host} antwortet nicht (Port {port}). Ist er eingeschaltet und im selben Netz?',
             'The database server {host} does not answer (port {port}). Is it switched on and in the same network?'),
    'password': ('Der Datenbankserver {host} lehnt Benutzer oder Passwort ab ({user}).',
                 'The database server {host} refuses the user or the password ({user}).'),
    'access': ('Der Datenbankserver {host} lässt diesen Rechner nicht zu (Datei pg_hba.conf).',
               'The database server {host} does not admit this computer (file pg_hba.conf).'),
    'database': ('Auf dem Server {host} gibt es die Datenbank {name} nicht.',
                 'There is no database {name} on the server {host}.'),
    'ssl': ('Der Datenbankserver {host} bietet keine verschlüsselte Verbindung an.',
            'The database server {host} offers no encrypted connection.'),
    'driver': ('Der Treiber für PostgreSQL fehlt. Bitte das Programm neu installieren (Projektordner: setup.bat).',
               'The driver for PostgreSQL is missing. Please install the program again (project folder: setup.bat).'),
    'older': ('Der Server wurde zuletzt mit Version {stored} benutzt. Auf diesem Rechner ist die ältere Version {program} '
              'installiert. Bitte Version {stored} (oder neuer) installieren. Am Server wurde nichts verändert.',
              'The server was last used by version {stored}; this computer has the older version {program}. Please install '
              'version {stored} or newer. Nothing was changed on the server.'),
    'others': ('Dieses Update ({stored} auf {program}) verändert die gemeinsame Datenbank. Das geht erst, wenn das Programm '
               'auf den anderen Rechnern beendet ist: {computers}. Installieren Sie danach dort ebenfalls Version {program}.',
               'This update ({stored} to {program}) changes the shared database. That only works when the program is closed '
               'on the other computers: {computers}. Then install version {program} there too.'),
    'folder': ('Der gemeinsame Ordner für Dateien ist nicht erreichbar: {path}',
               'The shared folder for files cannot be reached: {path}'),
    'folder_missing': ('Der gemeinsame Ordner für Dateien fehlt in den Einstellungen des Servers.',
                       'The shared folder for files is missing in the settings of the server.'),
}
TEXTS['folder_relative'] = TEXTS['folder']


def explain(error):
    german, english = TEXTS.get(error.code, ('{detail}', '{detail}'))
    params = defaultdict(lambda: '?', {'detail': str(error), **error.params})
    texts = [german.format_map(params), english.format_map(params)]
    return texts[::-1] if settings.EEG_DEFAULT_LANGUAGE == 'en' else texts


class Command(BaseCommand):
    help = "Start of the app in server mode: checks connection, shared folder and version, makes the backup before an update."

    def add_arguments(self, parser):
        parser.add_argument('--pending', action='store_true',
                            help='Carry out a change between this computer and a server that was scheduled in the app.')
        parser.add_argument('--local', action='store_true',
                            help='Work with the database of this computer again (the server is gone for good). Copies nothing.')

    def handle(self, *args, **options):
        if options['local']:
            server_link.switch_off()
            self.stdout.write('This computer works with its own database again (from the next start on).')
            return
        if options['pending']:
            if server_link.pending_file().exists():
                server_link.carry_out_pending(log=self.stdout.write)
            return
        if not settings.EEG_SERVER:
            return
        try:
            state, stored = server_link.guard()
            server_link.media_folder(settings.EEG_SERVER['media_root'])
        except server_link.ServerError as exc:
            for line in explain(exc):
                self.stderr.write(line)
            raise SystemExit(1)
        if state == 'update':
            self.stdout.write(f'Update of the shared database: {stored} -> {settings.EEG_VERSION}')
            call_command('backup_data', before_update=stored or 'unbekannt', stdout=self.stdout, stderr=self.stderr)
        self.stdout.write(f"Server {settings.EEG_SERVER['host']}: OK")
