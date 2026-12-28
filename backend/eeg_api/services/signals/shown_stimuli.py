import re
from collections import defaultdict

SHORTEST_VISIBLE_S = 0.1
_STEP = re.compile(r'(?:^|\]\s*)(?:(Start|End|Trans End):\s*(.+?)(?:\s*\(Playlist End\))?'
                   r'|(Trans End|Trans Start Next|Pause Start|Pause End)(?:\s*\(\w+\))?)\s*$')
_PARTS = {'Trans End': 'visible', 'Trans Start Next': 'leaving'}
STEP_OF_ROLE = {'end': 'End', 'transition_end': 'Trans End', 'transition_start': 'Trans Start Next', 'pause_start': 'Pause Start',
                'pause_end': 'Pause End'}


def step_of(label):
    found = _STEP.search(str(label or ''))
    return (found.group(1) or found.group(3), found.group(2) or '') if found else ('', '')


def labels_from_codes(codes, stimuli, steps):
    labels, shown = [], ''
    for code in codes:
        shown = stimuli.get(code, shown)
        step = steps.get(code, '')
        labels.append(f'Start: {shown}' if code in stimuli else f'End: {shown}' if step == 'End' else step)
    return labels


class ShownStimulus:

    def __init__(self, name, first):
        self.name = name
        self.first = first
        self.segments = [first]
        self.is_complete = False
        self.has_transitions = False
        self._part, self._is_paused = 'entering', False
        self._segments_of = defaultdict(list, entering=[first])

    def go_on(self, step, segment):
        self.has_transitions |= step == 'Trans End'
        if step in _PARTS:
            self._part = _PARTS[step]
        elif step:
            self._is_paused = step == 'Pause Start'
        self.segments.append(segment)
        if not self._is_paused:
            self._segments_of[self._part].append(segment)

    @property
    def entering(self):
        return self._segments_of['entering']

    @property
    def fully_visible(self):
        return self._segments_of['visible']

    @property
    def leaving(self):
        return self._segments_of['leaving']

    @property
    def without_pauses(self):
        return sum(self._segments_of.values(), [])


def shown_stimuli(labels):
    shown, current = [], None
    for segment, label in enumerate(labels):
        step, name = step_of(label)
        if step == 'Start':
            current = ShownStimulus(name, segment)
            shown.append(current)
        elif step == 'End' and current:
            current.is_complete = name == current.name
            current = None
        elif current:
            current.go_on(step, segment)
    return shown
