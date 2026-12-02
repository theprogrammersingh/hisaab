# Training the offline model

Hisaab's offline brain can be FunctionGemma 270M, fine-tuned on Hisaab's own tools. These files make that model.

| File | What it does |
| --- | --- |
| `export-tools.mjs` | Writes `tools.json`: the tool declarations and system prompt exactly as the app sends them (`node training/export-tools.mjs`). |
| `catalog.py`, `chats.py`, `generators.py`, `chats_more.py` | The pieces of the training chats: items, phrasings, Studio edits, and one function per kind of chat. |
| `make_dataset.py` | Builds `train`, `dev` and `test` sets. Dev and test use only items and phrasings training never sees. |
| `finetune_functiongemma.ipynb` | Colab notebook: scores the base model, fine-tunes it, scores it again and pushes the weights to Hugging Face. |
| `to_onnx.py` | Puts the trained weights into onnx-community's `q4f16` browser graph. `--check` with the base weights must rebuild the original file exactly. |

The order: change the tools in the app, run `export-tools.mjs`, run the notebook in Colab, then `to_onnx.py` and upload the result next to the weights.

Dates: the model copies the user's words (`yesterday`, `last friday`, `28 nov`) and the app turns them into `YYYY-MM-DD`. A 270M model is unreliable at date maths; code isn't.
