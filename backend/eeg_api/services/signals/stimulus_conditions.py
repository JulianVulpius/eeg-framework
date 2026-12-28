from collections import defaultdict

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import (
    MetaDataDefinition, MetaDataValue, PlaylistStimulus, PresentationRun, Stimulus, TriggerDefinition, TriggerGroup,
)
from eeg_api.services.analysis.study_analysis import answer_text
from eeg_api.services.sessions.snapshots import places
from eeg_api.services.signals.shown_stimuli import (
    SHORTEST_VISIBLE_S, STEP_OF_ROLE, labels_from_codes, shown_stimuli, step_of,
)


def stimulus_questions():
    stimulus_ct = ContentType.objects.get_for_model(Stimulus)
    ids = set(MetaDataValue.objects.filter(instance__content_type=stimulus_ct).values_list('definition_id', flat=True))
    return [{'id': definition.id, 'name': definition.name, 'data_type': definition.expected_data_type}
            for definition in MetaDataDefinition.objects.filter(id__in=ids).order_by('name', 'id')]


class StimulusAnswers:

    def __init__(self, question_id):
        stimulus_ct = ContentType.objects.get_for_model(Stimulus)
        given = MetaDataValue.objects.filter(instance__content_type=stimulus_ct, definition_id=question_id)
        answers = {stimulus_id: answer_text(value) for stimulus_id, value in given.order_by(
            'instance__created_at', 'instance_id').values_list('instance__object_id', 'value')}
        stimuli = {pk: (name, str(code or '').strip(), answers.get(pk))
                   for pk, name, code in Stimulus.objects.values_list('id', 'name', 'trigger_code')}
        self.by_name = _unambiguous((name.casefold(), answer) for name, _code, answer in stimuli.values())
        self.by_code = _unambiguous((code, answer) for _name, code, answer in stimuli.values() if code and answer is not None)
        self.playlists = defaultdict(list)
        for playlist_id, stimulus_id in PlaylistStimulus.objects.values_list('playlist_id', 'stimulus_id'):
            self.playlists[playlist_id] += [stimuli[stimulus_id]] if stimulus_id in stimuli else []
        self.codes_of_roles = _codes_of_roles()

    def in_plan_of(self, session):
        planned = [component.get('parameters') or {} for _page, component, _repeat in places(session.snapshot)
                   if component.get('type') == 'PRESENTATION']
        stimuli = [stimulus for settings in planned for stimulus in self.playlists.get(settings.get('playlist'), [])]
        roles = [self.codes_of_roles[settings['trigger_group']] for settings in planned
                 if settings.get('trigger_group') in self.codes_of_roles]
        return _Plan(self, stimuli, roles[0] if roles and all(codes == roles[0] for codes in roles) else {})


def _unambiguous(pairs):
    answers_of = defaultdict(set)
    for key, answer in pairs:
        answers_of[key].add(answer)
    return {key: answers.pop() for key, answers in answers_of.items() if len(answers) == 1}


def _codes_of_roles():
    character_of = dict(TriggerDefinition.objects.values_list('id', 'trigger_character'))
    return {pk: {role: character_of[marker].strip() for role, marker in (roles or {}).items() if marker in character_of}
            for pk, roles in TriggerGroup.objects.values_list('id', 'default_roles')}


class _Plan:

    def __init__(self, answers, stimuli, code_of_role):
        start = code_of_role.get('start')
        coded = [(code or start, name, answer) for name, code, answer in stimuli if code or start]
        starts = {start} if start else set()
        steps = [(code, STEP_OF_ROLE[role]) for role, code in code_of_role.items() if role in STEP_OF_ROLE]
        self.steps = dict(steps)
        self.names = {code: f'Marker {code}' for code in starts | {code for code, _name, _answer in coded}}
        self.names.update(_unambiguous((code, name) for code, name, _answer in coded))
        self.is_clear = len(self.steps) == len(steps) and not self.names.keys() & self.steps.keys()
        self.by_name = answers.by_name
        self.by_code = {**answers.by_code, **dict.fromkeys([*self.steps, *self.names]),
                        **_unambiguous((code, answer) for code, _name, answer in coded)}

    def labels_of(self, segments):
        labels = [segment['label'] for segment in segments]
        codes = [str(segment['marker'] or '').strip() for segment in segments]
        has_ends = any(self.steps.get(code) == 'End' for code in codes)
        return labels_from_codes(codes, self.names, self.steps) if self.is_clear and has_ends and not any(labels) else labels


