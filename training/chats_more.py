# The multi-step kinds of chat: totals, deleting by name (look up, then delete), sharing, and small talk.
# Concept: the agent loop. A call's result comes back, and the model decides the next step from it.
import re
from datetime import date

import phrasings as P
from basics import pool, resolve, totals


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
        said, phrase = ex.rng.choice(pool(P.DAYS, ex.test))
        text = ex.rng.choice(pool(P.SUMMARY_DAY, ex.test)).replace('{day}', said)
    else:
        text = ex.rng.choice(pool(P.SUMMARY, ex.test))
    ex.user(text.format(cat=ex.cat_words(cat)), 'i')
    rows = ex.fake_list()
    if phrase:
        rows = [r for r in rows if r['date'] == resolve(phrase, ex.today).isoformat()]
    if not look_up(ex, rows, phrase):
        return
    total, by = totals(rows)
    if '{cat}' in text:
        return ex.say(f'You spent {ex.money(by.get(cat, 0))} on {ex.cat_words(cat)}.')
    day = ex.day_word(resolve(phrase, ex.today)) if phrase else None
    where = f' {day}' if day in ('today', 'yesterday') else f' on {day}' if day else ' in total'
    parts = ', '.join(f'{c} {ex.money(n)}' for c, n in by.items())
    ex.say(f'You spent {ex.money(total)}{where}' + (f': {parts}.' if parts else '.'))


def delete(ex):
    label, said, _, _, kind, _ = ex.item()
    if ex.rng.random() < 0.2:
        ex.user(ex.rng.choice(pool(P.DELETE_LAST, ex.test)), 'i')
        label = None
    else:
        ex.user(ex.rng.choice(pool(P.DELETE, ex.test)).format(item=said, day=ex.rng.choice(['today', 'yesterday'])), 'i')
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
    named = re.search(r'from (today|yesterday)', said.lower())
    if label and named:  # "the coffee from yesterday": the day narrows it down
        day = resolve(named.group(1), ex.today).isoformat()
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
        line = ex.rng.choice(pool(P.SHARE_LINES, ex.test))
        ex.user(ex.rng.choice(pool(P.SHARE_TEXT, ex.test)).format(text=line), 'i')
        if not ex.has('shareSummary'):
            return ex.switched_off('share')
        return ex.call(('shareSummary', {'text': line}))
    ex.user(ex.rng.choice(pool(P.SHARE_TOTAL, ex.test)), 'i')
    if not ex.has('shareSummary'):
        return ex.switched_off('share')
    rows = ex.fake_list()
    if look_up(ex, rows):
        total, by = totals(rows)
        parts = ', '.join(f'{c} {ex.money(n)}' for c, n in by.items())
        ex.call(('shareSummary', {'text': f"I've spent {ex.money(total)} so far: {parts}."}))


def chat(ex):
    said, reply = ex.rng.choice(P.CHAT_TEST if ex.test else P.CHAT)
    ex.user(said)
    ex.say(reply)

