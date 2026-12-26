import array
import math
import random
import struct
import wave
import zlib
from datetime import datetime, timedelta
from io import BytesIO

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentCategory, ComponentType, DeviceInstance, DeviceModel, DeviceModelEEGChannel, EEGChannel,
    Event, EventCategory, EventDeviceModel, EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice,
    EventPageGroup, EventSubjectAssignment, Location, Manufacturer, MetaDataCategory, MetaDataDefinition,
    MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition, MetaDataGroupInstance, Page, PageCategory,
    PageComponent, PageGroup, PageGroupCategory, PageGroupPage, Playlist, PlaylistCategory, PlaylistStimulus,
    PresentationRun, Recording, Session, Stimulus, StimulusCategory, SubjectProfile, SubjectProfileInfo,
    TriggerDefinition, TriggerEvent, TriggerGroup, TriggerGroupCategory, TriggerGroupDefinition, TriggerHotkeyMapping,
    TriggerPair,
)
from eeg_api.services.forms.answer_values import clone_metadata_group_instance, upsert_metadata_values
from eeg_api.services.sessions.snapshots import build_device_snapshot, build_session_snapshot
from eeg_api.services.studies import starter

EVENT_NAME = "Emotionsstudie 2026"
LOCATION_NAME = "EEG-Labor 1"
UNICORN_NAME = starter.UNICORN
UNICORN_CHANNELS = list(starter.UNICORN_CHANNELS)
UDP_TARGET = "127.0.0.1:1000"

GROUP_A = "Gruppe A"
GROUP_B = "Gruppe B"
PHASE_EMOTION = "Termin Emotion"
PHASE_NEUTRAL = "Termin Neutral"

PAGE_WELCOME = "Begrüßung"
PAGE_QUESTIONNAIRE = "Fragebogen vor der Messung"
PAGE_UPLOAD = "EEG-Aufnahme hochladen"

COMP_WELCOME = "Begrüßungstext"
COMP_QUESTIONNAIRE = "Fragebogen vor der Messung (Formular)"
COMP_STAFF_NOTE = "Hinweis für das Studienteam"
COMP_UPLOAD = "EEG-Upload"

MD_GROUP = "Fragebogen vor der Messung"
MD_SLEEP = "Schlaf letzte Nacht (Stunden)"
MD_COFFEE = "Heute schon Koffein getrunken?"
MD_MOOD = "Aktuelle Stimmung (1 bis 10)"
MD_NOTES = "Bemerkungen"
MD_DEFINITIONS = [
    (MD_SLEEP, MetaDataDefinition.DataType.FLOAT, "In Stunden, z. B. 7,5", {'min_value': 0, 'max_value': 24}),
    (MD_COFFEE, MetaDataDefinition.DataType.BOOLEAN, "Kaffee, Tee, Energydrink oder Cola", {}),
    (MD_MOOD, MetaDataDefinition.DataType.INTEGER, "1 = sehr schlecht, 10 = sehr gut", {'min_value': 1, 'max_value': 10}),
    (MD_NOTES, MetaDataDefinition.DataType.STRING, "Alles, was das Studienteam wissen sollte", {}),
]

STIM_FIXATION = "Fixationskreuz"
STIM_SOUND = "Entspannungsklang"
FACES = [
    ("Gesicht fröhlich 1", "happy", 0),
    ("Gesicht fröhlich 2", "happy", 1),
    ("Gesicht traurig 1", "sad", 0),
    ("Gesicht traurig 2", "sad", 1),
    ("Gesicht neutral 1", "neutral", 0),
    ("Gesicht neutral 2", "neutral", 1),
    ("Gesicht neutral 3", "neutral", 2),
    ("Gesicht neutral 4", "neutral", 3),
]
FACE_TRIGGER_CODES = {"happy": "11", "sad": "12", "neutral": "13"}
FACE_DURATION_S = 4.0
FIXATION_DURATION_S = 2.0
SOUND_DURATION_S = 10.0
TRANSITION_S = 0.5

PLAYLIST_EMOTION = "Emotionale Bilder"
PLAYLIST_NEUTRAL = "Neutrale Bilder"
PLAYLIST_REST = "Ruhephase (Audio)"
PLAYLISTS = {
    PLAYLIST_EMOTION: [STIM_FIXATION, "Gesicht fröhlich 1", STIM_FIXATION, "Gesicht traurig 1",
                       STIM_FIXATION, "Gesicht fröhlich 2", STIM_FIXATION, "Gesicht traurig 2"],
    PLAYLIST_NEUTRAL: [STIM_FIXATION, "Gesicht neutral 1", STIM_FIXATION, "Gesicht neutral 2",
                       STIM_FIXATION, "Gesicht neutral 3", STIM_FIXATION, "Gesicht neutral 4"],
    PLAYLIST_REST: [STIM_SOUND],
}
PLAYLIST_FOR_PHASE = {PHASE_EMOTION: PLAYLIST_EMOTION, PHASE_NEUTRAL: PLAYLIST_NEUTRAL}

