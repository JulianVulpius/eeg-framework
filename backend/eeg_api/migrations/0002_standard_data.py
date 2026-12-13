from django.db import migrations

COMPONENT_TYPES = [
    ('TEXT_BLOCK', 'Text',
     'A formatted text: a welcome, an instruction, a debriefing.'),
    ('METADATA_FORM', 'Questionnaire',
     'A form (Metadata Group) the subject or the team fills in; the answers are saved with the session.'),
    ('RECORDING_UPLOAD', 'Recording Upload',
     'A slot of the session for the file of a measurement (EEG, heart rate or another recording).'),
    ('DEVICE_SETUP', 'Device Setup',
     'Set up the planned devices of the phase (channel quality, settings) without an upload.'),
    ('MEDIA', 'Media',
     'Shows an image or plays audio / video from the media library.'),
    ('DOCUMENT', 'Document',
     'Shows a document (e.g. a PDF with participant information) from the media library; optionally the reader confirms having read it.'),
    ('GALLERY', 'Gallery',
     'Shows several images from the media library as a grid or a slideshow.'),
    ('ADDON', 'Add-on',
     'Own building block written as one HTML file (e.g. by an AI from the template in the app); runs sealed off in the runner, stores its results like questionnaire answers and may send triggers.'),
]

MODALITIES = [
    ('EEG', 'EEG', 'µV', 'Electroencephalography (usually recorded as a file by the EEG software).'),
    ('HR', 'Heart rate', 'bpm', 'Beats per minute, e.g. from a smartwatch or chest strap.'),
    ('PPG', 'PPG', 'a.u.', 'Photoplethysmography (raw pulse wave of optical sensors).'),
    ('EDA', 'Electrodermal activity', 'µS', 'Skin conductance.'),
    ('RESP', 'Respiration', 'breaths/min', 'Breathing rate.'),
    ('MOTION', 'Motion', 'g', 'Acceleration / movement.'),
    ('EYE', 'Eye tracking', '', 'Gaze or pupil data.'),
    ('OTHER', 'Other', '', 'Any other signal.'),
]

ROLES = [
    ('admin', 'Administrator', True, 'May do everything. Cannot be changed or deleted.',
     {}),
    ('study_lead', 'Studienleitung', False, 'Plans and runs studies, manages subjects, stimuli and forms.',
     {'studies': 'delete', 'sessions': 'delete', 'reports': 'view', 'export': 'view', 'subjects': 'delete', 'stimuli': 'delete', 'triggers': 'delete', 'metadata': 'delete', 'masterdata': 'edit', 'categories': 'edit', 'personal_data': 'edit', 'guides': 'edit', 'analyses': 'edit', 'addons': 'delete', 'biosignals': 'delete', 'import': 'edit'}),
    ('experimenter', 'Versuchsleitung', False, 'Runs sessions, adds subjects, reads everything a session needs.',
     {'studies': 'view', 'sessions': 'edit', 'reports': 'view', 'subjects': 'edit', 'stimuli': 'view', 'triggers': 'view', 'metadata': 'view', 'masterdata': 'view', 'categories': 'view', 'personal_data': 'edit', 'analyses': 'edit', 'addons': 'view', 'biosignals': 'edit', 'import': 'edit'}),
    ('analyst', 'Nur Auswertung', False, 'Reads reports, exports data and builds own analyses; changes no research data.',
     {'studies': 'view', 'reports': 'view', 'export': 'view', 'subjects': 'view', 'stimuli': 'view', 'triggers': 'view', 'metadata': 'view', 'masterdata': 'view', 'categories': 'view', 'analyses': 'edit', 'addons': 'view'}),
]


OLD_DATABASE = ('This database comes from a development version before 1.0. It cannot be '
                'updated: start with an empty data folder (the old one can be kept aside) or keep using the old version.')


def refuse_old_database(apps, schema_editor):
    table = apps.get_model('eeg_api', 'UserProfile')._meta.db_table
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        columns = {column.name for column in connection.introspection.get_table_description(cursor, table)}
    if 'role_valid_until' not in columns:
        raise RuntimeError(OLD_DATABASE)


def seed(apps, schema_editor):
    refuse_old_database(apps, schema_editor)
    ComponentType = apps.get_model('eeg_api', 'ComponentType')
    Modality = apps.get_model('eeg_api', 'Modality')
    Role = apps.get_model('eeg_api', 'Role')
    for identifier, name, description in COMPONENT_TYPES:
        ComponentType.objects.get_or_create(identifier=identifier, defaults={'name': name, 'description': description})
    for identifier, name, unit, description in MODALITIES:
        Modality.objects.get_or_create(identifier=identifier, defaults={'name': name, 'unit': unit, 'description': description})
    for key, name, is_admin, description, permissions in ROLES:
        Role.objects.get_or_create(key=key, defaults={'name': name, 'is_admin': is_admin, 'description': description,
                                                      'permissions': permissions})


class Migration(migrations.Migration):
    dependencies = [('eeg_api', '0001_initial')]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
