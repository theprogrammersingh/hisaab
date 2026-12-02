# CLAUDE.md

Notes for working on Hisaab, the teaching app for the "Hisaab: Give Your App Hands" Build Zone at DevFest Nepal 2026.

## What it is

A front-end-only, bring-your-own-key PWA expense tracker with a function-calling agent. Two brains share one loop: Gemini (online, the user's own key, called straight from the browser) and a fine-tuned FunctionGemma 270M (offline, beta, Transformers.js in a Web Worker; Qwen3-0.6B is still selectable). Static files only; deployed to GitHub Pages on the custom domain https://hisaab.programmersingh.dev (site root, `public/CNAME`).

## Commands

- `npm run dev`: dev server (landing page at `/`, the app at `/app/`)
- `npm run build`: `tsc --noEmit` then `vite build` into `dist/`
- `npm run preview`: serve `dist/` with the service worker

## Layout

- `index.html`: static landing page (FAQ, JSON-LD, no React)
- `app/index.html`: app shell with an inline skeleton
- `src/agent/`: `types.ts`, `declarations.ts` (what the model sees), `tools.ts` (what the app does + `runTool` guardrails), `loop.ts` (max 6 steps), `prompt.ts`, `gemini-brain.ts`, `offline-brain.ts` (worker messaging, one tab at a time), `qwen-format.ts` and `functiongemma-format.ts` (each model's chat format), `date-words.ts` ("yesterday" → YYYY-MM-DD for small models), `offline-replies.ts` (code-written confirmations, lists and totals), `offline-status.ts` (error text, crash detection, cached-file check), `offline-cache.ts`, `offline.worker.ts` (GPU tried twice before the CPU), `models.ts`
- `src/lib/`: `persisted.ts` (localStorage + `useSyncExternalStore`), `store.ts`, `studio.ts`, `key.ts`, `prefs.ts`, `platform.ts` (how this browser installs apps), `install.ts`, `update.ts` (service worker registration and update checks), `viewport.ts` (keeps the app frame pinned to the screen)
- `src/components/`: one screen or widget per file, each with its own CSS Module. `ToolCards.tsx` renders a live card per tool result under each reply (generative UI); `Composer.tsx` is the message box whose Send turns into Stop (its suggestion chips only offer adds while the list is empty); `ExpenseForm.tsx` adds and edits by hand. New installs start with no expenses
- `src/styles/tokens.css`: Be Programming Nerd design tokens; `landing.css` for the landing page
- `training/` (solution branch only): the FunctionGemma fine-tune: dataset generator, Colab notebook, `to_onnx.py`. The offline model is chosen in `models.ts` (`offlineModel()`): the FunctionGemma fine-tune, shown everywhere with a Beta pill (`.beta` in `tokens.css`) and `OFFLINE_BETA_NOTE` until a fully trained version replaces it; localStorage `hisaab.offlineModel = qwen` switches back to Qwen.
- `public/sw.js`: hand-written service worker; `vite.config.ts` injects the precache list and build id at build time and writes `dist/version.json`. A new worker waits for the page's `SKIP_WAITING` message (the Update button); never add `skipWaiting()` to `install`, or open pages lose their lazily loaded chunks.

## Rules

- Never mention Claude anywhere except this file: no Co-Authored-By trailers, no attribution in commits, PRs, code comments, README or site copy.
- Dependencies stay at `react`, `react-dom`, `@google/genai`, `@huggingface/transformers`. No state library, UI kit or CSS framework.
- Every source file opens with a two-line comment: what it does, and which workshop concept it shows. Comments explain why, not what.
- Keep functions under ~40 lines and files under ~150 lines. Basic TypeScript only.
- `@google/genai` is only ever loaded with a dynamic import; `@huggingface/transformers` only inside the worker.
- The API key is never logged, put in a URL, shown in the trace, or committed. There is no default key.
- Motion uses `transform` and `opacity` only (120–250 ms) and is switched off under `prefers-reduced-motion`.
- Expense ids are UUIDs (`crypto.randomUUID`). Tool results give models `shortId()` (8 characters) and tools resolve ids with `store.findExpense`, so older 6-character ids keep working. The FunctionGemma training data uses 8-hex-character ids to match.
- The app frame is `position: fixed` and `<html class="app-shell">` (set by `lib/viewport.ts`) stops the page scrolling, so mobile keyboards can't push the tab bar off screen. Screens scroll inside `<main>`.
- Stop: an `AbortController` per message; `loop.ts` ends with a "Stopped." model turn so the history stays valid. Both brains take the signal (Gemini `abortSignal`, the worker's `InterruptableStoppingCriteria`).
- The offline model loads from a pinned Hugging Face commit (`revision` in `models.ts`), not `main`. After uploading a new browser file, set `revision` to the upload's commit: devices holding the old files are then asked to download again, and the old files are deleted.
- Studio's persona is sent to Gemini only; the on-device model gets the plain system instruction.
- Effects must use block bodies: in current Chrome `scrollIntoView()` returns a Promise, and an arrow-expression effect returns it to React as a cleanup, which crashes the app.

## Branches

- `main`: the starter. No `getSummary` in `declarations.ts` or `tools.ts`; the `// 🛠 YOUR CHANGE GOES HERE` markers show where it goes.
- `solution`: `main` plus `getSummary`. GitHub Pages deploys this branch (`.github/workflows/deploy.yml`).
- Change shared code on `main`, then merge `main` into `solution`.