TRIGGER_GROUP = "Emotionsstudie: Standard"
TRIGGERS = [
    ("start", "Stimulus Start", "1"),
    ("end", "Stimulus Ende", "2"),
    ("transitionStart", "Übergang Start", "3"),
    ("transitionEnd", "Übergang Ende", "4"),
    ("pauseStart", "Pause Start", "5"),
    ("pauseEnd", "Pause Ende", "6"),
    ("marker", "Manuelle Markierung", "9"),
]
TRIGGER_PAIRS = [
    ("Stimulus (Emotionsstudie)", "start", "end"),
    ("Übergang (Emotionsstudie)", "transitionStart", "transitionEnd"),
    ("Pause (Emotionsstudie)", "pauseStart", "pauseEnd"),
]
HOTKEYS = [("m", "marker")]
ROLES = {"start": "start", "end": "end", "transition_start": "transitionStart", "transition_end": "transitionEnd",
         "pause_start": "pauseStart", "pause_end": "pauseEnd"}

SUBJECTS = [
    ("P-001", "Anna", "Becker", "1998-03-14", "F", GROUP_A),
    ("P-002", "Lukas", "Schmidt", "1996-11-02", "M", GROUP_B),
    ("P-003", "Max", "Weber", "1999-06-21", "M", GROUP_B),
    ("P-004", "Mia", "Wagner", "2000-07-27", "F", GROUP_A),
    ("P-005", "Jonas", "Koch", "1995-01-19", "M", GROUP_A),
    ("P-006", "Lea", "Schulz", "1999-05-08", "F", GROUP_B),
    ("P-007", "Noah", "Fischer", "1997-09-30", "M", None),
    ("P-008", "Emma", "Wolf", "2001-02-11", "F", None),
]

PAST_SESSIONS = [
    ("P-001", GROUP_A, PHASE_EMOTION, "2026-10-21 13:30",
     {MD_SLEEP: 6.0, MD_COFFEE: True, MD_MOOD: 6, MD_NOTES: "Keine"}, True, {"Fp1": "NOISY"}),
    ("P-003", GROUP_B, PHASE_NEUTRAL, "2026-10-22 09:10",
     {MD_SLEEP: 7.5, MD_COFFEE: False, MD_MOOD: 7, MD_NOTES: "Trägt Kontaktlinsen"}, True, {}),
    ("P-002", GROUP_B, PHASE_NEUTRAL, "2026-10-23 10:45",
     {MD_SLEEP: 8.0, MD_COFFEE: False, MD_MOOD: 8, MD_NOTES: "Keine"}, True, {}),
    ("P-004", GROUP_A, PHASE_EMOTION, "2026-10-27 15:00",
     {MD_SLEEP: 5.5, MD_COFFEE: True, MD_MOOD: 5, MD_NOTES: "Etwas müde"}, False, {}),
]

PAGE_NAMES = [PAGE_WELCOME, PAGE_QUESTIONNAIRE, PAGE_UPLOAD]
COMPONENT_NAMES = [COMP_WELCOME, COMP_QUESTIONNAIRE, COMP_STAFF_NOTE, COMP_UPLOAD]
OWNED_CATEGORY_NAMES = {
    "Studie", "Fragebogen", "Probandenangabe", "Gesichter", "Fixation", "Klänge", "Bilder",
    "Messtermin", "Automatisch und manuell",
}

WELCOME_HTML = (
    "<h2>Willkommen zur Emotionsstudie</h2>"
    "<p>Vielen Dank, dass Sie heute teilnehmen!</p>"
    "<p>Gleich sehen Sie eine kurze Folge von Gesichtern und Kreuzen auf dem Bildschirm. "
    "Bitte schauen Sie entspannt auf die Mitte und bewegen Sie sich möglichst wenig.</p>"
    "<p>Der Termin dauert etwa 20 Minuten. Sie können jederzeit eine Pause machen oder abbrechen.</p>"
)
STAFF_NOTE_HTML = (
    "<p><strong>Für das Studienteam:</strong> Stoppen Sie nach der Präsentation "
    "die Aufnahme im Unicorn Recorder und laden Sie die CSV-Datei hier hoch.</p>"
)


