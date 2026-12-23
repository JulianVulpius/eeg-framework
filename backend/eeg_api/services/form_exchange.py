from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction

from eeg_api.models import (MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory,
                            MetaDataGroupDefinition)
from eeg_api.services.conditions import ConditionError, check_circles, clean_condition

FORMAT = 'eeg-framework-form'
VERSION = 2
MAX_QUESTIONS = 200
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
        'format': FORMAT, 'version': VERSION if any('condition' in question for question in questions) else 1, 'app_version': settings.EEG_VERSION,
        'exported_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'form': {'name': group.name, 'description': group.description or '',
                 'category': group.category.name if group.category_id else ''},
        'questions': questions,
    }


def _text(value, limit):
    return str(value).strip()[:limit] if isinstance(value, (str, int, float)) else ''


def read_file(data):
    from eeg_api.serializers.metadata import MetaDataDefinitionSerializer
    if not isinstance(data, dict) or data.get('format') != FORMAT:
        raise FormFileError('not_a_form', 'This is not a form file of the EEG Framework.')
    if not isinstance(data.get('version'), int) or data['version'] > VERSION:
        raise FormFileError('too_new', 'This form file comes from a newer version of the EEG Framework. Please update first.')
    form = data.get('form') if isinstance(data.get('form'), dict) else {}
    name = _text(form.get('name'), 150)
    if not name:
        raise FormFileError('no_name', 'The form in the file has no name.')
    questions = data.get('questions')
    if not isinstance(questions, list) or not questions:
        raise FormFileError('no_questions', 'The form in the file has no questions.')
    if len(questions) > MAX_QUESTIONS:
        raise FormFileError('too_many', f'A form file holds at most {MAX_QUESTIONS} questions.')
    checked, problems = [], []
    for number, raw in enumerate(questions, start=1):
        raw = raw if isinstance(raw, dict) else {}
        values = {'name': _text(raw.get('name'), 500), 'description': _text(raw.get('description'), 2000),
                  'expected_data_type': raw.get('type')}
        for key in SETTINGS:
            if raw.get(key) is not None:
                values[key] = raw[key]
        serializer = MetaDataDefinitionSerializer(data=values)
        if not values['name'] or not serializer.is_valid():
            errors = serializer.errors if values['name'] else {'name': ['missing']}
            first = next(iter(errors.values()), [''])
            problems.append(f"{number}. {values['name'] or '?'}: {first[0] if isinstance(first, list) else first}")
            continue
        clean = {key: serializer.validated_data.get(key) for key in ('name', 'description', 'expected_data_type', *SETTINGS)}
        clean['description'] = clean['description'] or ''
        for key in ('choices', 'exclusive_choices'):
            clean[key] = clean[key] or []
        for key in ('scale_min_label', 'scale_max_label'):
            clean[key] = clean[key] or ''
        clean['required'] = raw.get('required') is not False
        clean['category'] = _text(raw.get('category'), 100)
        clean['condition'] = raw.get('condition')
        checked.append(clean)
    if problems:
        raise FormFileError('bad_questions', 'Questions that cannot be taken over: ' + '; '.join(problems[:10]))
    by_number = {number: {**question, 'id': number} for number, question in enumerate(checked, start=1)}
    try:
        for number, question in enumerate(checked, start=1):
            question['condition'] = clean_condition(question['condition'], number, by_number)
        check_circles({number: question['condition'] for number, question in enumerate(checked, start=1)})
    except ConditionError as exc:
        raise FormFileError('bad_questions', f'Questions that cannot be taken over: {exc}')
    return {'form': {'name': name, 'description': _text(form.get('description'), 2000),
                     'category': _text(form.get('category'), 100)}, 'questions': checked}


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
    with transaction.atomic():
        steps = plan(spec)
        fallback = 'Aus Datei' if lang == 'de' else 'From file'
        categories = {}
        form_category = spec['form'].get('category')
        if form_category:
            form_category = (MetaDataGroupCategory.objects.filter(name__iexact=form_category).first()
                             or MetaDataGroupCategory.objects.create(name=form_category))
        group = MetaDataGroup.objects.create(name=steps['form'], description=spec['form']['description'],
                                             category=form_category or None)
        for order, (question, step) in enumerate(zip(spec['questions'], steps['questions']), start=1):
            if step['action'] == 'reuse':
                definition = MetaDataDefinition.objects.get(pk=step['id'])
            else:
                name = question.get('category') or fallback
                if name not in categories:
                    categories[name] = (MetaDataCategory.objects.filter(name__iexact=name).first()
                                        or MetaDataCategory.objects.create(name=name))
                definition = MetaDataDefinition.objects.create(
                    name=step['name'], description=question['description'], category=categories[name],
                    expected_data_type=question['expected_data_type'],
                    **{key: question.get(key) for key in SETTINGS})
                step['id'] = definition.id
            MetaDataGroupDefinition.objects.create(group=group, definition=definition, order=order,
                                                   is_required=question['required'])
        for order, question in enumerate(spec['questions'], start=1):
            condition = question.get('condition')
            if condition:
                source = steps['questions'][condition['question'] - 1]['id']
                MetaDataGroupDefinition.objects.filter(group=group, order=order).update(
                    condition={**condition, 'question': source})
    return group, steps


def duplicate_form(group, lang='de'):
    return import_form(read_file(export_form(group)), lang)
