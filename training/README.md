# Training the offline model

Hisaab's offline brain can be FunctionGemma 270M, fine-tuned to run an expense tracker through function calls. These files make that model.

It isn't tied to Hisaab or to Nepal. Each training chat imagines an app: its name, its system prompt (Hisaab's half the time, otherwise another app's, from a page of rules to one line), one of 12 currencies (with cents where they're used), one of four category lists, Hisaab's tool names or another app's (`add_expense`, `logExpense` with `description`, `saveExpense` with `label` and `cost`), full, reworded or one-line tool descriptions, and items from around the world. Users' requests are built from parts (an opener, one of about 45 requests, an ending), so the model learns the task rather than the sentences. It reads and writes English only. Hisaab's own setup is the most common case, so it stays the best fit here. Any app whose tools add, list, delete, summarise or share expenses can use it, as long as it sends its tools in the same chat format.

| File | What it does |
| --- | --- |
| `export-tools.mjs` | Writes `tools.json`: the tool declarations and system prompt exactly as the app sends them (`node training/export-tools.mjs`). |
| `catalog.py`, `phrasings.py`, `prompts.py` | What chats are made of: items, currencies, category lists and tool namings; what users type; other apps' system prompts and tool descriptions. |
| `basics.py`, `chats.py`, `generators.py`, `chats_more.py` | Builds one chat: its imagined app, then one function per kind of chat (add, list, total, delete, share, small talk). |
| `make_dataset.py` | Builds `train` (6,000 chats), `dev` and `test` sets. Dev and test use only items, wordings, system prompts, tool descriptions, a category list and tool names that training never sees. |
| `finetune_functiongemma.ipynb` | Colab notebook: scores the base model, fine-tunes it, scores it again and pushes the weights to Hugging Face. |
| `to_onnx.py` | Puts the trained weights into onnx-community's `q4f16` browser graph. `--check` with the base weights must rebuild the original file exactly. |
| `IMPROVING_ACCURACY.md` | Where the model goes wrong today (v2: 58.5% in the browser) and the plan to get it above 80%. |
| `eval_onnx.mjs` | Scores the browser file on the test set in Node, with the app's own parser (`node training/eval_onnx.mjs MODEL test.jsonl [LIMIT] [WRONG_JSONL]`). |

The order: change the tools in the app, run `export-tools.mjs`, run the notebook in Colab, then `to_onnx.py` and upload the result next to the weights. Last, set `revision` in `src/agent/models.ts` to the upload's commit, so devices with the old model download the new one.

Dates: the model copies the user's words (`yesterday`, `last friday`, `28 nov`) and the app turns them into `YYYY-MM-DD`. A 270M model is unreliable at date maths; code isn't.
