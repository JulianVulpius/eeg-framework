import re

from django.db import transaction

from eeg_api.models import (
    Component, ComponentType, MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
    MetaDataGroupDefinition, Page, PageComponent, PageGroup, PageGroupPage, TriggerDefinition, TriggerGroup,
    TriggerGroupCategory, TriggerGroupDefinition, TriggerHotkeyMapping,
)
from eeg_api.services.addons import AddonError, clean_addon_parameters, sync_output_form
from eeg_api.services.practice import CAFFEINE

CAFFEINE_EN = ['Coffee', 'Black tea', 'Green tea', 'Mate', 'Energy drink', 'Cola or other soft drink with caffeine',
               'Chocolate or cocoa', 'Caffeine tablets', 'None of these']


def q(de, en, data_type, required=False, after_yes=False, **settings):
    return {'name': {'de': de, 'en': en}, 'type': data_type, 'required': required, 'after_yes': after_yes,
            'settings': settings}


def choices(de, en):
    return {'choices': {'de': de, 'en': en}}


FORMS = {
    'demographics': {
        'name': {'de': 'Vorlage: Soziodemografie', 'en': 'Template: Demographics'},
        'description': {'de': 'Alter, Geschlecht, Händigkeit, Bildung, Muttersprache.',
                        'en': 'Age, gender, handedness, education, first language.'},
        'questions': [
            q('Alter (Jahre)', 'Age (years)', 'INTEGER', True, min_value=16, max_value=110),
            q('Geschlecht', 'Gender', 'CHOICE', True, **choices(['weiblich', 'männlich', 'divers', 'keine Angabe'],
                                                                 ['female', 'male', 'diverse', 'prefer not to say'])),
            q('Händigkeit', 'Handedness', 'CHOICE', True, **choices(['rechts', 'links', 'beidhändig'],
                                                                   ['right', 'left', 'ambidextrous'])),
            q('Höchster Bildungsabschluss', 'Highest level of education', 'CHOICE', False, **choices(
                ['kein Abschluss', 'Hauptschule', 'Realschule', 'Abitur', 'Berufsausbildung', 'Bachelor',
                 'Master oder Diplom', 'Promotion'],
                ['none', 'lower secondary', 'secondary', 'higher secondary', 'vocational training', 'bachelor',
                 'master', 'doctorate'])),
            q('Muttersprache', 'First language', 'STRING', False, max_length=60),
            q('Sehhilfe während der Messung', 'Glasses or lenses during the measurement', 'BOOLEAN'),
        ],
    },
    'day_form': {
        'name': {'de': 'Vorlage: Tagesform vor der Messung', 'en': 'Template: Condition before the measurement'},
        'description': {'de': 'Schlaf, Müdigkeit, Koffein, Mahlzeit, Medikamente.',
                        'en': 'Sleep, tiredness, caffeine, meal, medication.'},
        'questions': [
            q('Schlaf letzte Nacht (Stunden)', 'Sleep last night (hours)', 'FLOAT', True, min_value=0, max_value=24),
            q('Müdigkeit jetzt', 'Tiredness now', 'SCALE', True, min_value=1, max_value=5,
              scale_min_label={'de': 'hellwach', 'en': 'wide awake'}, scale_max_label={'de': 'sehr müde', 'en': 'very tired'}),
            q('Koffein heute', 'Caffeine today', 'MULTI_CHOICE', False, **choices(CAFFEINE, CAFFEINE_EN),
              exclusive_choices={'de': ['Nichts davon'], 'en': ['None of these']}),
            q('Letzte Mahlzeit vor (Stunden)', 'Last meal (hours ago)', 'FLOAT', False, min_value=0, max_value=48),
            q('Medikamente heute', 'Medication today', 'BOOLEAN'),
            q('Welche Medikamente?', 'Which medication?', 'STRING', False, after_yes=True, max_length=200),
        ],
    },
    'after_form': {
        'name': {'de': 'Vorlage: Befinden nach der Messung', 'en': 'Template: How it went'},
        'description': {'de': 'Anstrengung, Konzentration, Unwohlsein, Kommentar.',
                        'en': 'Effort, concentration, discomfort, comment.'},
        'questions': [
            q('Anstrengung', 'Effort', 'SCALE', True, min_value=1, max_value=5,
              scale_min_label={'de': 'gar nicht', 'en': 'not at all'}, scale_max_label={'de': 'sehr', 'en': 'very'}),
            q('Konzentration', 'Concentration', 'SCALE', True, min_value=1, max_value=5,
              scale_min_label={'de': 'schlecht', 'en': 'poor'}, scale_max_label={'de': 'sehr gut', 'en': 'very good'}),
            q('Unwohlsein während der Messung', 'Discomfort during the measurement', 'BOOLEAN'),
            q('Kommentar', 'Comment', 'STRING', False, max_length=500),
        ],
    },
    'eeg_protocol': {
        'name': {'de': 'Vorlage: EEG-Protokoll (Versuchsleitung)', 'en': 'Template: EEG protocol (experimenter)'},
        'description': {'de': 'Für die Versuchsleitung: Kappe, Signal, Raum, Besonderheiten.',
                        'en': 'For the experimenter: cap, signal, room, remarks.'},
        'questions': [
            q('Kappengröße', 'Cap size', 'CHOICE', False, **choices(['S', 'M', 'L'], ['S', 'M', 'L'])),
            q('Signalqualität vor dem Start in Ordnung', 'Signal quality fine before the start', 'BOOLEAN', True),
            q('Raumtemperatur (°C)', 'Room temperature (°C)', 'FLOAT', False, min_value=10, max_value=40),
            q('Störungen während der Messung', 'Disturbances during the measurement', 'STRING', False, max_length=500),
        ],
    },
}

