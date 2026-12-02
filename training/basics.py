# Small helpers the chat builders share: test pools, date words, round numbers, renaming and totals.
# Concept: the generator writes the right answers itself, so these must agree with what the app does.
import math
import re
from datetime import date, timedelta

WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']


def pool(items, test):
    """Hold out the last fifth of every list for the test set."""
    cut = len(items) - max(1, len(items) // 5)
    return items[cut:] if test else items[:cut]


def resolve(phrase, today):
    """The same words the app understands, as a date: only what this generator itself writes."""
    if phrase in (None, 'today'):
        return today
    back = {'yesterday': 1, 'day before yesterday': 2}.get(phrase)
    if back or phrase.endswith('days ago'):
        return today - timedelta(back or int(phrase.split()[0]))
    name = phrase.replace('last ', '').capitalize()
    if name in WEEKDAYS:
        return today - timedelta((today.weekday() - WEEKDAYS.index(name)) % 7 or 7)
    a, b = phrase.split()
    day, month = (int(a), b) if a.isdigit() else (int(b), a)
    found = date(today.year, MONTHS.index(month[:3]) + 1, day)
    return found if found <= today else found.replace(year=today.year - 1)


def nice(x):
    """A round number near x: 1, 2 or 5 times a power of ten."""
    p = 10 ** math.floor(math.log10(x))
    return min((1, 2, 5, 10), key=lambda m: abs(m * p - x)) * p


def tidy(text):
    """Close the gaps an empty {when} or opener leaves."""
    text = re.sub(r'\s+', ' ', text).strip()
    return re.sub(r' ([,?!])', r'\1', text).replace(' .', '.')


def rename(value, names, keys):
    """Another app's naming: tool names inside any text, and argument or result keys (exact matches only)."""
    if isinstance(value, dict):
        return {keys.get(k, k): rename(v, names, keys) for k, v in value.items()}
    if isinstance(value, list):
        return [rename(v, names, keys) for v in value]
    if isinstance(value, str):
        if value in keys:
            return keys[value]
        for old, new in names.items():
            value = re.sub(rf'\b{old}\b', new, value)
    return value


def totals(rows):
    by = {}
    for r in rows:
        by[r['category']] = by.get(r['category'], 0) + r['amount']
    return round(sum(by.values()), 2), {k: round(v, 2) for k, v in by.items()}
