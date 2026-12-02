# Improving the offline model: from 58.5% to more than 80%

This is a plan, not work in progress. It covers what is holding the fine-tuned FunctionGemma back today, and what could lift it above 80% of test turns right **in the browser file the app actually runs**.

## Where we are (v2, 2 December 2026)

| Model | Right turns on the v2 test set (679 turns) |
|---|---|
| FunctionGemma 270M, before fine-tuning | 36.0% (150 turns) |
| v1 fine-tune, browser file | 47.1% |
| v2 fine-tune, PyTorch (Colab) | 64.9% |
| **v2 fine-tune, browser file (live in the app)** | **58.5%** |

A turn is right only when the tool names and every argument match exactly, or the model correctly replies in text.

### By kind of request (browser file)

| Kind | Right | What it tests |
|---|---|---|
| summary | 102/107 (95%) | "How much did I spend on food?" |
| missing | 36/38 (95%) | Asking back when the amount is missing |
| list | 54/67 (81%) | "Show my expenses" |
| chat | 40/51 (78%) | Small talk and off-topic questions answered in text |
| add | 89/190 (47%) | One expense |
| delete | 44/97 (45%) | List first, then delete the right id |
| share | 18/54 (33%) | Share a given text |
| add_two | 8/45 (18%) | Two expenses in one message |
| add_rule | 6/30 (20%) | An add that a rule in the system prompt changes or forbids |

### Hisaab's own tools vs other apps' tools

The test set deliberately includes tool names, argument names, category schemes and system prompts that training never shows, to measure how well the model works in *any* expense app. That is the hard part:

| Tools in the chat | Right |
|---|---|
| Hisaab's own (`addExpense`, `listExpenses`, …) | 190/288 (66.0%) |
| Another app's naming | 207/391 (52.9%) |
| `createExpense(price, title, …)`: a naming training never shows | 66/175 (37.7%) |

The app itself only ever uses Hisaab's own tools, so the app sees something close to the 66% figure today. The 80% goal should be met on **both** numbers, because the model is meant to stay general-purpose.

## What goes wrong

Of the 282 wrong turns in the browser file:

| Mistake | Turns | Example |
|---|---|---|
| Leaves out an argument whose name it hasn't seen (`price`, `title`) | ~65 | "Um got xbox game pass, it was 705" → `createExpense{category, title}` with no `price` |
| Wrong category | 46 | "plumber was NPR 74700" → `travel` (want `bills`); "yoga class" → `transport` |
| Calls a tool when it should reply in text | 45 | "what is the capital of peru?" → `getExpenses{}`; adds that a system-prompt rule forbids |
| Two expenses in one message go wrong | 37 | One of the two calls has a wrong category, note or missing amount |
| Uses a tool name it remembers instead of the one it was given | 36 | `fetchExpenses` → `getExpenses`; `expenseTotals` → `totals` |
| Share: writes its own text instead of copying the user's | 28 | "share the text Don't forget the electricity bill" → a spending summary |
| Note not copied exactly | 21 | "tuk-tuk" → "tuk-travel"; "Record 121.56 reais spent on Cereal" → note "record" |
| Replies in text when it should call a tool | 14 | |
| Wrong id when deleting | 10 | |

Also seen in the app: "paid 2.5k for the electricity bill" → Rs 25,000.

### Why, in short

1. **Too little variety in training.** The 6,000 training chats use only **4 tool namings** and **4 category schemes**. The test brings new ones, and the model falls back on the names it memorised. More chats of the same kind will not fix this; more *different* chats will.
2. **The wrong checkpoint can win.** Validation loss was lowest at step 300 and rose after that, so step 300 was kept. Loss is only a stand-in: the checkpoint with the best *turn accuracy* may be a different one.
3. **4-bit weights cost about 6 points** (64.9% in PyTorch, 58.5% in the browser).
4. **A 270M model copies unusual words poorly** at 4 bits (tuk-tuk → tuk-travel).

## The plan

The steps are in the order to try them, cheapest and surest first. The expected gains are rough guesses from the error counts above, not measurements; re-score after each step with `eval_onnx.mjs` on the same test set.

### 1. Make training as varied as the test (biggest gain)

In `catalog.py`, `chats.py` and `prompts.py`:

- **Generate tool namings instead of listing them.** Build each chat's tools from pools of parts, so training sees hundreds of combinations:
  - verbs: add, create, log, record, save, new, insert, put
  - nouns: expense, spending, transaction, purchase, entry, item
  - styles: camelCase, snake_case, kebab-case, plain
  - amount argument: amount, price, cost, value, total, sum
  - note argument: note, title, description, label, memo, name, item
  - category argument: category, group, type, tag, bucket
  - id argument: id, expenseId, entry_id, key

  Keep a few whole namings test-only, so the test still measures generalisation.
- **Generate category schemes.** Sample 4–8 categories from a pool of about 40 (food, groceries, dining, transport, travel, bills, utilities, housing, rent, health, fitness, subscriptions, entertainment, shopping, clothing, education, gifts, pets, kids, personal care, other…). Map each item to the closest one, so the model learns to *read the list it is given*.
- **Many more items**, and items that are made-up words (already started with `made_up_name`), so that copying the user's word becomes the habit rather than recalling a known word.
- **Each tool's description rewritten many ways**, including very short ones, so the model relies on the schema rather than one wording.

Expected effect: most of the "missing argument", "wrong tool name" and "wrong category" turns, roughly +10 to +15 points.