FORMS.update({
    'eeg_conditions': {
        'name': {'de': 'Vorlage: EEG-Vorbedingungen', 'en': 'Template: Before an EEG measurement'},
        'description': {'de': 'Was eine EEG-Messung beeinflussen kann: Erkrankungen, Medikamente, Schreibhand, Sehhilfe, '
                              'Haare, Alkohol und Nikotin.',
                        'en': 'What can influence an EEG measurement: conditions, medication, writing hand, glasses, hair, '
                              'alcohol and nicotine.'},
        'questions': [
            q('Neurologische Erkrankung bekannt (z. B. Epilepsie, Migräne)',
              'Known neurological condition (e.g. epilepsy, migraine)',
              'BOOLEAN', True),
            q('Welche Erkrankung?', 'Which condition?', 'STRING', False, after_yes=True, max_length=200),
            q('Regelmäßige Medikamente', 'Regular medication', 'BOOLEAN', True),
            q('Welche Medikamente regelmäßig?', 'Which regular medication?', 'STRING', False, after_yes=True, max_length=200),
            q('Schreibhand', 'Writing hand', 'CHOICE', True, **choices(['rechts', 'links', 'beide'], ['right', 'left', 'both'])),
            q('Sehhilfe heute', 'Vision aid today', 'CHOICE', False, **choices(['keine', 'Brille', 'Kontaktlinsen'],
                                                                              ['none', 'glasses', 'contact lenses'])),
            q('Haare heute gewaschen und ohne Haarprodukte (Gel, Spray, Öl)',
              'Hair washed today and without hair products (gel, spray, oil)',
              'BOOLEAN'),
            q('Metall am Kopf (z. B. Implantat, Piercing, Haarschmuck)', 'Metal at the head (e.g. implant, piercing, hair clips)',
              'BOOLEAN'),
            q('Alkohol in den letzten 24 Stunden', 'Alcohol in the last 24 hours', 'BOOLEAN'),
            q('Nikotin in den letzten 2 Stunden', 'Nicotine in the last 2 hours', 'BOOLEAN'),
        ],
    },
    'sleep': {
        'name': {'de': 'Vorlage: Schlaf letzte Nacht', 'en': 'Template: Sleep last night'},
        'description': {'de': 'Dauer, Einschlafen, Aufwachen, Qualität und Erholung.',
                        'en': 'Duration, falling asleep, waking up, quality and how rested.'},
        'questions': [
            q('Schlafdauer letzte Nacht (Stunden)', 'Hours of sleep last night', 'FLOAT', True, min_value=0, max_value=24),
            q('Übliche Schlafdauer (Stunden)', 'Usual hours of sleep', 'FLOAT', False, min_value=0, max_value=24),
            q('Einschlafdauer (Minuten)', 'Minutes to fall asleep', 'INTEGER', False, min_value=0, max_value=600),
            q('Wie oft aufgewacht?', 'How often woken up?', 'INTEGER', False, min_value=0, max_value=50),
            q('Schlafqualität', 'Sleep quality', 'SCALE', True, min_value=1, max_value=5,
              scale_min_label={'de': 'sehr schlecht', 'en': 'very poor'}, scale_max_label={'de': 'sehr gut', 'en': 'very good'}),
            q('Erholt beim Aufwachen', 'Rested on waking up', 'SCALE', False, min_value=1, max_value=5,
              scale_min_label={'de': 'gar nicht', 'en': 'not at all'}, scale_max_label={'de': 'völlig', 'en': 'completely'}),
        ],
    },
    'mood': {
        'name': {'de': 'Vorlage: Befinden jetzt (kurz)', 'en': 'Template: How I feel right now (short)'},
        'description': {'de': 'Wie fühlen Sie sich in diesem Moment?',
                        'en': 'How do you feel at this moment?'},
        'questions': [
            q(name_de, name_en, 'SCALE', True, min_value=1, max_value=10,
              scale_min_label={'de': 'gar nicht', 'en': 'not at all'}, scale_max_label={'de': 'sehr', 'en': 'very'})
            for name_de, name_en in (('Entspannt (jetzt)', 'Relaxed (now)'), ('Wohl (jetzt)', 'Comfortable (now)'),
                                     ('Müde (jetzt)', 'Tired (now)'))
        ],
    },
})

