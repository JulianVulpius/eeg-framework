from django.db import transaction

from eeg_api.models import MetaDataCategory, MetaDataDefinition, MetaDataGroup, MetaDataGroupCategory, MetaDataGroupDefinition

SETTINGS = ('min_value', 'max_value', 'max_length', 'choices', 'exclusive_choices', 'scale_min_label', 'scale_max_label')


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
        match = next((known for known in existing if known.id not in used and _same(known, question)), None)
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
