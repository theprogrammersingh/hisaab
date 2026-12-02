# One function per kind of chat: adds, lists, totals, deletes, shares, small talk and switched-off tools.
# Concept: an agent's skills are the cases it was taught, including when to ask and when to refuse.
import catalog as C
from chats import WEEKDAYS, amount_text, pool, price, resolve, rs

# How often each kind appears. Adds are what people do most; deletes need two steps, so they get more.
MIX = [('add', 34), ('add_two', 6), ('add_rule', 7), ('missing', 6), ('list', 8), ('summary', 11),
       ('delete', 13), ('share', 6), ('chat', 6), ('nepali_chat', 1)]


def item(ex):
    note, cat = ex.rng.choice(C.split_items(ex.test))
    return note, cat, price(cat, ex.rng)


def when(ex):
    return ex.rng.choice(pool(C.WHEN, ex.test)) if ex.rng.random() < 0.35 else ('', None)


def add_args(note, cat, amount, phrase):
    args = {'amount': amount, 'category': cat, 'note': note}
    return {**args, 'date': phrase} if phrase else args


def add(ex, rule=None):
    note, cat, amount = item(ex)
    said, phrase = when(ex)
    if ex.rng.random() < 0.15:
        text, phrase = ex.rng.choice(C.NEPALI_TEST if ex.test else C.NEPALI_TRAIN)
        said = ''
    else:
        text = ex.rng.choice(C.ADD_TEST if ex.test else C.ADD_TRAIN)
    ex.user(text.format(item=note.lower(), amt=amount_text(amount, ex.rng), when=said))
    if not ex.has('addExpense'):
        return ex.switched_off('add expenses')
    if rule and refused(ex, rule, cat, amount):
        return
    ex.call(('addExpense', add_args(note, cat, amount, phrase)))
    if ex.rng.random() < 0.15:  # the app usually confirms in code; sometimes show the model the result too
        ex.respond(('addExpense', {'ok': True, 'expense': {'id': 'x1y2z3', **add_args(note, cat, amount, None),
                                                           'date': resolve(phrase, ex.today).isoformat()}}))
        ex.say(f'Added {rs(amount)} for {note}.')


def refused(ex, rule, cat, amount):
    """A rule written into addExpense's description in Studio. True when it says no."""
    ex.tools['addExpense']['function']['description'] = rule
    day = next((d for d in WEEKDAYS if d in rule), None)
    if day:
        if day == ex.weekday:
            ex.say(f"Sorry, I can't add expenses on {day}s.")
            return True
    elif 'food' in rule and cat != 'food':
        ex.say('I can only add food expenses.')
        return True
    elif '5,000' in rule and amount > 5000:
        ex.say("That's over Rs 5,000, so I can't add it.")
        return True
    return False


def add_rule(ex):
    rule = ex.rng.choice(C.RULES)
    if '{weekday}' in rule:  # half the time the rule names today, so both outcomes are taught
        day = ex.weekday if ex.rng.random() < 0.5 else ex.rng.choice(WEEKDAYS)
        rule = rule.format(weekday=day)
    add(ex, rule)


def add_two(ex):
    (n1, c1, a1), (n2, c2, a2) = item(ex), item(ex)
    joiner = ex.rng.choice([' and ', ', ', ' + '])
    ex.user(f'{n1.lower()} {amount_text(a1, ex.rng)}{joiner}{n2.lower()} {amount_text(a2, ex.rng)}')
    if not ex.has('addExpense'):
        return ex.switched_off('add expenses')
    ex.call(('addExpense', add_args(n1, c1, a1, None)), ('addExpense', add_args(n2, c2, a2, None)))


def missing(ex):
    note, cat, amount = item(ex)
    said, _ = when(ex)
    if ex.rng.random() < 0.6:
        ex.user(ex.rng.choice(pool(C.MISSING_AMOUNT, ex.test)).format(item=note.lower(), when=said))
        ex.say(f'How much was the {note.lower()}?')
    else:
        ex.user(ex.rng.choice(pool(C.MISSING_ITEM, ex.test)).format(amt=amount_text(amount, ex.rng), when=said))
        ex.say(f'What was the {rs(amount)} for?')


def list(ex):  # noqa: A001 (named after the kind of chat)
    cat = ex.rng.choice(['food', 'travel', 'bills', 'shopping', 'other'])
    if ex.rng.random() < 0.3:
        ex.user(ex.rng.choice(pool(C.LIST_CATEGORY, ex.test)).format(cat=cat))
        args = {'category': cat}
    else:
        ex.user(ex.rng.choice(pool(C.LIST, ex.test)))
        args, cat = {}, None
    if not ex.has('listExpenses'):
        return ex.switched_off('list expenses')
    rows = [r for r in ex.fake_list() if not cat or r['category'] == cat] if ex.rng.random() < 0.9 else []
    ex.call(('listExpenses', args))
    ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    ex.say(ex.list_text(rows))


from chats_more import chat, delete, nepali_chat, share, summary  # noqa: E402,F401  (the longer kinds)
