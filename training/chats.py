# The pieces every training chat is made of: a random day, currency, categories, tool settings, calls and replies.
# Concept: fine-tuning data must look like what apps really send, or the model learns the wrong thing.
import copy
import json
import math
import re
from datetime import date, timedelta
from pathlib import Path

import catalog as C

HERE = Path(__file__).parent
SPEC = json.loads((HERE / 'tools.json').read_text())
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
HISAAB_CATEGORIES = ['food', 'travel', 'bills', 'shopping', 'other']


def pool(items, test):
    """Hold out the last fifth of every phrasing list for the test set."""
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


class Example:
    """One chat in one imagined app: its day, currency, categories, tool names and Studio edits."""

    def __init__(self, rng, test):
        self.rng, self.test = rng, test
        self.today = date(2026, 1, 1) + timedelta(rng.randrange(365))
        self.weekday = WEEKDAYS[self.today.weekday()]
        pick = lambda options: rng.choices(options, [o[0] for o in options])[0]
        _, self.word, self.rate, self.cents, self.forms, self.reply_form = pick(C.CURRENCIES)
        self.scheme = pick(C.SCHEMES)[1]
        self.kind_to_cat = {kind: cat for cat, kinds in self.scheme.items() for kind in kinds}
        _, self.names, self.keys = pick(C.NAMINGS)
        self.persona = rng.choice(C.PERSONAS) if rng.random() < 0.2 else ''
        self.tools = self.make_tools()
        system = SPEC['system'].replace('{DATE}', self.today.isoformat()).replace('{WEEKDAY}', self.weekday)
        system = system.replace('Hisaab', rng.choice(C.APP_NAMES)).replace('rupees', self.word)
        if self.persona:
            system += '\n' + SPEC['persona'].replace('{PERSONA}', self.persona)
        self.messages = [{'role': 'system', 'content': system}]

    def make_tools(self):
        cats = list(self.scheme)
        text = json.dumps(SPEC['tools']).replace('rupees', self.word)
        text = text.replace(json.dumps(HISAAB_CATEGORIES), json.dumps(cats))  # the category enums
        text = text.replace('\\"other\\"', json.dumps(json.dumps(cats[-1]))[1:-1])  # 'Use "other" if none fits.'
        tools = {t['function']['name']: t for t in json.loads(text)}
        for name, tool in tools.items():
            if self.rng.random() < 0.2:
                tool['function']['description'] = self.rng.choice(C.REWORDINGS[name])
        for name in list(tools):
            if self.rng.random() < (0.35 if name == 'getSummary' else 0.08):  # the starter app has no getSummary
                del tools[name]
        return tools

    # Money in this example's currency.
    def price(self, kind):
        low, high = C.USD[kind]
        v = math.exp(self.rng.uniform(math.log(low), math.log(high))) * self.rate
        if self.cents and v < 200 and self.rng.random() < 0.5:
            v = round(v, 2)
            return int(v) if v == int(v) else v
        return max(1, int(round(v)) if v < 20 else int(round(v / 5) * 5) if v < 1000 else int(nice(v) if v > 1e5 else round(v, -2)))

    def money(self, n):
        return self.reply_form.format(n=f'{n:,.2f}' if n != int(n) else f'{int(n):,}')

    def amount_text(self, n):
        if n != int(n):
            number = self.rng.choice([f'{n:.2f}', f'{n:g}'])
        elif n >= 1000 and self.rng.random() < 0.4:
            number = f'{n:,}'
        else:
            number = str(n)
        if n >= 1000 and n % 100 == 0 and self.rng.random() < 0.15:
            return f'{n / 1000:g}k'
        return number if self.rng.random() < 0.3 else self.rng.choice(self.forms).format(n=number)

    def item(self):
        """(label in the list, what the user types, the note to save, category, kind, amount)."""
        kind = self.rng.choice(list(C.ITEMS))
        label = self.rng.choice(C.ITEMS[kind][-2:] if self.test else C.ITEMS[kind][:-2])
        said = label if self.rng.random() < 0.3 else label.lower()
        return label, said, said[0].upper() + said[1:], self.kind_to_cat[kind], kind, self.price(kind)

    def cat_words(self, cat):
        return cat.lower().replace('_', ' ')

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
        """Saved expenses, newest first: the (label, kind) pairs in `must`, plus random others (never `avoid`)."""
        rows = [(label, kind, self.rng.randrange(6)) for label, kind in must]
        fillers = [(label, kind) for kind, labels in C.ITEMS.items() for label in labels[:-2] if label != avoid]
        rows += [(n, k, self.rng.randrange(10)) for n, k in self.rng.sample(fillers, size or self.rng.randint(1, 6))]
        rows.sort(key=lambda r: r[2])
        ids = lambda: ''.join(self.rng.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(6))
        return [{'id': ids(), 'amount': self.price(k), 'category': self.kind_to_cat[k], 'note': n,
                 'date': (self.today - timedelta(back)).isoformat()} for n, k, back in rows]

    def list_text(self, rows):
        if not rows:
            return "You haven't added any expenses yet."
        shown = ', '.join(f"{r['note']} {self.money(r['amount'])} ({self.day_word(date.fromisoformat(r['date']))})" for r in rows[:3])
        return f'You have {len(rows)} expenses. Latest: {shown}.'

    def json(self):
        """The chat, with tool names and argument keys as this imagined app names them."""
        tools = [rename(t, self.names, self.keys) for t in self.tools.values()]
        messages = [rename(m, self.names, self.keys) if m['role'] in ('tool',) or 'tool_calls' in m else m for m in self.messages]
        return {'tools': tools, 'messages': messages}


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