def condition_of(label, marker, by_name, by_code):
    text = str(label or '').strip()
    step, stimulus = step_of(text)
    names = [stimulus, text] if step == 'Start' else [text]
    known = next((name.casefold() for name in names if name.casefold() in by_name), None)
    if known is not None:
        return by_name[known]
    return None if marker is None else by_code.get(str(marker).strip())


class CountedStimuli:

    def __init__(self, segments, runs, plan):
        self.segments = segments
        self.runs = runs
        self.plan = plan
        self.left_out = set()
        self.labels = plan.labels_of(segments)
        shown = shown_stimuli(self.labels)
        self.stimulus_at = {at: stimulus for stimulus in shown if stimulus.is_complete for at in stimulus.segments}
        self.wanted = [stimulus for stimulus in shown if self._answer(stimulus.first) is not None]
        self.found = [self._condition_and_start(at) for at in range(len(segments))]

    def condition_and_start(self, at):
        condition, start = self.found[at]
        return None if self.runs[start] in self.left_out else condition, start

    def names_and_runs(self):
        return {(self._name(start), self.runs[start]) for condition, start in self.found
                if condition is not None and self.runs[start] not in self.left_out}

    def runs_with_answers(self):
        return {run for _name, run in self.names_and_runs()} | {self.runs[stimulus.first] for stimulus in self.wanted}

    def unfinished(self):
        return [stimulus.name for stimulus in self.wanted if not stimulus.is_complete and self._is_kept(stimulus)]

    def has_only_transitions(self):
        return any(stimulus.is_complete and stimulus.has_transitions and self._is_kept(stimulus)
                   and not self._has_visible_time(stimulus) for stimulus in self.wanted)

    def _condition_and_start(self, at):
        stimulus = self.stimulus_at.get(at)
        if stimulus:
            return self._answer(stimulus.first) if at in self._counted(stimulus) else None, stimulus.first
        return None if step_of(self.labels[at])[0] else self._answer(at), at

    def _is_kept(self, stimulus):
        return self.runs[stimulus.first] not in self.left_out

    def _name(self, at):
        return step_of(self.labels[at])[1] or self.labels[at] or f"Marker {self.segments[at]['marker']}"

    def _answer(self, at):
        return condition_of(self.labels[at], self.segments[at]['marker'], self.plan.by_name, self.plan.by_code)

    def _counted(self, stimulus):
        return stimulus.fully_visible if self._has_visible_time(stimulus) else stimulus.without_pauses

    def _has_visible_time(self, stimulus):
        visible_s = self._seconds(stimulus.fully_visible)
        is_last_half = not stimulus.leaving and abs(visible_s - self._seconds(stimulus.entering)) < SHORTEST_VISIBLE_S
        return visible_s >= SHORTEST_VISIBLE_S and not is_last_half

    def _seconds(self, places):
        return sum(self.segments[at]['end_s'] - self.segments[at]['start_s'] for at in places)


def settle_repeated_runs(files, runs):
    notes = []
    with_values = {run for file in files for _name, run in file.names_and_runs()}
    for same_place in _runs_by_place(files, runs):
        name = same_place[0].playlist_name
        completed = [run for run in same_place if run.status == PresentationRun.Status.COMPLETED and run.id in with_values]
        stopped = [run for run in same_place if run.status != PresentationRun.Status.COMPLETED]
        if completed and stopped:
            notes.append(f'“{name}” was stopped and also shown completely, stopped runs do not count')
            for file in files:
                file.left_out |= {run.id for run in stopped}
        kept = completed or [run for run in stopped if run.id in with_values]
        notes += _all_count(f"{len(kept)} {'complete' if completed else 'stopped'} runs of “{name}”", len(kept))
    in_files = _files_with_the_same_stimuli(files)
    return notes + _all_count(f'{in_files} files of this session hold the same stimuli', in_files)


def _runs_by_place(files, runs):
    by_place = defaultdict(list)
    for run_id in sorted(set().union(*(file.runs_with_answers() for file in files)) & runs.keys()):
        run = runs[run_id]
        by_place[(run.component_id, run.repeat) if run.component_id else run.playlist_id or run.playlist_name].append(run)
    return by_place.values()


def _all_count(text, count):
    return [f"{text}, {'both' if count == 2 else 'all'} count"] if count > 1 else []


def _files_with_the_same_stimuli(files):
    found = defaultdict(set)
    for number, file in enumerate(files):
        for name, run in file.names_and_runs():
            found[name].add((number, run))
    return max((len({number for number, _run in places}) for places in found.values()
                if len(places) > len({run for _number, run in places if run is not None})), default=0)
