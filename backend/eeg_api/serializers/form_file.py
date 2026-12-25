from datetime import datetime, timezone

from django.conf import settings

from eeg_api.models import MetaDataGroupDefinition
from eeg_api.serializers.metadata import MetaDataDefinitionSerializer
from eeg_api.services.coded_error import CodedError
from eeg_api.services.forms.conditions import ConditionError, check_circles, clean_condition
from eeg_api.services.forms.form_exchange import SETTINGS

FORMAT = 'eeg-framework-form'
VERSION = 2
MAX_QUESTIONS = 200
EMPTY = {'description': '', 'choices': [], 'exclusive_choices': [], 'scale_min_label': '', 'scale_max_label': ''}


class FormFileError(CodedError):
    pass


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
