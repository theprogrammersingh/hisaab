# The multi-step kinds of chat: totals, deleting by name (look up, then delete), sharing, and small talk.
# Concept: the agent loop. A call's result comes back, and the model decides the next step from it.
from datetime import date

import catalog as C
from chats import pool, resolve, totals


def look_up(ex, rows, phrase=None):
    """Totals from getSummary, or from the list when the app has no getSummary. False when neither is on."""
    total, by = totals(rows)
    if ex.has('getSummary'):
        ex.call(('getSummary', {'date': phrase} if phrase else {}))
        period = resolve(phrase, ex.today).isoformat() if phrase else 'all time'
        ex.respond(('getSummary', {'period': period, 'total': total, 'count': len(rows), 'byCategory': by}))
    elif ex.has('listExpenses'):
        ex.call(('listExpenses', {}))
        ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    else:
        ex.switched_off('look up your spending')
        return False
    return True


def summary(ex):
    cat = ex.rng.choice([*ex.scheme])
    phrase = None
    if ex.rng.random() < 0.3:
        text, phrase = ex.rng.choice(pool(C.SUMMARY_DAY, ex.test))
    else:
        text = ex.rng.choice(pool(C.SUMMARY, ex.test))
    ex.user(text.format(cat=ex.cat_words(cat)))
    rows = ex.fake_list()
    if phrase:
        rows = [r for r in rows if r['date'] == resolve(phrase, ex.today).isoformat()]
    if not look_up(ex, rows, phrase):
        return
    total, by = totals(rows)
    if '{cat}' in text:
        return ex.say(f'You spent {ex.money(by.get(cat, 0))} on {ex.cat_words(cat)}.')
    where = f' {phrase}' if phrase in ('today', 'yesterday') else f' on {phrase}' if phrase else ' in total'
    parts = ', '.join(f'{c} {ex.money(n)}' for c, n in by.items())
    ex.say(f'You spent {ex.money(total)}{where}' + (f': {parts}.' if parts else '.'))


def delete(ex):
    label, said, _, _, kind, _ = ex.item()
    if ex.rng.random() < 0.2:
        ex.user(ex.rng.choice(pool(C.DELETE_LAST, ex.test)))
        label = None
    else:
        ex.user(ex.rng.choice(pool(C.DELETE, ex.test)).format(item=said, day=ex.rng.choice(['today', 'yesterday'])))
    if not ex.has('deleteExpense'):
        return ex.switched_off('delete expenses')
    if not ex.has('listExpenses'):
        return ex.say("I can't look up the expense to delete right now: listing is switched off.")
    find_match(ex, label, kind)


def find_match(ex, label, kind):
    """Look the expense up, then delete it, ask which one, or say it isn't there."""
    said = ex.messages[-1]['content']
    if label:
        copies = ex.rng.choices([0, 1, 2], [15, 70, 15])[0]
        rows = ex.fake_list(must=[(label, kind)] * copies, size=ex.rng.randint(1, 5), avoid=label)
    else:
        rows = ex.fake_list()
    ex.call(('listExpenses', {}))
    ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    matches = [r for r in rows if r['note'] == label] if label else rows[:1]
    if label and ' from ' in said:  # "the coffee from yesterday": the day narrows it down
        day = resolve(said.rsplit(' ', 1)[-1], ex.today).isoformat()
        matches = [r for r in matches if r['date'] == day] or matches
    if not matches:
        return ex.say(f"I couldn't find a {label} expense.")
    if len(matches) > 1:
        options = ' and '.join(f"{ex.money(r['amount'])} ({ex.day_word(date.fromisoformat(r['date']))})" for r in matches[:2])
        return ex.say(f'You have {len(matches)} {label} expenses: {options}. Which one should I delete?')
    hit = matches[0]
    ex.call(('deleteExpense', {'id': hit['id']}))
    if ex.rng.random() < 0.3:
        ex.respond(('deleteExpense', {'ok': True, 'deleted': hit}))
        ex.say(f"Deleted {hit['note']}, {ex.money(hit['amount'])}.")


def share(ex):
    if ex.rng.random() < 0.35:
        line = ex.rng.choice(pool(C.SHARE_LINES, ex.test))
        ex.user(ex.rng.choice(pool(C.SHARE_TEXT, ex.test)).format(text=line))
        if not ex.has('shareSummary'):
            return ex.switched_off('share')
        return ex.call(('shareSummary', {'text': line}))
    ex.user(ex.rng.choice(pool(C.SHARE_TOTAL, ex.test)))
    if not ex.has('shareSummary'):
        return ex.switched_off('share')
    rows = ex.fake_list()
    if look_up(ex, rows):
        total, by = totals(rows)
        parts = ', '.join(f'{c} {ex.money(n)}' for c, n in by.items())
        ex.call(('shareSummary', {'text': f"I've spent {ex.money(total)} so far: {parts}."}))


def chat(ex):
    said, reply = ex.rng.choice(pool(C.CHAT, ex.test))
    ex.user(said)
    ex.say(reply)


def local_chat(ex):
    """Small talk when the persona asks for another language."""
    ex.persona = ex.rng.choice(sorted(C.CHAT_LOCAL))
    ex.messages[0]['content'] = ex.messages[0]['content'].split('\nExtra')[0] + f'\nExtra instructions from the app owner: {ex.persona}'
    said, reply = ex.rng.choice(C.CHAT_LOCAL[ex.persona])
    ex.user(said)
    ex.say(reply)

