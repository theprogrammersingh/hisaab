// decide() for the offline brain: asks the Qwen3 worker and turns its <tool_call> blocks into calls.
// Concept: the brain is swappable. Same Decision shape as Gemini, so the loop doesn't change.
import { getPrefs, setPrefs } from '../lib/prefs';
import { quickReply } from './offline-replies';
import { BrainError, type Brain, type Declaration, type Decision, type ToolCall, type Turn } from './types';

export const OFFLINE_FAILED = "The offline model couldn't work that out. Try a simpler request or switch to Gemini.";
const GPU_FAILED_TEXT =
  "Your device's graphics chip couldn't run the offline model, so Hisaab will use the processor instead. " +
  'Download the processor version in Settings (it runs slower, but works), or switch to Gemini.';

const MEMORY = /bad_alloc|out of memory|memory access out of bounds|allocation failed|could not allocate|aborted\(/i;
const NETWORK = /failed to fetch|networkerror|network error|load failed|err_internet|offline/i;

// Turns runtime errors into advice people can act on. "std::bad_alloc" means memory, not the network.
export function offlineErrorText(err: unknown): string {
  const text = err instanceof Error ? err.message : String(err);
  if (MEMORY.test(text)) {
    return "This device ran out of memory loading the offline model. Close other apps and browser tabs, then try again. If it still fails, this device can't run it: use Gemini instead.";
  }
  if (NETWORK.test(text)) return 'The download stopped. Check your connection and try again; finished parts are kept.';
  return `The offline model failed to load: ${text}`;
}

type Pending = { resolve: (value: string) => void; reject: (error: Error) => void };
let worker: Worker | null = null;
let nextId = 1;
const pending = new Map<number, Pending>();
const progressListeners = new Set<(loaded: number, total: number) => void>();

// The worker (and Transformers.js inside it) is created only when someone uses offline mode.
function getWorker(): Worker {
  if (worker) return worker;
  worker = new Worker(new URL('./offline.worker.ts', import.meta.url), { type: 'module' });
  worker.addEventListener('message', (event: MessageEvent) => {
    const { type, id, text, message, loaded, total, file } = event.data;
    if (type === 'loaded' && file) setPrefs({ offlineFile: file });
    if (type === 'progress') progressListeners.forEach((listener) => listener(loaded, total));
    // WebGPU failed here: use the CPU from now on, on this device.
    if (type === 'gpu-failed') setPrefs({ offlineCpu: true });
    const request = pending.get(id);
    if (!request) return;
    pending.delete(id);
    if (type === 'error') request.reject(new Error(message));
    else request.resolve(text ?? '');
  });
  return worker;
}

function ask(message: object): Promise<string> {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    getWorker().postMessage({ ...message, id, cpu: Boolean(getPrefs().offlineCpu) });
  });
}

// Downloads the model the first time (with progress), or loads it from the browser cache after that.
// Only a download the user started may switch to the bigger CPU version when the GPU fails.
export async function loadOfflineModel(onProgress?: (loaded: number, total: number) => void, allowFallback = false): Promise<void> {
  if (onProgress) progressListeners.add(onProgress);
  try {
    await ask({ type: 'load', allowFallback });
  } finally {
    if (onProgress) progressListeners.delete(onProgress);
  }
}

// The downloaded files can change (a newer app version, or the GPU-to-CPU switch). If the file this
// device needs isn't cached, ask for a download in Settings rather than starting one mid-chat.
export async function checkOfflineFiles(): Promise<void> {
  const { offlineReady, offlineFile, offlineCpu, brain } = getPrefs();
  if (!offlineReady || !('caches' in window)) return;
  // Downloads from before this check didn't record the file: accept either current one.
  const wanted = offlineFile ? [offlineFile] : offlineCpu ? ['model_quantized.onnx'] : ['model_q4f16.onnx', 'model_quantized.onnx'];
  const urls = (await (await caches.open('transformers-cache')).keys()).map((request) => request.url);
  const found = wanted.find((file) => urls.some((url) => url.endsWith(`/${file}`)));
  if (found) setPrefs({ offlineFile: found });
  else setPrefs({ offlineReady: false, brain: brain === 'offline' ? 'gemini' : brain });
}

export async function removeOfflineModel(): Promise<void> {
  worker?.terminate();
  worker = null;
  pending.clear();
  await caches.delete('transformers-cache');
}

// Gemini-shaped turns → the chat messages Qwen's template expects.
function toMessages(contents: Turn[], system: string) {
  const messages: Record<string, unknown>[] = [{ role: 'system', content: system }];
  for (const turn of contents) {
    const parts = (turn.parts ?? []).filter((p) => !p.thought);
    const text = parts.map((p) => p.text ?? '').join('');
    const calls = parts.filter((p) => p.functionCall).map((p) => ({ type: 'function', function: { name: p.functionCall?.name, arguments: p.functionCall?.args ?? {} } }));
    const results = parts.filter((p) => p.functionResponse);
    if (results.length) {
      results.forEach((p) => messages.push({ role: 'tool', content: JSON.stringify(p.functionResponse?.response ?? {}) }));
    } else if (turn.role === 'model') {
      messages.push({ role: 'assistant', content: text, ...(calls.length ? { tool_calls: calls } : {}) });
    } else {
      messages.push({ role: 'user', content: text });
    }
  }
  return messages;
}

// Qwen writes calls as <tool_call>{"name": ..., "arguments": {...}}</tool_call>.
export function parseOutput(raw: string): Decision {
  const clean = raw.replace(/<think>[\s\S]*?<\/think>/g, '').trim();
  const calls: ToolCall[] = [];
  for (const match of clean.matchAll(/<tool_call>\s*([\s\S]*?)\s*<\/tool_call>/g)) {
    try {
      const parsed = JSON.parse(match[1]);
      const args = typeof parsed.arguments === 'string' ? JSON.parse(parsed.arguments) : parsed.arguments;
      if (typeof parsed.name === 'string') calls.push({ name: parsed.name, args: args ?? {} });
    } catch {
      // Not valid JSON: skip it. If nothing usable is left we show the "couldn't work that out" message.
    }
  }
  if (calls.length) {
    return { kind: 'calls', calls, turn: { role: 'model', parts: calls.map((c) => ({ functionCall: { name: c.name, args: c.args } })) } };
  }
  if (!clean || clean.includes('<tool_call>')) throw new BrainError(OFFLINE_FAILED, 'offline');
  return { kind: 'text', text: clean, turn: { role: 'model', parts: [{ text: clean }] } };
}

async function decide(contents: Turn[], declarations: Declaration[], system: string): Promise<Decision> {
  const tools = declarations.map((d) => ({
    type: 'function',
    function: { name: d.name, description: d.description, parameters: d.parametersJsonSchema },
  }));
  // After add or delete, confirm in plain words: a second pass of the model would take as long as the first.
  const quick = quickReply(contents[contents.length - 1]);
  if (quick) return { kind: 'text', text: quick, turn: { role: 'model', parts: [{ text: quick }] } };
  try {
    await loadOfflineModel();
    return parseOutput(await ask({ type: 'generate', messages: toMessages(contents, system), tools }));
  } catch (err) {
    if (err instanceof BrainError) throw err;
    if (err instanceof Error && err.message === 'GPU_FAILED') {
      setPrefs({ offlineReady: false, brain: 'gemini' });
      throw new BrainError(GPU_FAILED_TEXT, 'offline');
    }
    throw new BrainError(offlineErrorText(err), 'offline');
  }
}

export const offlineBrain: Brain = { id: 'offline', thinking: 'Thinking on your device…', decide };
