# The pieces every training chat is made of: a random day, currency, categories, tool settings, calls and replies.
# Concept: fine-tuning data must look like what apps really send, or the model learns the wrong thing.
import json
import math
from datetime import date, timedelta
from pathlib import Path

import catalog as C
import phrasings as P
import prompts as R
from basics import MONTHS, WEEKDAYS, made_up_name, nice, rename, tidy

HERE = Path(__file__).parent
SPEC = json.loads((HERE / 'tools.json').read_text())
HISAAB_CATEGORIES = ['food', 'travel', 'bills', 'shopping', 'other']


class Example:
    """One chat in one imagined app: its day, currency, categories, tool names and Studio edits."""

    def __init__(self, rng, test):
        self.rng, self.test = rng, test
        self.today = date(2026, 1, 1) + timedelta(rng.randrange(365))
        self.weekday = WEEKDAYS[self.today.weekday()]
        pick = lambda options: rng.choices(options, [o[0] for o in options])[0]
        _, self.word, self.rate, self.cents, self.forms, self.reply_form = pick(C.CURRENCIES)
        # The test set mixes in a category list and tool names that training never shows.
        unseen = test and rng.random() < 0.3
        self.scheme = pick(C.SCHEMES_TEST if unseen else C.SCHEMES)[1]
        self.kind_to_cat = {kind: cat for cat, kinds in self.scheme.items() for kind in kinds}
        _, self.names, self.keys = pick(C.NAMINGS_TEST if test and rng.random() < 0.3 else C.NAMINGS)
        self.app = rng.choice(C.APP_NAMES_TEST if test else C.APP_NAMES)
        self.persona = ''
        self.tools = self.make_tools()
        self.messages = [{'role': 'system', 'content': self.system()}]

    def system(self):
        """Hisaab's prompt half the time; otherwise another app's, from a full page of rules to one line."""
        if self.rng.random() < 0.5:
            text = SPEC['system'].replace('Hisaab', self.app).replace('rupees', self.word)
            if self.rng.random() < 0.2:
                self.persona = self.rng.choice(C.PERSONAS)
                text += '\n' + SPEC['persona'].replace('{PERSONA}', self.persona)
            return text.replace('{DATE}', self.today.isoformat()).replace('{WEEKDAY}', self.weekday)
        text = self.rng.choice(R.SYSTEMS_TEST if self.test else R.SYSTEMS)
        return text.format(app=self.app, cur=self.word, date=self.today.isoformat(), weekday=self.weekday)

    def make_tools(self):
        cats = list(self.scheme)
        text = json.dumps(SPEC['tools']).replace('rupees', self.word)
        text = text.replace(json.dumps(HISAAB_CATEGORIES), json.dumps(cats))  # the category enums
        text = text.replace('\\"other\\"', json.dumps(json.dumps(cats[-1]))[1:-1])  # 'Use "other" if none fits.'
        tools = {t['function']['name']: t for t in json.loads(text)}
        style = self.rng.choices(['full', 'reworded', 'bare'], [50, 30, 20])[0]
        for name, tool in tools.items():
            if style == 'bare' or (style == 'reworded' and self.rng.random() < 0.7):
                tool['function']['description'] = R.REWORDINGS_TEST[name] if self.test else self.rng.choice(R.REWORDINGS[name])
            if style == 'bare':  # one line per tool and no notes on the arguments
                for arg in tool['function']['parameters']['properties'].values():
                    arg.pop('description', None)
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
        if self.rng.random() < 0.33:
            parts = {k: self.rng.choice(v) for k, v in C.PARTS.items()}
            label = self.rng.choice(C.COMPOSED[kind]).format(name=made_up_name(self.rng), **parts)
        else:
            label = self.rng.choice(C.ITEMS[kind][-2:] if self.test else C.ITEMS[kind][:-2])
        said = label if self.rng.random() < 0.3 else label.lower()
        return label, said, said[0].upper() + said[1:], self.kind_to_cat[kind], kind, self.price(kind)

    def cat_words(self, cat):
        return cat.lower().replace('_', ' ')

    def has(self, name):
        return name in self.tools

    def user(self, text, style=None):
        """What the user types; with a style (s, i or q), sometimes with an opener, an ending or a capital."""
        if style:
            style = 'q' if text.rstrip().endswith('?') else style
            if self.rng.random() < 0.2:
                text = self.rng.choice(P.OPENERS[style]) + text[0].lower() + text[1:]
            if self.rng.random() < 0.15:
                text += self.rng.choice([' thanks', ' please'] if style == 'q' else P.ENDINGS)
            if self.rng.random() < 0.25:
                text = text[0].upper() + text[1:]
        self.messages.append({'role': 'user', 'content': tidy(text)})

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
        ids = lambda: ''.join(self.rng.choice('0123456789abcdef') for _ in range(8))  # the app shows models 8 hex characters of a UUID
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