CONSENT = {
    'name': {'de': 'Vorlage: Einverständnis', 'en': 'Template: Consent'},
    'text': {
        'de': ('<h2>Einverständniserklärung</h2>'
               '<p><em>Dies ist ein Muster. Bitte ersetzen Sie es durch den Text Ihrer Ethikkommission.</em></p>'
               '<p>Ich wurde über Ziel, Ablauf und Dauer der Studie <strong>[Name der Studie]</strong> informiert. '
               'Die Teilnahme ist freiwillig; ich kann sie jederzeit ohne Angabe von Gründen beenden, ohne dass mir '
               'Nachteile entstehen.</p>'
               '<p>Meine Daten werden pseudonymisiert gespeichert und nur für die Studie ausgewertet. '
               'Ansprechpartner: [Name, E-Mail].</p>'),
        'en': ('<h2>Informed consent</h2>'
               '<p><em>This is a sample. Please replace it with the text of your ethics committee.</em></p>'
               '<p>I was informed about the aim, the course and the duration of the study <strong>[name of the '
               'study]</strong>. Taking part is voluntary; I can stop at any time without giving reasons and without '
               'any disadvantage.</p>'
               '<p>My data is stored under a pseudonym and only analysed for the study. Contact: [name, e-mail].</p>'),
    },
    'question': {'de': 'Ich bin mit der Teilnahme einverstanden', 'en': 'I agree to take part'},
}

TEXTS = [
    ({'de': 'Vorlage: Begrüßung', 'en': 'Template: Welcome'},
     {'de': '<h2>Willkommen!</h2><p>Schön, dass Sie da sind. Auf den nächsten Seiten erklären wir den Ablauf. '
            'Bei Fragen wenden Sie sich jederzeit an die Versuchsleitung.</p>',
      'en': '<h2>Welcome!</h2><p>Thank you for coming. The next pages explain what happens. If you have a question, '
            'ask the experimenter at any time.</p>'}),
    ({'de': 'Vorlage: Instruktion Ruhe-EEG', 'en': 'Template: Instruction resting EEG'},
     {'de': '<h2>Ruhemessung</h2><p>Bitte sitzen Sie entspannt, bewegen Sie sich möglichst wenig und schauen Sie auf '
            'das Kreuz in der Mitte. Wenn die Augen geschlossen bleiben sollen, sagen wir es Ihnen.</p>',
      'en': '<h2>Resting measurement</h2><p>Please sit relaxed, move as little as possible and look at the cross in '
            'the middle. We tell you when to keep your eyes closed.</p>'}),
    ({'de': 'Vorlage: Verabschiedung', 'en': 'Template: Goodbye'},
     {'de': '<h2>Vielen Dank!</h2><p>Die Messung ist beendet. Danke für Ihre Zeit und Ihre Mithilfe.</p>',
      'en': '<h2>Thank you!</h2><p>The measurement is over. Thank you for your time and your help.</p>'}),
]

