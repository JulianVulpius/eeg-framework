import bisect
from collections import Counter, defaultdict
from datetime import datetime, timezone as dt_timezone

from django.utils import timezone

DEFAULT_TOLERANCE_MS = 100.0
MATCH_WINDOWS_S = (0.5, 0.1, 0.1)
VOTE_BIN_S = 0.05
MAX_VOTES = 2_000_000
MAX_CANDIDATES = 12
NOT_SENT = {'not_sent', 'udp_failed'}


def align(file_triggers, log, rate, tolerance_ms=DEFAULT_TOLERANCE_MS):
    alignment = _Alignment(file_triggers, log, rate, tolerance_ms / 1000.0)
    rows = alignment.rows()
    return rows, {**alignment.summary(rows), 'tolerance_ms': tolerance_ms}


class _Alignment:

    def __init__(self, file_triggers, log, rate, tolerance):
        self.rate = rate
        self.log = log
        self.sent = [entry for entry in log if entry['status'] not in NOT_SENT]
        self.origin = (self.sent or log)[0]['t'] if log else 0.0
        self.in_file = [(sample / rate, value, sample) for sample, value in file_triggers]
        self.times_of = defaultdict(list)
        for moment, value, _sample in self.in_file:
            self.times_of[value].append(moment)
        self.offset, self.slope, equal = _best_alignment(self.sent, self.times_of, self.origin, tolerance)
        self.is_aligned = self.offset is not None
        self.pairs = _match(log, self.times_of, self._expected, tolerance) if self.is_aligned else {}
        self.messages_of = defaultdict(set)
        for pairs in equal:
            for index, place in pairs.items():
                self.messages_of[place].add(self.sent[index]['message'])

    def rows(self):
        rows = [self._log_row(index, entry) for index, entry in enumerate(self.log)] + self._extra_rows()
        return sorted(rows, key=lambda row: (row['file_time_s'] is None, row['file_time_s'] or 0))

    def _expected(self, laptop_time):
        return self.offset + self.slope * (laptop_time - self.origin)

    def _log_row(self, index, entry):
        row = {
            'trigger_value': entry['value'], 'laptop_time': _iso(entry['t']), 'run_id': entry['run_id'],
            'playlist': entry['playlist'], 'sequence': entry['sequence'], 'message': entry['message'],
            'log_status': entry['status'],
        }
        expected = self._expected(entry['t']) if self.is_aligned else None
        if index not in self.pairs:
            return {**row, 'result': 'not_sent' if entry['status'] in NOT_SENT else 'missing',
                    'file_time_s': None if expected is None else round(expected, 3), 'file_sample': None, 'deviation_ms': None}
        place = self.pairs[index]
        value, position = place
        found = self.times_of[value][position]
        if len(self.messages_of[place]) > 1:
            row.update(unclear=True, playlist='', sequence=None, message='')
        return {**row, 'result': 'ok', 'file_time_s': round(found, 3), 'file_sample': int(round(found * self.rate)),
                'deviation_ms': round((found - expected) * 1000, 1)}

    def _extra_rows(self):
        matched, position_of, rows = set(self.pairs.values()), Counter(), []
        for moment, value, sample in self.in_file:
            place = (value, position_of[value])
            position_of[value] += 1
            if place not in matched:
                laptop_time = _iso(self.origin + (moment - self.offset) / self.slope) if self.is_aligned else ''
                rows.append({'result': 'extra', 'trigger_value': value, 'file_time_s': round(moment, 3), 'file_sample': sample,
                             'laptop_time': laptop_time, 'deviation_ms': None, 'run_id': None, 'playlist': '',
                             'sequence': None, 'message': '', 'log_status': ''})
        return rows

    def summary(self, rows):
        counts = Counter(row['result'] for row in rows)
        deviations = [abs(row['deviation_ms']) for row in rows if row['deviation_ms'] is not None]
        return {
            'file_triggers': len(self.in_file),
            'log_triggers': len(self.log),
            'log_sent': len(self.sent),
            'matched': counts['ok'],
            'missing': counts['missing'],
            'not_sent': counts['not_sent'],
            'extra': counts['extra'],
            'aligned': self.is_aligned,
            'unclear': sum(bool(row.get('unclear')) for row in rows),
            'file_start': _iso(self.origin - self.offset / self.slope) if self.is_aligned else None,
            'drift_ppm': round((self.slope - 1) * 1e6, 1) if self.is_aligned else None,
            'deviation_mean_ms': round(sum(deviations) / len(deviations), 1) if deviations else None,
            'deviation_max_ms': round(max(deviations), 1) if deviations else None,
            'sample_ms': round(1000 / self.rate, 2),
        }


