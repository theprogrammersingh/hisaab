# Builds FunctionGemma training, dev and test sets for Hisaab: python3 make_dataset.py [out_dir]
# Concept: fine-tuning. Thousands of worked examples teach a 270M model when to call which tool.
import json
import random
import sys
from pathlib import Path

import generators
from chats import Example


def build(count, seed, test):
    rng = random.Random(seed)
    kinds, weights = zip(*generators.MIX)
    rows, seen = [], set()
    while len(rows) < count:
        kind = rng.choices(kinds, weights)[0]
        ex = Example(rng, test)
        getattr(generators, kind)(ex)
        row = {'kind': kind, **ex.json()}
        key = json.dumps(row, sort_keys=True)
        if key not in seen:  # exact repeats teach nothing new
            seen.add(key)
            rows.append(row)
    return rows


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'data'
    out.mkdir(exist_ok=True)
    # dev and test use only held-out items, wordings, prompts, a category list and tool names: real generalisation.
    for name, count, seed, test in [('train', 6000, 1, False), ('dev', 300, 2, True), ('test', 500, 3, True)]:
        rows = build(count, seed, test)
        (out / f'{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
        print(f'{name}: {len(rows)} chats')
