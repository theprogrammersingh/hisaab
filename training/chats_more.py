# The multi-step kinds of chat: totals, deleting by name (look up, then delete), sharing, and small talk.
# Concept: the agent loop. A call's result comes back, and the model decides the next step from it.
from datetime import date

import catalog as C
from chats import pool, resolve, rs, totals


def summary(ex):
    cat = ex.rng.choice(['food', 'travel', 'bills', 'shopping', 'other'])
    phrase = None
    if ex.rng.random() < 0.3:
        text, phrase = ex.rng.choice(pool(C.SUMMARY_DAY, ex.test))
    else:
        text = ex.rng.choice(pool(C.SUMMARY, ex.test))
    ex.user(text.format(cat=cat))
    rows = ex.fake_list()
    if phrase:
        day = resolve(phrase, ex.today).isoformat()
        rows = [r for r in rows if r['date'] == day]
    total, by = totals(rows)
    where = f' {phrase}' if phrase in ('today', 'yesterday') else f' on {phrase}' if phrase else ' in total'
    if ex.has('getSummary'):
        ex.call(('getSummary', {'date': phrase} if phrase else {}))
        ex.respond(('getSummary', {'period': day if phrase else 'all time', 'total': total, 'count': len(rows), 'byCategory': by}))
    elif ex.has('listExpenses'):  # the starter app has no getSummary: look at the list instead
        ex.call(('listExpenses', {}))
        ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    else:
        return ex.switched_off('look up your spending')
    if '{cat}' in text:
        ex.say(f'You spent {rs(by.get(cat, 0))} on {cat}.')
    else:
        parts = ', '.join(f'{c} {rs(n)}' for c, n in by.items())
        ex.say(f'You spent {rs(total)}{where}' + (f': {parts}.' if parts else '.'))


def delete(ex):
    note, cat = ex.rng.choice(C.split_items(ex.test))
    if ex.rng.random() < 0.2:
        ex.user(ex.rng.choice(pool(C.DELETE_LAST, ex.test)))
        target = None
    else:
        ex.user(ex.rng.choice(pool(C.DELETE, ex.test)).format(item=note.lower(), day=ex.rng.choice(['today', 'yesterday'])))
        target = note
    if not ex.has('deleteExpense'):
        return ex.switched_off('delete expenses')
    if not ex.has('listExpenses'):
        return ex.say("I can't look up the expense to delete right now: listing is switched off.")
    find_match(ex, note, cat, target)


def find_match(ex, note, cat, target):
    """Look the expense up, then delete it, ask which one, or say it isn't there."""
    said = ex.messages[-1]['content']
    if target:
        copies = ex.rng.choices([0, 1, 2], [15, 70, 15])[0]
        rows = ex.fake_list(must=[(note, cat)] * copies, size=ex.rng.randint(1, 5), avoid=note)
    else:
        rows = ex.fake_list()
    ex.call(('listExpenses', {}))
    ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    matches = [r for r in rows if r['note'] == note] if target else rows[:1]
    if target and ' from ' in said:  # "the momo from yesterday": the day narrows it down
        day = resolve(said.rsplit(' ', 1)[-1], ex.today).isoformat()
        matches = [r for r in matches if r['date'] == day] or matches
    if not matches:
        return ex.say(f"I couldn't find a {note} expense.")
    if len(matches) > 1:
        options = ' and '.join(f"{rs(r['amount'])} ({ex.day_word(date.fromisoformat(r['date']))})" for r in matches[:2])
        return ex.say(f'You have {len(matches)} {note} expenses: {options}. Which one should I delete?')
    hit = matches[0]
    ex.call(('deleteExpense', {'id': hit['id']}))
    if ex.rng.random() < 0.3:
        ex.respond(('deleteExpense', {'ok': True, 'deleted': hit}))
        ex.say(f"Deleted {hit['note']}, {rs(hit['amount'])}.")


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
    total, by = totals(rows)
    if ex.has('getSummary'):
        ex.call(('getSummary', {}))
        ex.respond(('getSummary', {'period': 'all time', 'total': total, 'count': len(rows), 'byCategory': by}))
    elif ex.has('listExpenses'):
        ex.call(('listExpenses', {}))
        ex.respond(('listExpenses', {'count': len(rows), 'expenses': rows}))
    parts = ', '.join(f'{c} {rs(n)}' for c, n in by.items())
    ex.call(('shareSummary', {'text': f"I've spent {rs(total)} so far: {parts}."}))


def chat(ex):
    said, reply = ex.rng.choice(pool(C.CHAT, ex.test))
    ex.user(said)
    ex.say(reply)


def nepali_chat(ex):
    ex.persona = C.PERSONAS[0]
    ex.messages[0]['content'] = ex.messages[0]['content'].split('\nExtra')[0] + f'\nExtra instructions from the app owner: {ex.persona}'
    said, reply = ex.rng.choice(C.CHAT_NEPALI)
    ex.user(said)
    ex.say(reply)