def _best_alignment(sent, times_of, origin, tolerance):
    found = []
    for middle in _likely_offsets(sent, times_of, origin):
        offset, slope = _refined(sent, times_of, origin, middle)
        pairs = _match(sent, times_of, lambda moment: offset + slope * (moment - origin), tolerance)
        found.append((offset, slope, pairs))
    if not found:
        return None, 1.0, []
    most = max(len(pairs) for _offset, _slope, pairs in found)
    best = sorted((entry for entry in found if len(entry[2]) == most), key=lambda entry: _missing_of_these_runs(sent, entry[2]))
    offset, slope, _pairs = best[0]
    return offset, slope, [pairs for _offset, _slope, pairs in best]


def _missing_of_these_runs(sent, pairs):
    runs = {sent[index]['run_id'] for index in pairs}
    return sum(entry['run_id'] in runs for entry in sent) - len(pairs)


def _likely_offsets(sent, times_of, origin):
    combinations = sum(len(times_of.get(entry['value'], ())) for entry in sent)
    votes, distances = Counter(), defaultdict(list)
    for entry in sent[::combinations // MAX_VOTES + 1]:
        for moment in times_of.get(entry['value'], ()):
            distance = moment - (entry['t'] - origin)
            place = round(distance / VOTE_BIN_S)
            votes[place] += 1
            distances[place].append(distance)
    score = {place: votes[place - 1] + votes[place] + votes[place + 1] for place in list(votes)}
    chosen = []
    for place in sorted(score, key=lambda place: (-score[place], -votes[place])):
        if len(chosen) == MAX_CANDIDATES or score[place] < 0.5 * score[chosen[0] if chosen else place]:
            break
        if all(abs(place - other) > 2 for other in chosen):
            chosen.append(place)
    near = [sorted(distances[place - 1] + distances[place] + distances[place + 1]) for place in chosen]
    return [values[len(values) // 2] for values in near]


def _refined(sent, times_of, origin, offset):
    slope = 1.0
    for window in MATCH_WINDOWS_S:
        pairs = _match(sent, times_of, lambda moment: offset + slope * (moment - origin), window)
        if len(pairs) < 3:
            break
        points = [(sent[index]['t'] - origin, times_of[value][position]) for index, (value, position) in pairs.items()]
        offset, slope = _fit(points)
        if not 0.99 < slope < 1.01:
            offset, slope = sorted(in_file - in_log for in_log, in_file in points)[len(points) // 2], 1.0
    return offset, slope


def _fit(points):
    mean_x = sum(x for x, _y in points) / len(points)
    mean_y = sum(y for _x, y in points) / len(points)
    spread = sum((x - mean_x) ** 2 for x, _y in points)
    if spread == 0:
        return mean_y - mean_x, 1.0
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / spread
    return mean_y - slope * mean_x, slope


def _match(log, times_of, expected, tolerance):
    used, pairs = defaultdict(set), {}
    for index, entry in enumerate(log):
        value = entry['value']
        position = _nearest_free(times_of.get(value) or [], expected(entry['t']), tolerance, used[value])
        if position is not None:
            used[value].add(position)
            pairs[index] = (value, position)
    return pairs


def _nearest_free(times, wanted, tolerance, used):
    middle = bisect.bisect_left(times, wanted)
    near = range(max(0, middle - 2), min(len(times), middle + 3))
    free = [position for position in near if position not in used and abs(times[position] - wanted) <= tolerance]
    return min(free, key=lambda position: abs(times[position] - wanted), default=None)


def _iso(seconds):
    moment = datetime.fromtimestamp(seconds, tz=dt_timezone.utc)
    return timezone.localtime(moment).isoformat(timespec='milliseconds')
