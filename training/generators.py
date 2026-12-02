# One function per kind of chat: adds, lists, totals, deletes, shares, small talk and switched-off tools.
# Concept: an agent's skills are the cases it was taught, including when to ask and when to refuse.
import catalog as C
from chats import WEEKDAYS, nice, pool, resolve

# How often each kind appears. Adds are what people do most; deletes need two steps, so they get more.
MIX = [('add', 34), ('add_two', 6), ('add_rule', 7), ('missing', 6), ('list', 8), ('summary', 11),
       ('delete', 13), ('share', 6), ('chat', 6), ('local_chat', 2)]


def when(ex):
    return ex.rng.choice(pool(C.WHEN, ex.test)) if ex.rng.random() < 0.35 else ('', None)


def add_args(amount, cat, note, phrase):
    args = {'amount': amount, 'category': cat, 'note': note}
    return {**args, 'date': phrase} if phrase else args


def phrasing(ex):
    """A way of saying "I spent this": English, or now and then the language that goes with the currency."""
    local = C.LOCAL.get(ex.word)
    if local and ex.rng.random() < 0.25:
        return ex.rng.choice(local[-1:] if ex.test else local[:-1])
    template = ex.rng.choice(C.ADD_TEST if ex.test else C.ADD_TRAIN)
    if '{when}' not in template:
        return template, None  # no date said, so none passed
    said, phrase = when(ex)
    return template.replace('{when}', said), phrase


def add(ex, rule=None):
    _, said, note, cat, kind, amount = ex.item()
    text, phrase = phrasing(ex)
    ex.user(text.format(item=said, amt=ex.amount_text(amount)))
    if not ex.has('addExpense'):
        return ex.switched_off('add expenses')
    if rule and refused(ex, rule, kind, amount):
        return
    ex.call(('addExpense', add_args(amount, cat, note, phrase)))
    if ex.rng.random() < 0.15:  # the app usually confirms in code; sometimes show the model the result too
        saved = {'id': 'x1y2z3', **add_args(amount, cat, note, None), 'date': resolve(phrase, ex.today).isoformat()}
        ex.respond(('addExpense', {'ok': True, 'expense': saved}))
        ex.say(f'Added {ex.money(amount)} for {note}.')


def food_words(ex):
    cats = sorted({ex.kind_to_cat['dining'], ex.kind_to_cat['groceries']})
    return ' and '.join(ex.cat_words(c) for c in cats)


def refused(ex, rule, kind, amount):
    """A rule written into addExpense's description in Studio. True when it says no."""
    ex.tools['addExpense']['function']['description'] = rule
    day = next((d for d in WEEKDAYS if d in rule), None)
    if day:
        if day == ex.weekday:
            ex.say(f"Sorry, I can't add expenses on {day}s.")
            return True
    elif 'Only use this for' in rule and kind not in ('dining', 'groceries'):
        ex.say(f'I can only add {food_words(ex)} expenses.')
        return True
    elif 'over' in rule and amount > ex.cap:
        ex.say(f"That's over {ex.money(ex.cap)}, so I can't add it.")
        return True
    return False


def add_rule(ex):
    rule = ex.rng.choice(C.RULES)
    ex.cap = nice(50 * ex.rate)
    # Half the weekday rules name today, so both outcomes are taught.
    day = ex.weekday if ex.rng.random() < 0.5 else ex.rng.choice(WEEKDAYS)
    add(ex, rule.format(weekday=day, food=food_words(ex), cap=ex.money(ex.cap)))


def add_two(ex):
    (_, s1, n1, c1, _, a1), (_, s2, n2, c2, _, a2) = ex.item(), ex.item()
    joiner = ex.rng.choice([' and ', ', ', ' + '])
    ex.user(f'{s1} {ex.amount_text(a1)}{joiner}{s2} {ex.amount_text(a2)}')
    if not ex.has('addExpense'):
        return ex.switched_off('add expenses')
    ex.call(('addExpense', add_args(a1, c1, n1, None)), ('addExpense', add_args(a2, c2, n2, None)))


def missing(ex):
    _, said, _, _, _, amount = ex.item()
    when_said, _ = when(ex)
    if ex.rng.random() < 0.6:
        ex.user(ex.rng.choice(pool(C.MISSING_AMOUNT, ex.test)).format(item=said, when=when_said))
        ex.say(f'How much was the {said.lower()}?')
    else:
        ex.user(ex.rng.choice(pool(C.MISSING_ITEM, ex.test)).format(amt=ex.amount_text(amount), when=when_said))
        ex.say(f'What was the {ex.money(amount)} for?')


def list(ex):  # noqa: A001 (named after the kind of chat)
    cat = ex.rng.choice([*ex.scheme])
    if ex.rng.random() < 0.3:
        ex.user(ex.rng.choice(pool(C.LIST_CATEGORY, ex.test)).format(cat=ex.cat_words(cat)))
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


from chats_more import chat, delete, local_chat, share, summary  # noqa: E402,F401  (the longer kinds)