MARKERS = {
    'name': {'de': 'Vorlage: Standardmarker', 'en': 'Template: Standard markers'},
    'description': {'de': 'Stimulus, Übergang und Pause automatisch, dazu Taste M für eine Markierung von Hand.',
                    'en': 'Stimulus, transition and pause automatically, key M for a manual marker.'},
    'triggers': [
        ('start', 'Stimulus Start', 'Stimulus start', '1', 'start'),
        ('end', 'Stimulus Ende', 'Stimulus end', '2', 'end'),
        ('transition_start', 'Übergang Start', 'Transition start', '3', 'transition_start'),
        ('transition_end', 'Übergang Ende', 'Transition end', '4', 'transition_end'),
        ('pause_start', 'Pause Start', 'Pause start', '5', 'pause_start'),
        ('pause_end', 'Pause Ende', 'Pause end', '6', 'pause_end'),
        ('marker', 'Manuelle Markierung', 'Manual marker', '9', None),
    ],
    'hotkeys': [('m', 'marker')],
}

DISTURBANCE_WORD = {'de': 'Störung', 'en': 'Disturbance'}
DISTURBANCE_MARKERS = {
    'name': {'de': 'Vorlage: Marker mit Störungen', 'en': 'Template: Markers with disturbances'},
    'description': {'de': 'Wie die Standardmarker, dazu Tasten für Störungen: B Bewegung, G Geräusch, V Visuelles, '
                          'S Sonstiges, E Ende der Störung. Die Auswertung kann diese Zeiten auslassen.',
                    'en': 'Like the standard markers, plus keys for disturbances: B movement, G noise, V visual, S other, '
                          'E end of the disturbance. The analysis can leave these times out.'},
    'triggers': MARKERS['triggers'] + [
        ('move', 'Störung: Bewegung', 'Disturbance: movement', '91', None),
        ('noise', 'Störung: Geräusch', 'Disturbance: noise', '92', None),
        ('visual', 'Störung: Visuell', 'Disturbance: visual', '93', None),
        ('other', 'Störung: Sonstiges', 'Disturbance: other', '94', None),
        ('disturbance_end', 'Störung Ende', 'Disturbance end', '99', None),
    ],
    'hotkeys': [('m', 'marker'), ('b', 'move'), ('g', 'noise'), ('v', 'visual'), ('s', 'other'), ('e', 'disturbance_end')],
}
MARKER_PACKS = {'markers': MARKERS, 'disturbance_markers': DISTURBANCE_MARKERS}

PACKS = {
    'demographics': ('form', ('metadata',)),
    'day_form': ('form', ('metadata',)),
    'after_form': ('form', ('metadata',)),
    'eeg_protocol': ('form', ('metadata',)),
    'eeg_conditions': ('form', ('metadata',)),
    'sleep': ('form', ('metadata',)),
    'mood': ('form', ('metadata',)),
    'consent': ('consent', ('metadata', 'studies')),
    'texts': ('texts', ('studies',)),
    'markers': ('markers', ('triggers',)),
    'disturbance_markers': ('markers', ('triggers',)),
}