### 2. Teach the weak kinds of request directly

- **Share (33%):** many more chats where the text to share is given and must be copied word for word, next to chats where the model is asked to write a summary. The contrast teaches when to copy.
- **Two expenses in one message (18%):** more of them, with joining words ("and", "plus", ",", "also", new lines), different orders and mixed currencies. Add some with three expenses.
- **System-prompt rules (20%):** many more rules ("never add on Sundays", "amounts over 10,000 need the user to confirm", "only use these categories"), each with chats where the rule applies and chats where it doesn't. Today the model mostly ignores the system prompt.
- **When not to call a tool:** more off-topic questions, thanks and greetings, questions about the app itself, and requests no tool can do ("edit the bus one" when there is no edit tool). They should all get text replies.
- **Deletes:** more chats where the list has look-alike notes, and where nothing matches (reply instead of guessing an id).
- **Amount formats:** 2.5k, 1.2k, 3 lakh, 1.5 crore, 2m, "two hundred", 1,20,000 (Indian grouping), 1.234,56 (European), and currency symbols before or after. `money()` in `chats.py` writes "k" only rarely today.

Expected effect: +5 to +10 points, mostly in share, add_two, add_rule and chat.

### 3. Pick the checkpoint by accuracy, not loss

- In the notebook, score a few hundred dev turns by **generation** (the same exact-match check as `eval_onnx.mjs`) every 150 steps, and keep the best of those. A `TrainerCallback` can do this.
- Make the dev set match the test's *kind* of difference (held-out namings, schemes and prompts), but never use the test set itself.
- Try 2–3 epochs on the larger, more varied data, with that accuracy-based early stopping. The rise in validation loss after step 300 came from training on too narrow a mix; with step 1 done, longer training should help rather than hurt.
- Small sweep: learning rate 2e-5, 5e-5, 1e-4. Keep loss on the model's own turns only.

Expected effect: +2 to +4 points.

### 4. Close the browser gap (about 6 points)

- **First, measure the cost of 4-bit precisely:** convert the same weights to an fp16 ONNX file and score it. If fp16 is near 64.9%, all of the gap is quantisation.
- **8-bit layers, 4-bit embeddings.** Most of the file is the 262k-word embedding table. Keeping the transformer layers in 8 bits (`MatMulNBits` with `bits=8`) and only the embeddings in 4 bits should recover most of the gap for a modest size increase. `to_onnx.py` already writes into an existing graph; this needs an 8-bit graph to write into, or a small change to build one.
- **Quantisation-aware fine-tuning** (train with simulated 4-bit weights for the last part of training), if the file has to stay at 4 bits.

Expected effect: +3 to +5 points in the browser.

### 5. Let the app catch what the model gets wrong (no retraining)

These raise what users see in Hisaab without touching the model, and suit any app that uses it:

- **Constrained decoding.** While the model writes a call, only allow tokens that continue a real tool name after `call:`, and a real argument name after `{` or `,`. It can also refuse to close the call (`}`) until every argument the schema marks as required has been written. With Transformers.js this is a custom `LogitsProcessor` in the worker. It removes made-up tool and argument names outright, and missing required arguments: up to about 36 + 65 turns on the test set.
- **Read amounts in code.** If the user's message has exactly one amount, parse it in the app ("2.5k", "1.2 lakh", "Rs1,000") and use it when the model's amount differs or is missing.
- **Check notes against the message.** If the model's note isn't in the user's message but a close word is, use the user's word ("tuk-tuk", not "tuk-travel").
- **Fallback for categories:** a small keyword map (plumber → bills, yoga → health) when the model's category doesn't fit the item.

Expected effect in the app: +5 to +10 points on Hisaab's own tools. These don't change the general-purpose test score, so report both numbers.

### 6. Better data from people (later)

- **Paraphrase with a larger open model** (such as an open-weight Gemma or Qwen model) to get more natural wordings than templates give. Check every generated chat with the same rules the generator uses, and drop any that don't pass. Check the licence of any model used to make training data.
- **An opt-in "this was wrong" button** in the app that shows the user the turn and lets them copy it into a GitHub issue themselves. Nothing is sent automatically, which keeps the app's front-end-only promise.

### 7. If all of that isn't enough: a bigger base model

- **Gemma 3 1B or Qwen3-0.6B, fine-tuned the same way**, would likely clear 80% but is a 2–3× bigger download (about 600 MB–1 GB) and slower on phones. Keep FunctionGemma as the default for small phones and offer the bigger model as a choice.

## How to know we're done

- Score the browser file (`eval_onnx.mjs`) on the test set, split into **Hisaab's own tools** and **other namings**, and record both in the model card.
- Add the app's own failure cases (such as "2.5k") to the test set before changing anything, so improvements are measured, not assumed.
- Target: **at least 80% on both splits in the browser file**, and no kind of request below 60%. Then the Beta label can come off.

## Rough path to 80%

| Step | Browser score after (guess) |
|---|---|
| Today | 58.5% |
| 1. Varied training data | 68–73% |
| 2. Weak kinds taught directly | 73–78% |
| 3. Accuracy-based checkpoint, longer training | 75–80% |
| 4. 8-bit layers | 78–84% |
| 5. App-side checks (Hisaab's own tools only) | +5–10 on top, in the app |

Steps 1–4 need one new dataset and one or two Colab runs. Step 5 is app code and can be done in parallel.