class Command(BaseCommand):
    help = "Legt die Demostudie 'Emotionsstudie 2026' mit Probanden, Terminen und Beispieldaten an."

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help="Vorhandene Demodaten löschen und neu anlegen.")
        parser.add_argument('--delete', action='store_true',
                            help="Nur die Demodaten löschen.")

    def handle(self, *args, **options):
        if options['reset'] and options['delete']:
            raise CommandError("Bitte entweder --reset oder --delete angeben, nicht beides.")

        self.tz = timezone.get_current_timezone()
        self.rng = random.Random(2026)

        exists = Event.objects.filter(name=EVENT_NAME).exists()

        if options['delete'] or options['reset']:
            with transaction.atomic():
                self._delete_demo()
            self.stdout.write(self.style.SUCCESS("Demodaten gelöscht.") if exists
                              else f"Keine Beispielstudie '{EVENT_NAME}' gefunden (Reste wurden entfernt).")
            if options['delete']:
                return
        elif exists:
            self.stdout.write(self.style.WARNING(
                f"Die Beispielstudie '{EVENT_NAME}' gibt es schon. Es wurde nichts geändert.\n"
                "Neu anlegen mit:  python manage.py demo_data --reset"
            ))
            return

        collisions = self._collisions()
        if collisions:
            raise CommandError(
                "Diese Namen gibt es in der Datenbank schon, sie gehören aber nicht zur Beispielstudie:\n  "
                + "\n  ".join(collisions)
                + "\nDie Beispielstudie wurde nicht angelegt, damit keine eigenen Daten übernommen oder später "
                  "mitgelöscht werden. Bitte benennen Sie diese Einträge um und versuchen Sie es noch einmal."
            )

        self.written_files = []
        try:
            with transaction.atomic():
                self._create_demo()
        except Exception:
            for field_file in self.written_files:
                try:
                    field_file.storage.delete(field_file.name)
                except OSError:
                    pass
            raise
        self._print_summary()

    def _collisions(self):
        checks = [
            (Stimulus, 'name', [STIM_FIXATION, STIM_SOUND] + [face[0] for face in FACES], "Stimulus"),
            (Playlist, 'name', list(PLAYLISTS), "Playlist"),
            (TriggerGroup, 'name', [TRIGGER_GROUP], "Markergruppe"),
            (TriggerPair, 'name', [pair[0] for pair in TRIGGER_PAIRS], "Markerpaar"),
            (TriggerDefinition, 'name', [trigger[1] for trigger in TRIGGERS], "Marker"),
            (SubjectProfile, 'identifier', [subject[0] for subject in SUBJECTS], "Proband"),
            (MetaDataGroup, 'name', [MD_GROUP], "Formular"),
            (MetaDataDefinition, 'name', [definition[0] for definition in MD_DEFINITIONS], "Frage"),
            (PageGroup, 'name', [PHASE_EMOTION, PHASE_NEUTRAL], "Termin"),
            (Page, 'name', [PAGE_WELCOME, PAGE_QUESTIONNAIRE, PAGE_UPLOAD], "Seite"),
            (Component, 'name', [COMP_WELCOME, COMP_QUESTIONNAIRE, COMP_STAFF_NOTE, COMP_UPLOAD], "Baustein"),
            (Location, 'name', [LOCATION_NAME], "Standort"),
        ]
        found = []
        for model, field, names, label in checks:
            for value in model.objects.filter(**{f"{field}__in": names}).values_list(field, flat=True):
                found.append(f"{label}: {value}")
        return found

    def _remember_file(self, obj):
        self.written_files.append(obj.file)
        return obj

    def _local(self, text):
        return timezone.make_aware(datetime.strptime(text, "%Y-%m-%d %H:%M"), self.tz)

    @staticmethod
    def _category(model, names):
        for name in names:
            found = model.objects.filter(name=name).first()
            if found:
                return found
        return model.objects.create(name=names[0])

    @staticmethod
    def _backdate(obj, when):
        type(obj).objects.filter(pk=obj.pk).update(created_at=when, changed_at=when)

    def _try_delete(self, obj, label):
        try:
            with transaction.atomic():
                obj.delete()
            return True
        except ProtectedError:
            self.stdout.write(self.style.WARNING(f"  Behalten (wird noch verwendet): {label} '{obj}'"))
            return False

    def _delete_demo(self):
        self._delete_study()
        self._delete_pages()
        self._delete_forms()
        self._delete_stimuli()
        self._delete_markers()
        self._delete_unused(SubjectProfile.objects.filter(identifier__in=[subject[0] for subject in SUBJECTS]), "Proband",
                            lambda subject: subject.event_assignments.exists() or subject.sessions.exists())
        self._delete_unused(Location.objects.filter(name=LOCATION_NAME), "Standort",
                            lambda location: location.events.exists() or location.sessions.exists())
        self._delete_categories()

    def _delete_unused(self, objects, label, is_used):
        for entry in objects:
            if not is_used(entry):
                self._try_delete(entry, label)

    def _delete_study(self):
        event = Event.objects.filter(name=EVENT_NAME).first()
        if event:
            sessions = Session.objects.filter(phase__event_group__event=event)
            Recording.objects.filter(session__in=sessions).delete()
            sessions.delete()
            event.delete()

    def _delete_pages(self):
        pages, components = set(), set()
        for page_group in PageGroup.objects.filter(name__in=[PHASE_EMOTION, PHASE_NEUTRAL]):
            if not page_group.events.exists():
                pages.update(page_group.pages.filter(name__in=PAGE_NAMES))
                self._try_delete(page_group, "Termin")
        pages.update(Page.objects.filter(name__in=PAGE_NAMES, page_groups__isnull=True))
        components.update(Component.objects.filter(name__in=COMPONENT_NAMES, pages__isnull=True))
        for page in pages:
            if not page.page_groups.exists():
                components.update(page.components.filter(name__in=COMPONENT_NAMES))
                self._try_delete(page, "Seite")
        self._delete_unused(components, "Baustein", lambda component: component.pages.exists())

    def _delete_forms(self):
        for form in MetaDataGroup.objects.filter(name=MD_GROUP):
            questions = list(form.definitions.filter(name__in=[definition[0] for definition in MD_DEFINITIONS]))
            if self._try_delete(form, "Formular"):
                self._delete_unused(questions, "Frage", lambda question: question.groups.exists())

    def _delete_stimuli(self):
        Playlist.objects.filter(name__in=list(PLAYLISTS)).delete()
        for stimulus in Stimulus.objects.filter(name__in=[STIM_FIXATION, STIM_SOUND, *(face[0] for face in FACES)]):
            if stimulus.playlists.exists():
                self.stdout.write(self.style.WARNING(f"  Behalten (in einer eigenen Playlist): Stimulus '{stimulus}'"))
            else:
                self._try_delete(stimulus, "Stimulus")

    def _delete_markers(self):
        self._delete_unused(TriggerGroup.objects.filter(name=TRIGGER_GROUP), "Markergruppe", lambda group: False)
        TriggerPair.objects.filter(name__in=[pair[0] for pair in TRIGGER_PAIRS]).delete()
        for _key, name, character in TRIGGERS:
            self._delete_unused(TriggerDefinition.objects.filter(name=name, trigger_character=character), "Marker",
                                lambda marker: marker.trigger_groups.exists())

    @staticmethod
    def _delete_categories():
        for model in (EventCategory, MetaDataGroupCategory, MetaDataCategory, StimulusCategory,
                      PlaylistCategory, PageCategory, PageGroupCategory, TriggerGroupCategory):
            for category in model.objects.filter(name__in=OWNED_CATEGORY_NAMES):
                try:
                    with transaction.atomic():
                        category.delete()
                except ProtectedError:
                    pass

    def _create_demo(self):
        self._create_master_data()
        self._create_questionnaire()
        self._create_pages()
        self._create_stimuli_and_playlists()
        self._create_triggers()
        self._create_event()
        self._create_subjects()
        self._create_past_sessions()

    def _create_master_data(self):
        self.ct = {}
        for identifier, name in (("TEXT_BLOCK", "Text"), ("METADATA_FORM", "Questionnaire"),
                                 ("RECORDING_UPLOAD", "Recording Upload"), ("DEVICE_SETUP", "Device Setup")):
            self.ct[identifier], _ = ComponentType.objects.get_or_create(
                identifier=identifier, defaults={'name': name})

        self.location, _ = Location.objects.get_or_create(
            name=LOCATION_NAME,
            defaults={'description': "Abgedunkelter Messraum mit Monitor, Laborlaptop und Unicorn-Headset."},
        )

        self.unicorn = DeviceModel.objects.filter(name=UNICORN_NAME).first()
        if self.unicorn is None:
            gtec, _ = Manufacturer.objects.get_or_create(name=starter.UNICORN_MAKER)
            self.unicorn = DeviceModel.objects.create(name=UNICORN_NAME, manufacturer=gtec, is_eeg=True)
            for position, channel_name in enumerate(UNICORN_CHANNELS, start=1):
                channel, _ = EEGChannel.objects.get_or_create(name=channel_name)
                DeviceModelEEGChannel.objects.create(device_model=self.unicorn, eeg_channel=channel, position=position)
        self.channels = list(
            DeviceModelEEGChannel.objects.filter(device_model=self.unicorn)
            .values_list('eeg_channel__name', flat=True)
        ) or UNICORN_CHANNELS

    def _create_questionnaire(self):
        input_cat = self._category(MetaDataCategory, ["Probandenangabe", "Subject Input"])
        self.md_group = MetaDataGroup.objects.create(
            name=MD_GROUP,
            category=self._category(MetaDataGroupCategory, ["Fragebogen", "Questionnaire"]),
            description="Bitte vor jeder Messung ausfüllen.",
        )
        self.md_defs = {}
        for order, (name, data_type, description, limits) in enumerate(MD_DEFINITIONS, start=1):
            definition = MetaDataDefinition.objects.create(
                name=name, expected_data_type=data_type, description=description, category=input_cat, **limits)
            MetaDataGroupDefinition.objects.create(group=self.md_group, definition=definition, order=order,
                                                   is_required=name != MD_NOTES)
            self.md_defs[name] = definition

    def _create_pages(self):
        standard = self._category(ComponentCategory, ["Standard"])

        def component(name, type_identifier, parameter, description):
            return Component.objects.create(
                name=name, component_type=self.ct[type_identifier], parameter=parameter,
                description=description, category=standard)

        welcome = component(COMP_WELCOME, "TEXT_BLOCK", {"text": WELCOME_HTML},
                            "Begrüßung und Ablauf für die Probanden")
        form = component(COMP_QUESTIONNAIRE, "METADATA_FORM",
                         {"metadata_group_id": self.md_group.id, "show_title": True},
                         "Zeigt den Fragebogen vor der Messung")
        staff_note = component(COMP_STAFF_NOTE, "TEXT_BLOCK", {"text": STAFF_NOTE_HTML},
                               "Kurze Anleitung für das Team")
        upload = component(COMP_UPLOAD, "RECORDING_UPLOAD", {},
                           "Zum Hochladen der EEG-Aufnahme")
        self.upload_component = upload

        info_cat = self._category(PageCategory, ["Information"])
        quest_cat = self._category(PageCategory, ["Fragebogen", "Questionnaire"])

        def page(name, scope, category, description, components):
            p = Page.objects.create(name=name, scope=scope, category=category, description=description)
            for order, component in enumerate(components, start=1):
                PageComponent.objects.create(page=p, component=component, order=order)
            return p

        pages = [
            page(PAGE_WELCOME, Page.Scope.ALL, info_cat, "Erste Seite jedes Termins", [welcome]),
            page(PAGE_QUESTIONNAIRE, Page.Scope.ALL, quest_cat, "Kurzer Fragebogen vor der Messung", [form]),
            page(PAGE_UPLOAD, Page.Scope.ADMIN, None, "Nur für das Studienteam sichtbar", [staff_note, upload]),
        ]

        phase_cat = self._category(PageGroupCategory, ["Messtermin"])
        self.page_groups = {}
        for name, description in (
            (PHASE_EMOTION, "Messtermin mit emotionalen Gesichtern (fröhlich und traurig)"),
            (PHASE_NEUTRAL, "Messtermin mit neutralen Gesichtern"),
        ):
            page_group = PageGroup.objects.create(name=name, category=phase_cat, description=description)
            for order, p in enumerate(pages, start=1):
                PageGroupPage.objects.create(page_group=page_group, page=p, order=order)
            self.page_groups[name] = page_group

    def _create_stimuli_and_playlists(self):
        faces_cat = self._category(StimulusCategory, ["Gesichter"])
        fixation_cat = self._category(StimulusCategory, ["Fixation"])
        sound_cat = self._category(StimulusCategory, ["Klänge", "Music"])

        self.stimuli = {}
        self.stimuli[STIM_FIXATION] = Stimulus.objects.create(
            name=STIM_FIXATION, type='CUSTOM', description="+", duration=FIXATION_DURATION_S,
            category=fixation_cat)
        for name, mood, variant in FACES:
            png = _face_png(mood, variant)
            self.stimuli[name] = self._remember_file(Stimulus.objects.create(
                name=name, type='IMAGE', duration=FACE_DURATION_S, category=faces_cat,
                trigger_code=FACE_TRIGGER_CODES[mood],
                file=ContentFile(png, name=f"demo_{_slug(name)}.png")))
        self.stimuli[STIM_SOUND] = self._remember_file(Stimulus.objects.create(
            name=STIM_SOUND, type='AUDIO', duration=SOUND_DURATION_S, category=sound_cat,
            description="Ruhiger Akkord zum Ankommen",
            file=ContentFile(_sound_wav(SOUND_DURATION_S), name="demo_entspannungsklang.wav")))

        image_cat = self._category(PlaylistCategory, ["Bilder", "Image"])
        audio_cat = self._category(PlaylistCategory, ["Audio"])
        descriptions = {
            PLAYLIST_EMOTION: "Fixationskreuz und fröhliche/traurige Gesichter im Wechsel",
            PLAYLIST_NEUTRAL: "Fixationskreuz und neutrale Gesichter im Wechsel",
            PLAYLIST_REST: "Ein ruhiger Klang zum Ankommen vor der Messung",
        }
        self.playlists = {}
        for name, stimulus_names in PLAYLISTS.items():
            playlist = Playlist.objects.create(
                name=name, description=descriptions[name],
                category=audio_cat if name == PLAYLIST_REST else image_cat)
            for order, stimulus_name in enumerate(stimulus_names, start=1):
                PlaylistStimulus.objects.create(playlist=playlist, stimulus=self.stimuli[stimulus_name], order=order)
            self.playlists[name] = playlist

    def _create_triggers(self):
        self.trigger_group = TriggerGroup.objects.create(
            name=TRIGGER_GROUP,
            category=self._category(TriggerGroupCategory, ["Automatisch und manuell", "Hybrid"]),
            description="Automatische Markierungen für Stimulus, Übergang und Pause, dazu eine manuelle Taste.",
        )
        self.triggers = {}
        for key, name, char in TRIGGERS:
            definition = TriggerDefinition.objects.create(name=name, trigger_character=char)
            TriggerGroupDefinition.objects.create(group=self.trigger_group, definition=definition)
            self.triggers[key] = definition
        self.trigger_group.default_roles = {role: self.triggers[key].id for role, key in ROLES.items()}
        self.trigger_group.save(update_fields=["default_roles"])
        for name, start_key, end_key in TRIGGER_PAIRS:
            TriggerPair.objects.create(name=name, start_trigger=self.triggers[start_key],
                                       end_trigger=self.triggers[end_key])
        for key_code, key in HOTKEYS:
            TriggerHotkeyMapping.objects.create(group=self.trigger_group, definition=self.triggers[key],
                                                key_code=key_code)

    def _create_event(self):
        self.event = Event.objects.create(
            name=EVENT_NAME,
            category=self._category(EventCategory, ["Studie", "Study"]),
            description=(
                "Wie verändern emotionale Gesichter die EEG-Aktivität im Vergleich zu neutralen? "
                "Crossover-Design: Gruppe A sieht zuerst emotionale, Gruppe B zuerst neutrale Bilder."
            ),
            event_start=self._local("2026-10-01 08:00"),
            event_end=self._local("2026-12-18 18:00"),
            location=self.location,
        )
        for page_group in self.page_groups.values():
            EventPageGroup.objects.create(event=self.event, page_group=page_group)

        pool_entry = EventDeviceModel.objects.create(event=self.event, device_model=self.unicorn)

        self.groups = {}
        self.phases = {}
        self.phase_devices = {}
        for name, description, sequence in (
            (GROUP_A, "Erst emotionale, dann neutrale Bilder", [PHASE_EMOTION, PHASE_NEUTRAL]),
            (GROUP_B, "Erst neutrale, dann emotionale Bilder", [PHASE_NEUTRAL, PHASE_EMOTION]),
        ):
            group = EventGroup.objects.create(event=self.event, name=name, description=description)
            self.groups[name] = group
            for order, phase_name in enumerate(sequence, start=1):
                page_group = self.page_groups[phase_name]
                phase = EventGroupPageGroup.objects.create(event_group=group, page_group=page_group, order=order)
                self.phases[(name, phase_name)] = phase
                config = EventGroupPageGroupDevice.objects.create(
                    phase=phase, device_from_pool=pool_entry, expected_channels=list(self.channels))
                if self.unicorn.default_settings:
                    config.metadata_instance = clone_metadata_group_instance(
                        source_instance=self.unicorn.default_settings,
                        target_object=config,
                        creation_source=MetaDataGroupInstance.CreationSource.DEVICE_PHASE,
                    )
                    config.save()
                self.phase_devices[(name, phase_name)] = config

    def _create_subjects(self):
        self.subjects = {}
        for identifier, firstname, lastname, birthday, gender, group_name in SUBJECTS:
            subject = SubjectProfile.objects.create(
                identifier=identifier, firstname=firstname, lastname=lastname,
                birthday=datetime.strptime(birthday, "%Y-%m-%d").date(), gender=gender,
            )
            self.subjects[identifier] = subject
            EventSubjectAssignment.objects.create(
                event=self.event, subject=subject,
                group=self.groups[group_name] if group_name else None)

        SubjectProfileInfo.objects.create(
            subject=self.subjects["P-003"], title="Sehhilfe",
            description="Trägt Kontaktlinsen, Bildschirm in normalem Abstand gut lesbar.",
        )

    def _create_past_sessions(self):
        session_ct = ContentType.objects.get_for_model(Session)
        self.created_sessions = []

        for identifier, group_name, phase_name, start, answers, measured, channel_issues in PAST_SESSIONS:
            started = self._local(start)
            session = Session.objects.create(
                subject=self.subjects[identifier], phase=self.phases[(group_name, phase_name)],
                start_datetime=started, location=self.location)
            session.snapshot = build_session_snapshot(session)
            session.save(update_fields=['snapshot'])
            self._backdate(session, started)

            instance = MetaDataGroupInstance.objects.create(
                group=self.md_group, content_type=session_ct, object_id=session.id,
                creation_source=MetaDataGroupInstance.CreationSource.COMPONENT)
            upsert_metadata_values(instance, [
                {'definition_id': self.md_defs[name].id, 'value': value}
                for name, value in answers.items()
            ], definition_key='definition_id')
            self._backdate(instance, started + timedelta(minutes=3))

            if measured:
                self._create_measurement(session, group_name, phase_name, started, channel_issues)
            self.created_sessions.append((identifier, phase_name, measured))

    def _create_measurement(self, session, group_name, phase_name, started, channel_issues):
        config = self.phase_devices[(group_name, phase_name)]
        channels = list(config.expected_channels)
        issues = {(channel if channel in channels else channels[-1]): state for channel, state in channel_issues.items()}
        final_channels = {channel: issues.get(channel, "GOOD") for channel in channels}
        device = DeviceInstance.objects.create(
            session=session, device_model=self.unicorn, phase_config=config, final_channels=final_channels,
            device_snapshot=build_device_snapshot(self.unicorn, config))
        if config.metadata_instance:
            device.metadata_overwrite_instance = clone_metadata_group_instance(
                config.metadata_instance, device,
                creation_source=MetaDataGroupInstance.CreationSource.DEVICE_INSTANCE)
            device.save()
        self._backdate(device, started + timedelta(minutes=5))

        run_start = started + timedelta(minutes=8)
        run, run_end = self._create_run(session, PLAYLIST_FOR_PHASE[phase_name], run_start)

        subject_id = session.subject.identifier
        eeg = Recording(
            session=session, component=self.upload_component, slot_label=self.upload_component.name,
            recording_type=Recording.RecordingType.EEG, device_instance=device, trigger_group=self.trigger_group,
            description="Synthetische Demoaufnahme (kein echtes EEG)",
            file=ContentFile(_eeg_csv(self.channels, seconds=30, seed=session.id),
                             name=f"{subject_id}_{_slug(phase_name)}_{started:%Y%m%d}.csv"),
        )
        eeg.save()
        self._remember_file(eeg)
        self._backdate(eeg, run_end + timedelta(minutes=2))

    def _create_run(self, session, playlist_name, run_start):
        playlist = self.playlists[playlist_name]
        items = [link.stimulus for link in PlaylistStimulus.objects.filter(playlist=playlist)
                 .select_related('stimulus').order_by('order')]
        start_char = self.triggers['start'].trigger_character
        end_char = self.triggers['end'].trigger_character
        trans_start_char = self.triggers['transitionStart'].trigger_character
        trans_end_char = self.triggers['transitionEnd'].trigger_character

        run_settings = {
            "autoTransition": True,
            "transitionTimeS": TRANSITION_S,
            "blackscreen": False,
            "photodiode": True,
            "pauseEnabled": True,
            "hotkeysEnabled": True,
            "roles": {
                "start": start_char,
                "end": end_char,
                "transitionStart": trans_start_char,
                "transitionEnd": trans_end_char,
                "pauseStart": self.triggers['pauseStart'].trigger_character,
                "pauseEnd": self.triggers['pauseEnd'].trigger_character,
            },
            "stimuli": [{"id": item.id, "name": item.name, "type": item.type, "duration": item.duration,
                         "trigger_code": item.trigger_code} for item in items],
        }
        run = PresentationRun.objects.create(
            session=session, playlist=playlist, trigger_group=self.trigger_group,
            playlist_name=playlist.name, settings=run_settings, udp_target=UDP_TARGET,
            status=PresentationRun.Status.RUNNING, started_at=run_start)

        events = []

        def log(elapsed, message, code=None):
            client_time = run_start + timedelta(seconds=elapsed)
            entry = TriggerEvent(
                run=run, sequence=len(events) + 1, message=message, client_time=client_time,
                run_elapsed_s=round(elapsed, 4))
            if code is not None:
                roundtrip = round(self.rng.uniform(0.8, 1.4), 2)
                entry.kind = TriggerEvent.Kind.TRIGGER
                entry.trigger_value = code
                entry.status = 'confirmed'
                entry.roundtrip_ms = roundtrip
                entry.engine_wall_ns = str(int(client_time.timestamp() * 1_000_000) * 1000
                                           + int(roundtrip * 500_000))
            else:
                entry.kind = TriggerEvent.Kind.EVENT
            events.append(entry)

        def frame():
            return self.rng.uniform(0.0, 0.016)

        elapsed = 0.0
        log(elapsed, f"Durchlauf gestartet: {playlist.name}")
        last = len(items) - 1
        for index, stimulus in enumerate(items):
            elapsed += self.rng.uniform(0.016, 0.034)
            started_at = elapsed
            code = stimulus.trigger_code or start_char
            log(started_at, f"[Trigger {code}] Start: {stimulus.name}", code)
            duration = stimulus.duration
            transition = min(TRANSITION_S, duration / 2)
            if transition > 0:
                log(started_at + transition + frame(),
                    f"[Trigger {trans_end_char}] Trans End: {stimulus.name}", trans_end_char)
                if index < last:
                    log(started_at + duration - transition + frame(),
                        f"[Trigger {trans_start_char}] Trans Start Next", trans_start_char)
            elapsed = started_at + duration + frame()
            suffix = " (Playlist End)" if index == last else ""
            log(elapsed, f"[Trigger {end_char}] End: {stimulus.name}{suffix}", end_char)
        elapsed += 0.002
        log(elapsed, "Durchlauf erfolgreich abgeschlossen")
        TriggerEvent.objects.bulk_create(events)

        run_end = run_start + timedelta(seconds=elapsed + 1.2)
        run.status = PresentationRun.Status.COMPLETED
        run.ended_at = run_end
        run.save(update_fields=['status', 'ended_at'])
        self._backdate(run, run_start)
        return run, run_end

    def _print_summary(self):
        ok = self.style.SUCCESS
        self.stdout.write(ok(f"\nBeispielstudie '{EVENT_NAME}' angelegt."))
        self.stdout.write(f"  Gruppen:      {GROUP_A} (erst Emotion), {GROUP_B} (erst Neutral)")
        self.stdout.write(f"  Termine:      {PHASE_EMOTION}, {PHASE_NEUTRAL} (je 3 Seiten, Fragebogen mit 4 Fragen)")
        self.stdout.write(f"  Probanden:    {len(SUBJECTS)} (P-007 und P-008 noch ohne Gruppe -> Randomisierung)")
        self.stdout.write(f"  Stimuli:      {len(self.stimuli)}, Playlists: {', '.join(PLAYLISTS)}")
        self.stdout.write(f"  Marker:       Gruppe '{TRIGGER_GROUP}', Taste M = Manuelle Markierung")
        self.stdout.write(f"  Übergang:     automatisch, {TRANSITION_S} s vor Ende / nach Start (Marker 3 und 4)")
        self.stdout.write("  Sitzungen:")
        for identifier, phase_name, measured in self.created_sessions:
            state = "mit Präsentation und EEG-Datei" if measured else "nur Fragebogen (Messung offen)"
            self.stdout.write(f"    {identifier}  {phase_name:<15} {state}")
        self.stdout.write(ok(
            f"\nFür die Live-Demo offen: P-003 Max Weber, {GROUP_B}, {PHASE_EMOTION}.\n"
            f"Playlist dafür: '{PLAYLIST_EMOTION}' (ca. 25 Sekunden)."
        ))