class TemplateError(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def plain_name(name):
    return re.sub(r'^(Vorlage|Template)(?:: | – )(Experiment:? )?', '', name or '')


def _names(pack_id):
    if pack_id in FORMS:
        return FORMS[pack_id]['name']
    if pack_id == 'consent':
        return CONSENT['name']
    if pack_id == 'texts':
        return TEXTS[0][0]
    return MARKER_PACKS[pack_id]['name']


def is_added(pack_id):
    names = [form for name in _names(pack_id).values() for form in (name, name.replace(': ', ' – ', 1))]
    if pack_id in FORMS:
        return MetaDataGroup.objects.filter(name__in=names).exists()
    if pack_id in ('consent', 'texts'):
        return Component.objects.filter(name__in=names).exists()
    return TriggerGroup.objects.filter(name__in=names).exists()


def _entry_count(pack_id):
    if pack_id in FORMS:
        return len(FORMS[pack_id]['questions'])
    if pack_id in MARKER_PACKS:
        return len(MARKER_PACKS[pack_id]['triggers'])
    return len(TEXTS) if pack_id == 'texts' else 2


def overview():
    result = []
    for pack_id, (kind, areas) in PACKS.items():
        result.append({
            'id': pack_id, 'kind': kind, 'areas': list(areas), 'added': is_added(pack_id), 'count': _entry_count(pack_id)
        })
    return result


def _pick(value, lang):
    return value.get(lang, value['de']) if isinstance(value, dict) else value


def _component_type(identifier):
    found = ComponentType.objects.filter(identifier=identifier).first()
    if found is None:
        raise TemplateError('COMPONENT_TYPE_MISSING', f"The component type {identifier} is missing (migration 0031).")
    return found


def _form(spec, lang, user):
    category = MetaDataCategory.objects.get_or_create(name='Probandenangabe' if lang == 'de' else 'Subject input')[0]
    form = MetaDataGroup.objects.create(
        name=_pick(spec['name'], lang), description=_pick(spec.get('description', {'de': ''}), lang),
        category=MetaDataGroupCategory.objects.get_or_create(name='Fragebogen' if lang == 'de' else 'Questionnaire')[0])
    previous = None
    for order, question in enumerate(spec['questions'], start=1):
        settings = {key: _pick(value, lang) for key, value in question['settings'].items()}
        base = _pick(question['name'], lang)
        name, n = base, 2
        while MetaDataDefinition.objects.filter(name=name).exists():
            name, n = f"{base} ({n})", n + 1
        definition = MetaDataDefinition.objects.create(
            name=name, expected_data_type=question['type'], category=category, **settings)
        MetaDataGroupDefinition.objects.create(
            group=form, definition=definition, order=order, is_required=question['required'],
            condition={'question': previous.pk, 'values': ['true']} if question.get('after_yes') else None)
        previous = definition
    return form


def add_pack(pack_id, lang='de', user=None):
    if pack_id not in PACKS:
        raise TemplateError('UNKNOWN_TEMPLATE', f"Unknown template '{pack_id}'.")
    if is_added(pack_id):
        return []
    lang = lang if lang in ('de', 'en') else 'de'
    created = []
    with transaction.atomic():
        if pack_id in FORMS:
            created.append(_form(FORMS[pack_id], lang, user).name)
        elif pack_id == 'consent':
            form = _form({'name': CONSENT['name'], 'questions': [q(CONSENT['question']['de'], CONSENT['question']['en'],
                                                                    'BOOLEAN', True)]}, lang, user)
            text = Component.objects.create(name=_pick(CONSENT['name'], lang), component_type=_component_type('TEXT_BLOCK'),
                                            parameter={'text': _pick(CONSENT['text'], lang)})
            answer = Component.objects.create(
                name=f"{_pick(CONSENT['name'], lang)} ({'Zustimmung' if lang == 'de' else 'agreement'})",
                component_type=_component_type('METADATA_FORM'), parameter={'metadata_group_id': form.id, 'show_title': False})
            created += [text.name, answer.name, form.name]
        elif pack_id == 'texts':
            text_type = _component_type('TEXT_BLOCK')
            for names, html in TEXTS:
                created.append(Component.objects.create(name=_pick(names, lang), component_type=text_type,
                                                        parameter={'text': _pick(html, lang)}).name)
        else:
            pack = MARKER_PACKS[pack_id]
            group = TriggerGroup.objects.create(
                name=_pick(pack['name'], lang),
                category=TriggerGroupCategory.objects.get_or_create(name='Vorlage' if lang == 'de' else 'Template')[0],
                description=_pick(pack['description'], lang))
            by_key, roles = {}, {}
            for key, name_de, name_en, value, role in pack['triggers']:
                definition = TriggerDefinition.objects.get_or_create(name=name_de if lang == 'de' else name_en,
                                                                     trigger_character=value)[0]
                TriggerGroupDefinition.objects.create(group=group, definition=definition)
                by_key[key] = definition
                if role:
                    roles[role] = definition.id
            group.default_roles = roles
            group.save(update_fields=['default_roles'])
            for key_code, key in pack['hotkeys']:
                TriggerHotkeyMapping.objects.create(group=group, definition=by_key[key], key_code=key_code)
            created.append(group.name)
    return created


EXPERIMENT_TEXTS = {
    'alpha_eyes': {
        'de': ('<h2>Ruhemessung</h2><p>In dieser Messung sitzen Sie einige Minuten ruhig. Mal sind die Augen offen und Sie '
               'schauen auf ein Kreuz, mal sind sie geschlossen. Ein Ton sagt Ihnen, wann gewechselt wird.</p>'
               '<p>Bitte bewegen Sie sich möglichst wenig und lassen Sie Kiefer und Stirn locker.</p>'),
        'en': ('<h2>Resting measurement</h2><p>In this measurement you sit still for a few minutes. Sometimes your eyes are '
               'open and you look at a cross, sometimes they are closed. A tone tells you when to change.</p>'
               '<p>Please move as little as possible and keep your jaw and forehead relaxed.</p>'),
    },
    'stimuli_compare': {
        'de': ('<h2>Ansehen, anhören, bewerten</h2><p>Nach einer kurzen Ruhemessung sehen Sie Bilder oder hören Töne. Nach '
               'jedem Bild oder Ton sagen Sie, wie Ihnen das gefallen hat. Am Ende bringen Sie alle in eine Reihenfolge.</p>'
               '<p>Es gibt kein Richtig oder Falsch. Uns interessiert Ihr Eindruck. Bitte sitzen Sie dabei möglichst ruhig.</p>'),
        'en': ('<h2>Look, listen, rate</h2><p>After a short resting measurement you see pictures or hear sounds. After each '
               'one you say how you liked it. At the end you put all of them in order.</p>'
               '<p>There is no right or wrong. We are interested in your impression. Please sit as still as you can.</p>'),
    },
}
EXPERIMENTS = {
    'alpha_eyes': {
        'name': {'de': 'Vorlage: Experiment Alpha bei geschlossenen Augen', 'en': 'Template: Experiment Alpha with eyes closed'},
        'description': {'de': 'Ruhe-EEG mit offenen und geschlossenen Augen. Auswertung: Analysebaukasten, Vorlage '
                              '„Alpha bei geschlossenen Augen“.',
                        'en':
                            'Resting EEG with eyes open and closed. Analysis: analysis builder, template "Alpha with eyes '
                            'closed".'},
        'forms': ('mood',),
        'tasks': {'rest_eeg': {}},
        'pages': [('intro', 'ALL', ('text',)), ('mood', 'ALL', ('form', 'mood', None)), ('setup', 'ALL', ('setup',)),
                  ('task', 'ALL', ('task', 'rest_eeg')), ('upload', 'ADMIN', ('upload',))],
    },
    'stimuli_compare': {
        'name': {'de': 'Vorlage: Experiment Reize vergleichen', 'en': 'Template: Experiment Comparing stimuli'},
        'description': {'de': 'Befinden, Ruhemessung, Reize mit Bewertung, Rangliste, Befinden. Auswertung: Analysebaukasten, '
                              'Vorlage „Reize vergleichen“.',
                        'en': 'Mood, rest, stimuli with a rating, ranking, mood. Analysis: analysis builder, template '
                              '"Comparing stimuli".'},
        'forms': ('mood',),
        'tasks': {'stimulus_block': {'rest_seconds': 60}},
        'pages': [('intro', 'ALL', ('text',)), ('mood', 'ALL', ('form', 'mood', None)), ('setup', 'ALL', ('setup',)),
                  ('task', 'ALL', ('task', 'stimulus_block')), ('mood_after', 'ALL', ('form', 'mood', 'after')),
                  ('upload', 'ADMIN', ('upload',))],
    },
}
EXPERIMENT_AREAS = ('studies', 'metadata')
PAGE_NAMES = {
    'intro': {'de': 'Begrüßung', 'en': 'Welcome'}, 'mood': {'de': 'Befinden', 'en': 'Mood'},
    'mood_after': {'de': 'Befinden danach', 'en': 'Mood afterwards'}, 'setup': {'de': 'Geräte-Setup', 'en': 'Device setup'},
    'task': {'de': 'Aufgabe', 'en': 'Task'}, 'upload': {'de': 'Aufnahme', 'en': 'Recording'},
}
MADE_BY = {'de': 'Aus einer Vorlage angelegt.', 'en': 'Made from a template.'}


def experiment_page_group(experiment_id):
    return PageGroup.objects.filter(name__in=list(EXPERIMENTS[experiment_id]['name'].values())).order_by('id').first()


def experiment_added(experiment_id):
    return experiment_page_group(experiment_id) is not None


def experiments_overview():
    result = []
    for experiment_id, spec in EXPERIMENTS.items():
        page_group = experiment_page_group(experiment_id)
        result.append({'id': experiment_id, 'areas': list(EXPERIMENT_AREAS), 'added': page_group is not None,
                       'page_group': page_group.id if page_group else None, 'tasks': list(spec['tasks']),
                       'forms': list(spec['forms']), 'pages': len(spec['pages'])})
    return result


def _task_component(name, html, settings, lang):
    addon_type = _component_type('ADDON')
    found = Component.objects.filter(component_type=addon_type, name__iexact=name).first()
    if found is not None:
        return found, False
    try:
        cleaned = clean_addon_parameters({'html': html, 'settings': settings, 'media_asset_ids': [], 'require_complete': True})
    except AddonError as exc:
        raise TemplateError('TASK_INVALID', f"The task '{name}' is no valid add-on: {exc}")
    cleaned = sync_output_form(name, cleaned)
    return Component.objects.create(name=name[:150], component_type=addon_type, description=MADE_BY[lang],
                                    parameter=cleaned), True


def add_experiment(experiment_id, tasks, lang='de', user=None):
    if experiment_id not in EXPERIMENTS:
        raise TemplateError('UNKNOWN_TEMPLATE', f"Unknown experiment '{experiment_id}'.")
    if experiment_added(experiment_id):
        return []
    spec = EXPERIMENTS[experiment_id]
    lang = lang if lang in ('de', 'en') else 'de'
    tasks = tasks if isinstance(tasks, dict) else {}
    for key in spec['tasks']:
        given = tasks.get(key) if isinstance(tasks.get(key), dict) else {}
        if not str(given.get('html') or '').strip() or not str(given.get('name') or '').strip():
            raise TemplateError('TASK_MISSING', f"The code of the task '{key}' is missing.")
    title = _pick(spec['name'], lang)
    created = []
    with transaction.atomic():
        forms = {}
        for pack_id in spec['forms']:
            created += add_pack(pack_id, lang, user)
            forms[pack_id] = MetaDataGroup.objects.filter(name__in=list(FORMS[pack_id]['name'].values())).order_by('id').first()
        page_group = PageGroup.objects.create(name=title, description=_pick(spec['description'], lang))
        for order, (key, scope, part) in enumerate(spec['pages'], start=1):
            page_name = f"{_pick(PAGE_NAMES[key], lang)} ({plain_name(title)})"[:150]
            kind = part[0]
            if kind == 'text':
                component = Component.objects.create(name=page_name, component_type=_component_type('TEXT_BLOCK'),
                                                     parameter={'text': _pick(EXPERIMENT_TEXTS[experiment_id], lang)},
                                                     description=MADE_BY[lang])
            elif kind == 'form':
                component = Component.objects.create(name=page_name, component_type=_component_type('METADATA_FORM'),
                                                     parameter={'metadata_group_id': forms[part[1]].id, 'show_title': True},
                                                     description=MADE_BY[lang])
            elif kind == 'setup':
                component = Component.objects.create(name=page_name, component_type=_component_type('DEVICE_SETUP'),
                                                     parameter={}, description=MADE_BY[lang])
            elif kind == 'upload':
                component = Component.objects.create(name=page_name, component_type=_component_type('RECORDING_UPLOAD'),
                                                     parameter={}, description=MADE_BY[lang])
            else:
                given = tasks[part[1]]
                component, new = _task_component(str(given['name']).strip(), given['html'], spec['tasks'][part[1]], lang)
                if new:
                    created.append(component.name)
            if kind != 'task':
                created.append(component.name)
            page = Page.objects.create(name=page_name, scope=scope, description=MADE_BY[lang])
            PageComponent.objects.create(page=page, component=component, order=1)
            PageGroupPage.objects.create(page_group=page_group, page=page, order=order)
        created.append(page_group.name)
    return created
