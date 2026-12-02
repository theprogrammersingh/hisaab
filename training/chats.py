# The pieces every training chat is made of: a random day, Studio's tool settings, calls, results, replies.
# Concept: fine-tuning data must look exactly like what the app sends, or the model learns the wrong thing.
import copy
import math
import json
from datetime import date, timedelta
from pathlib import Path

import catalog as C

HERE = Path(__file__).parent
SPEC = json.loads((HERE / 'tools.json').read_text())
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']


def pool(items, test):
    """Hold out the last fifth of every phrasing list for the test set."""
    cut = len(items) - max(1, len(items) // 5)
    return items[cut:] if test else items[:cut]


def rs(n):
    return f'Rs {n:,.0f}'


def amount_text(n, rng):
    forms = [str(n), f'Rs {n}', f'rs. {n}', f'Rs{n}', f'NPR {n}', f'{n} rupees', f'{n}/-']
    if n >= 1000:
        forms += [f'rs {n:,}', f'Rs. {n:,}'] + ([f'{n / 1000:g}k'] if n % 100 == 0 else [])
    return rng.choice(forms)


def price(cat, rng):
    low, high = C.PRICE[cat]
    n = int(math.exp(rng.uniform(math.log(low), math.log(high))))
    return max(5, round(n, -1) if n < 1000 else round(n, -2))


def resolve(phrase, today):
    """The same words the app understands, as a date: only what this generator itself writes."""
    if phrase in (None, 'today'):
        return today
    if phrase == 'yesterday':
        return today - timedelta(1)
    if phrase == 'day before yesterday':
        return today - timedelta(2)
    if phrase.endswith('days ago'):
        return today - timedelta(int(phrase.split()[0]))
    name = phrase.replace('last ', '')
    if name.capitalize() in WEEKDAYS:
        back = (today.weekday() - WEEKDAYS.index(name.capitalize())) % 7 or 7
        return today - timedelta(back)
    a, b = phrase.split()
    day, month = (int(a), b) if a.isdigit() else (int(b), a)
    found = date(today.year, MONTHS.index(month[:3]) + 1, day)
    return found if found <= today else found.replace(year=today.year - 1)


class Example:
    """One chat: a random 'today', a system prompt and the tools as Studio left them."""

    def __init__(self, rng, test):
        self.rng, self.test = rng, test
        self.today = date(2026, 1, 1) + timedelta(rng.randrange(365))
        self.weekday = WEEKDAYS[self.today.weekday()]
        system = SPEC['system'].replace('{DATE}', self.today.isoformat()).replace('{WEEKDAY}', self.weekday)
        self.persona = rng.choice(C.PERSONAS) if rng.random() < 0.2 else ''
        if self.persona:
            system += '\n' + SPEC['persona'].replace('{PERSONA}', self.persona)
        self.tools = {t['function']['name']: copy.deepcopy(t) for t in SPEC['tools']}
        for name, tool in self.tools.items():
            if rng.random() < 0.2:
                tool['function']['description'] = rng.choice(C.REWORDINGS[name])
        for name in list(self.tools):
            if rng.random() < (0.35 if name == 'getSummary' else 0.08):  # main has no getSummary
                del self.tools[name]
        self.messages = [{'role': 'system', 'content': system}]

    def has(self, name):
        return name in self.tools

    def user(self, text):
        self.messages.append({'role': 'user', 'content': text})

    def call(self, *calls):
        self.messages.append({'role': 'assistant', 'tool_calls': [
            {'type': 'function', 'function': {'name': n, 'arguments': a}} for n, a in calls]})

    def respond(self, *results):
        self.messages.append({'role': 'tool', 'content': [{'name': n, 'response': r} for n, r in results]})

    def say(self, text):
        self.messages.append({'role': 'assistant', 'content': text})

    def switched_off(self, what):
        self.say(f"I can't {what} right now: that's switched off.")

    def day_word(self, d):
        gap = (self.today - d).days
        return 'today' if gap == 0 else 'yesterday' if gap == 1 else f'{d.day} {MONTHS[d.month - 1].capitalize()}'

    def fake_list(self, must=(), size=None, avoid=None):
        """Saved expenses, newest first: the (note, category) pairs in `must`, plus random others (never `avoid`)."""
        rows = [(n, c, self.rng.randrange(6)) for n, c in must]
        fillers = [(n, c) for n, c in C.split_items(False) if n != avoid]
        rows += [(n, c, self.rng.randrange(10)) for n, c in self.rng.sample(fillers, size or self.rng.randint(1, 6))]
        rows.sort(key=lambda r: r[2])
        ids = lambda: ''.join(self.rng.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(6))
        return [{'id': ids(), 'amount': price(c, self.rng), 'category': c, 'note': n,
                 'date': (self.today - timedelta(back)).isoformat()} for n, c, back in rows]

    def list_text(self, rows):
        if not rows:
            return "You haven't added any expenses yet."
        shown = ', '.join(f"{r['note']} {rs(r['amount'])} ({self.day_word(date.fromisoformat(r['date']))})" for r in rows[:3])
        return f'You have {len(rows)} expenses. Latest: {shown}.'

    def json(self):
        return {'tools': list(self.tools.values()), 'messages': self.messages}


def totals(rows):
    by = {}
    for r in rows:
        by[r['category']] = by.get(r['category'], 0) + r['amount']
    return sum(by.values()), by