def _slug(text):
    replacements = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", " ": "_", "–": "-"}
    out = []
    for letter in text.lower():
        if letter in replacements:
            out.append(replacements[letter])
        elif letter.isalnum():
            out.append(letter)
    return "".join(out)


def _png_gray(width, height, rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def _face_png(mood, variant, width=640, height=480):
    bg, skin, ink = 110, 222, 35
    rows = [bytearray([bg]) * width for _ in range(height)]

    def ellipse(cx, cy, rx, ry, value):
        for y in range(max(0, int(cy - ry)), min(height, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            half = rx * math.sqrt(1 - dy * dy)
            x0, x1 = max(0, int(cx - half)), min(width - 1, int(cx + half))
            rows[y][x0:x1 + 1] = bytes([value]) * (x1 - x0 + 1)

    def curve(x_from, x_to, y_of_x, thickness, value):
        for x in range(int(x_from), int(x_to) + 1):
            yc = y_of_x(x)
            for y in range(int(yc - thickness / 2), int(yc + thickness / 2) + 1):
                if 0 <= y < height and 0 <= x < width:
                    rows[y][x] = value

    cx, cy = width / 2, height / 2 + 10
    ellipse(cx, cy, 150 + variant * 8, 190 - variant * 6, skin)

    eye_dx, eye_y = 58 + variant * 4, cy - 45
    for side in (-1, 1):
        ellipse(cx + side * eye_dx, eye_y, 15, 19, ink)
        brow_y = eye_y - 38
        tilt = -10 if mood == "sad" else 0
        arch = 8 if mood == "happy" else 0
        x_outer, x_inner = cx + side * (eye_dx + 30), cx + side * (eye_dx - 28)
        x_mid, half = (x_outer + x_inner) / 2, abs(x_inner - x_outer) / 2

        def brow(x, xo=x_outer, xm=x_mid, h=half, by=brow_y):
            return by + tilt * (abs(x - xo) / (2 * h)) - arch * (1 - ((x - xm) / h) ** 2)
        curve(min(x_outer, x_inner), max(x_outer, x_inner), brow, 6, ink)

    curve(cx - 3, cx + 3, lambda x: cy + 20, 50, 170)

    mouth_y, mouth_w = cy + 85, 75 - variant * 4
    bend = {"happy": 28, "sad": -24, "neutral": 0}[mood]
    curve(cx - mouth_w, cx + mouth_w,
          lambda x: mouth_y + bend * (1 - ((x - cx) / mouth_w) ** 2) - bend / 2, 10, ink)
    return _png_gray(width, height, rows)


def _sound_wav(seconds, rate=22050):
    frequencies = (220.0, 261.63, 329.63)
    total = int(seconds * rate)
    fade = int(1.5 * rate)
    samples = array.array("h")
    for i in range(total):
        t = i / rate
        envelope = min(1.0, i / fade, (total - i) / fade)
        value = sum(math.sin(2 * math.pi * frequency * t) for frequency in frequencies) / len(frequencies)
        samples.append(int(value * envelope * 0.35 * 32767))
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples.tobytes())
    return buffer.getvalue()


def _eeg_csv(channels, seconds=30, rate=250, seed=0):
    rng = random.Random(seed)
    phases = [rng.uniform(0, 2 * math.pi) for _ in channels]
    alpha = [rng.uniform(4, 9) for _ in channels]
    lines = [",".join(list(channels) + ["Counter"])]
    for n in range(int(seconds * rate)):
        t = n / rate
        values = [
            alpha[i] * math.sin(2 * math.pi * 10 * t + phases[i])
            + 2.5 * math.sin(2 * math.pi * 1.2 * t + phases[i] / 2)
            + rng.gauss(0, 3)
            for i in range(len(channels))
        ]
        lines.append(",".join(f"{v:.2f}" for v in values) + f",{n + 1}")
    return ("\n".join(lines) + "\n").encode("utf-8")
