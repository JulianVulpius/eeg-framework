from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction

from eeg_api.models import (MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
                            MetaDataGroupDefinition)
from eeg_api.services.conditions import ConditionError, check_circles, clean_condition

FORMAT = 'eeg-framework-form'
VERSION = 2
MAX_QUESTIONS = 200
EMPTY = {'description': '', 'choices': [], 'exclusive_choices': [], 'scale_min_label': '', 'scale_max_label': ''}
SETTINGS = ('min_value', 'max_value', 'max_length', 'choices', 'exclusive_choices', 'scale_min_label', 'scale_max_label')


class FormFileError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def export_form(group):
    links = list(MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order'))
    numbers = {link.definition_id: number for number, link in enumerate(links, start=1)}
    questions = []
    for link in links:
        definition = link.definition
        question = {'name': definition.name, 'description': definition.description or '',
                    'type': definition.expected_data_type, 'required': bool(link.is_required),
                    'category': definition.category.name if definition.category_id else ''}
        for key in SETTINGS:
            question[key] = getattr(definition, key)
        if (link.condition or {}).get('question') in numbers:
            question['condition'] = {**link.condition, 'question': numbers[link.condition['question']]}
        questions.append(question)
    return {
        'format': FORMAT, 'version': VERSION if any('condition' in question for question in questions) else 1,
        'app_version': settings.EEG_VERSION,
        'exported_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'form': {'name': group.name, 'description': group.description or '',
                 'category': group.category.name if group.category_id else ''},
        'questions': questions,
    }


def _text(value, limit):
    return str(value).strip()[:limit] if isinstance(value, (str, int, float)) else ''


def read_file(data):
    if not isinstance(data, dict) or data.get('format') != FORMAT:
        raise FormFileError('not_a_form', 'This is not a form file of the EEG Framework.')
    if not isinstance(data.get('version'), int) or data['version'] > VERSION:
        raise FormFileError('too_new', 'This form file comes from a newer version of the EEG Framework. Please update first.')
    form = data.get('form') if isinstance(data.get('form'), dict) else {}
    name = _text(form.get('name'), 150)
    if not name:
        raise FormFileError('no_name', 'The form in the file has no name.')
    return {'form': {'name': name, 'description': _text(form.get('description'), 2000),
                     'category': _text(form.get('category'), 100)},
            'questions': _questions(data.get('questions'))}


def _questions(given):
    if not isinstance(given, list) or not given:
        raise FormFileError('no_questions', 'The form in the file has no questions.')
    if len(given) > MAX_QUESTIONS:
        raise FormFileError('too_many', f'A form file holds at most {MAX_QUESTIONS} questions.')
    questions, problems = [], []
    for number, entry in enumerate(given, start=1):
        entry = entry if isinstance(entry, dict) else {}
        try:
            questions.append(_question(entry))
        except ValueError as exc:
            problems.append(f"{number}. {_text(entry.get('name'), 500) or '?'}: {exc}")
    if problems:
        raise _bad_questions('; '.join(problems[:10]))
    by_number = {number: {**question, 'id': number} for number, question in enumerate(questions, start=1)}
    try:
        for number, question in enumerate(questions, start=1):
            question['condition'] = clean_condition(question['condition'], number, by_number)
        check_circles({number: question['condition'] for number, question in enumerate(questions, start=1)})
    except ConditionError as exc:
        raise _bad_questions(exc)
    return questions


def _question(entry):
    from eeg_api.serializers.metadata import MetaDataDefinitionSerializer
    name = _text(entry.get('name'), 500)
    if not name:
        raise ValueError('missing')
    given = {key: entry[key] for key in SETTINGS if entry.get(key) is not None}
    serializer = MetaDataDefinitionSerializer(data={
        'name': name, 'description': _text(entry.get('description'), 2000), 'expected_data_type': entry.get('type'), **given})
    if not serializer.is_valid():
        first = next(iter(serializer.errors.values()), [''])
        raise ValueError(first[0] if isinstance(first, list) else first)
    checked = serializer.validated_data
    question = {key: checked.get(key) for key in ('name', 'description', 'expected_data_type', *SETTINGS)}
    question.update({key: question[key] or empty for key, empty in EMPTY.items()})
    return {**question, 'required': entry.get('required') is not False, 'category': _text(entry.get('category'), 100),
            'condition': entry.get('condition')}


def _bad_questions(details):
    return FormFileError('bad_questions', f'Questions that cannot be taken over: {details}')


def _same(definition, question):
    if definition.expected_data_type != question['expected_data_type']:
        return False
    for key in SETTINGS:
        mine = getattr(definition, key)
        theirs = question.get(key)
        if key in ('choices', 'exclusive_choices'):
            mine, theirs = list(mine or []), list(theirs or [])
        elif key in ('scale_min_label', 'scale_max_label'):
            mine, theirs = mine or '', theirs or ''
        elif mine is not None and theirs is not None:
            mine, theirs = float(mine), float(theirs)
        if mine != theirs:
            return False
    return True


def _free_name(model, base, taken=()):
    name, n = base, 2
    while model.objects.filter(name__iexact=name).exists() or name.lower() in taken:
        name, n = f"{base} ({n})", n + 1
    return name


def plan(spec):
    form_name = _free_name(MetaDataGroup, spec['form']['name'])
    planned, new_names, used = [], set(), set()
    for question in spec['questions']:
        existing = list(MetaDataDefinition.objects.filter(name__iexact=question['name']))
        match = next((d for d in existing if d.id not in used and _same(d, question)), None)
        entry = {'original': question['name'], 'type': question['expected_data_type'], 'required': question['required']}
        if match is not None:
            entry.update(name=match.name, action='reuse', id=match.id)
            used.add(match.id)
        elif existing or question['name'].lower() in new_names:
            name = _free_name(MetaDataDefinition, question['name'], new_names)
            entry.update(name=name, action='renamed')
        else:
            entry.update(name=question['name'], action='new')
        if entry['action'] != 'reuse':
            new_names.add(entry['name'].lower())
        planned.append(entry)
    return {'form': form_name, 'renamed': form_name != spec['form']['name'], 'questions': planned}


def import_form(spec, lang='de'):
    fallback = 'Aus Datei' if lang == 'de' else 'From file'
    with transaction.atomic():
        steps = plan(spec)
        form_category = spec['form'].get('category')
        group = MetaDataGroup.objects.create(
            name=steps['form'], description=spec['form']['description'],
            category=_named(MetaDataGroupCategory, form_category) if form_category else None)
        for order, (question, step) in enumerate(zip(spec['questions'], steps['questions']), start=1):
            if step['action'] != 'reuse':
                step['id'] = MetaDataDefinition.objects.create(
                    name=step['name'], description=question['description'],
                    category=_named(MetaDataCategory, question.get('category') or fallback),
                    expected_data_type=question['expected_data_type'], **{key: question.get(key) for key in SETTINGS}).pk
            MetaDataGroupDefinition.objects.create(group=group, definition_id=step['id'], order=order,
                                                   is_required=question['required'])
        for order, question in enumerate(spec['questions'], start=1):
            condition = question.get('condition')
            if condition:
                source = steps['questions'][condition['question'] - 1]['id']
                MetaDataGroupDefinition.objects.filter(group=group, order=order).update(
                    condition={**condition, 'question': source})
    return group, steps


def _named(model, name):
    return model.objects.filter(name__iexact=name).first() or model.objects.create(name=name)


def duplicate_form(group, lang='de'):
    return import_form(read_file(export_form(group)), lang)
