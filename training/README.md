# Training the offline model

Hisaab's offline brain can be FunctionGemma 270M, fine-tuned to run an expense tracker through function calls. These files make that model.

It isn't tied to Hisaab or to Nepal. Each training chat imagines an app: its name, one of 12 currencies (with cents where they're used), one of four category lists, Hisaab's tool names or another app's (`add_expense`, `logExpense` with `description`), items from around the world, and now and then Hindi, Nepali, Spanish, French or Portuguese. Hisaab's own setup is the most common case, so it stays the best fit here. Any app whose tools add, list, delete, summarise or share expenses can use it, as long as it sends its tools in the same chat format.

| File | What it does |
| --- | --- |
| `export-tools.mjs` | Writes `tools.json`: the tool declarations and system prompt exactly as the app sends them (`node training/export-tools.mjs`). |
| `catalog.py`, `chats.py`, `generators.py`, `chats_more.py` | The pieces of the training chats: items, currencies, category lists, tool namings, phrasings, Studio edits, and one function per kind of chat. |
| `make_dataset.py` | Builds `train`, `dev` and `test` sets. Dev and test use only items and phrasings training never sees. |
| `finetune_functiongemma.ipynb` | Colab notebook: scores the base model, fine-tunes it, scores it again and pushes the weights to Hugging Face. |
| `to_onnx.py` | Puts the trained weights into onnx-community's `q4f16` browser graph. `--check` with the base weights must rebuild the original file exactly. |

The order: change the tools in the app, run `export-tools.mjs`, run the notebook in Colab, then `to_onnx.py` and upload the result next to the weights.

Dates: the model copies the user's words (`yesterday`, `last friday`, `28 nov`) and the app turns them into `YYYY-MM-DD`. A 270M model is unreliable at date maths; code isn't.
