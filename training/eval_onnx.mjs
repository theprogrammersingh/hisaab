// Scores the browser model (ONNX, q4f16) on the test set, reading its output with the app's own parser.
// Concept: test what ships. Quantising to 4 bits can cost accuracy; this measures it on the CPU.
//
//   node training/eval_onnx.mjs MODEL TEST_JSONL [LIMIT] [WRONG_JSONL]   (MODEL: a Hugging Face repo id or a local folder)
// WRONG_JSONL, if given, gets every wrong turn: kind, what the user said, the step, the right answer and the output.
import { appendFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import { createServer } from 'vite';
import { AutoModelForCausalLM, AutoTokenizer, env } from '@huggingface/transformers';

const [model, testPath, limit = '100000', wrongPath] = process.argv.slice(2);
if (wrongPath) writeFileSync(wrongPath, '');
let modelId = model;
if (existsSync(model)) {
  env.localModelPath = dirname(resolve(model));
  env.allowRemoteModels = false;
  modelId = basename(model);
}
const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
// The parser's module pulls in the app's storage layer; give it stand-ins.
globalThis.localStorage ??= { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.window ??= { addEventListener() {} };
const { fgParse } = await vite.ssrLoadModule('/src/agent/functiongemma-format.ts');
await vite.close();

const tok = await AutoTokenizer.from_pretrained(modelId);
const lm = await AutoModelForCausalLM.from_pretrained(modelId, { dtype: 'q4f16', device: 'cpu' });

const norm = (args) => JSON.stringify(Object.fromEntries(Object.entries(args).sort().map(([k, v]) => [k, typeof v === 'number' ? v : String(v).trim().toLowerCase()])));
const want = (m) => (m.tool_calls ? m.tool_calls.map((c) => c.function.name + norm(c.function.arguments)).join('|') : 'TEXT');
function got(output) {
  try {
    const d = fgParse(output);
    return d.kind === 'calls' ? d.calls.map((c) => c.name + norm(c.args)).join('|') : 'TEXT';
  } catch {
    return 'FAILED';
  }
}

const chats = readFileSync(testPath, 'utf8').trim().split('\n').map((line) => JSON.parse(line));
const steps = chats.flatMap((c) => c.messages.flatMap((m, k) => (m.role === 'assistant' ? [{ kind: c.kind, tools: c.tools, context: c.messages.slice(0, k), m }] : [])));
const byKind = {};
let seconds = 0;
const todo = steps.slice(0, Number(limit));
for (const [i, s] of todo.entries()) {
  const inputs = tok.apply_chat_template(s.context, { tools: s.tools, add_generation_prompt: true, return_dict: true });
  const t0 = performance.now();
  // Stops where the app's worker stops: generation_config.json lists <eos>, <end_of_turn> and <start_function_response>.
  const out = await lm.generate({ ...inputs, max_new_tokens: 96, do_sample: false });
  seconds += (performance.now() - t0) / 1000;
  const text = tok.batch_decode(out.slice(null, [inputs.input_ids.dims[1], null]), { skip_special_tokens: false })[0];
  const ok = got(text) === want(s.m);
  (byKind[s.kind] ??= []).push(ok);
  if (!ok && wrongPath) {
    const said = s.context.findLast((m) => m.role === 'user').content;
    const step = s.context.at(-1).role === 'user' ? 'first' : 'after result';
    appendFileSync(wrongPath, JSON.stringify({ kind: s.kind, said, step, want: want(s.m), got: got(text), output: text.slice(0, 300) }) + '\n');
  }
  if (!ok && Object.values(byKind).flat().filter((x) => !x).length <= 8) {
    console.log(`WRONG [${s.kind}] ${s.context.findLast((m) => m.role === 'user').content}\n   want ${want(s.m)}\n   got  ${text.slice(0, 200)}`);
  }
  if ((i + 1) % 50 === 0) console.log(`… ${i + 1}/${todo.length}`);
}
for (const [kind, r] of Object.entries(byKind).sort()) console.log(`${kind.padEnd(12)} ${r.filter(Boolean).length}/${r.length}`);
const all = Object.values(byKind).flat();
console.log(`all          ${all.filter(Boolean).length}/${all.length} (${((100 * all.filter(Boolean).length) / all.length).toFixed(1)}%), ${(seconds / all.length).toFixed(2)} s per turn on this CPU`);
