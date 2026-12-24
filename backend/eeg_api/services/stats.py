from __future__ import annotations

import json
import math
import re
from collections import Counter

_NUMBER = re.compile(r'^[-+]?(\d+[.,]?\d*|[.,]\d+)(e[-+]?\d+)?$', re.IGNORECASE)


def to_number(value):
    if value is None or isinstance(value, bool) or isinstance(value, str) and not _NUMBER.match(value.strip()):
        return None
    try:
        number = float(str(value).strip().replace(',', '.'))
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def describe(values) -> dict:
    numbers = sorted(n for n in (to_number(v) for v in values) if n is not None)
    n = len(numbers)
    if not n:
        return {'n': 0, 'mean': None, 'sd': None, 'median': None, 'min': None, 'max': None}
    mean = sum(numbers) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in numbers) / (n - 1)) if n > 1 else None
    middle = n // 2
    median = numbers[middle] if n % 2 else (numbers[middle - 1] + numbers[middle]) / 2
    return {'n': n, 'mean': _round(mean), 'sd': _round(sd), 'median': _round(median),
            'min': _round(numbers[0]), 'max': _round(numbers[-1])}


def counts(values, choices=None) -> dict:
    given = [str(v) for v in values if v not in (None, '')]
    tally = Counter(given)
    ordered = {}
    for choice in choices or []:
        ordered[str(choice)] = tally.pop(str(choice), 0)
    for option in sorted(tally):
        ordered[option] = tally[option]
    return {'n': len(given), 'counts': ordered}


def mean_ranks(values, choices=None) -> dict:
    positions = {}
    n = 0
    for value in values:
        try:
            ranking = json.loads(value) if isinstance(value, str) else value
        except ValueError:
            continue
        if not isinstance(ranking, list) or not ranking:
            continue
        n += 1
        for rank, option in enumerate(ranking, start=1):
            positions.setdefault(str(option), []).append(rank)
    for choice in choices or []:
        positions.setdefault(str(choice), [])
    ranks = {option: _round(sum(r) / len(r)) if r else None for option, r in positions.items()}
    ordered = dict(sorted(ranks.items(), key=lambda item: (item[1] is None, item[1] or 0, item[0])))
    return {'n': n, 'ranks': ordered}


def multi_counts(values, choices=None) -> dict:
    n, ticked = 0, []
    for value in values:
        try:
            selected = json.loads(value) if isinstance(value, str) else value
        except ValueError:
            continue
        if not isinstance(selected, list) or not selected:
            continue
        n += 1
        ticked.extend(str(option) for option in selected)
    result = counts(ticked, choices)
    return {'n': n, 'counts': result['counts']}


def date_range(values) -> dict:
    given = sorted(str(v).strip() for v in values if str(v or '').strip())
    return {'n': len(given), 'min': given[0] if given else None, 'max': given[-1] if given else None}


NUMERIC_TYPES = ('INTEGER', 'FLOAT', 'SCALE')
DATE_TYPES = ('DATE', 'DATETIME')


def summarize(data_type, values, choices=None) -> dict:
    if data_type in NUMERIC_TYPES:
        return {'kind': 'numeric', **describe(values)}
    if data_type == 'BOOLEAN':
        return {'kind': 'categories', **counts(values, ['true', 'false'])}
    if data_type == 'CHOICE':
        return {'kind': 'categories', **counts(values, choices)}
    if data_type == 'MULTI_CHOICE':
        return {'kind': 'categories', 'multiple': True, **multi_counts(values, choices)}
    if data_type == 'RANKING':
        return {'kind': 'ranking', **mean_ranks(values, choices)}
    if data_type in DATE_TYPES:
        return {'kind': 'dates', **date_range(values)}
    return {'kind': 'text', 'n': sum(1 for v in values if str(v or '').strip())}


def _round(value, digits=4):
    return None if value is None else round(value, digits) + 0.0
