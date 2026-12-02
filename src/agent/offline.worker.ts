// A Web Worker that runs Qwen3-0.6B with Transformers.js, so the page never freezes while it thinks.
// Concept: on-device AI. The same tools and prompt, decided by a small model with no internet.
import { AutoModelForCausalLM, AutoTokenizer } from '@huggingface/transformers';
import { OFFLINE_MODEL } from './models';

type Message = Record<string, unknown>;
type Loaded = { tokenizer: Awaited<ReturnType<typeof AutoTokenizer.from_pretrained>>; model: Awaited<ReturnType<typeof AutoModelForCausalLM.from_pretrained>> };
type ProgressInfo = { status: string; file?: string; loaded?: number; total?: number };

type LoadOptions = { cpu: boolean; allowFallback: boolean };

const post = (message: object) => self.postMessage(message);
let loading: Promise<Loaded> | null = null;
let device: 'webgpu' | 'wasm' = 'wasm';

// The error text the page looks for (offline-brain.ts): WebGPU can't run the model on this device.
const GPU_FAILED = 'GPU_FAILED';
const isGpuError = (err: unknown) =>
  /webgpu|wgpu|vk_error|vulkan|d3d12|dawn|compute ?pipeline|ortrun|device (was )?lost/i.test(err instanceof Error ? err.message : String(err));

// WebGPU is much faster; WASM works everywhere else, and after WebGPU has failed here once.
async function pickDevice(cpu: boolean): Promise<'webgpu' | 'wasm'> {
  const gpu = (navigator as unknown as { gpu?: { requestAdapter: () => Promise<unknown> } }).gpu;
  if (cpu || !gpu) return 'wasm';
  try {
    return (await gpu.requestAdapter()) ? 'webgpu' : 'wasm';
  } catch {
    return 'wasm';
  }
}

function progressReporter() {
  const files = new Map<string, { loaded: number; total: number }>();
  return (info: ProgressInfo) => {
    if (info.status !== 'progress' || !info.file) return;
    files.set(info.file, { loaded: info.loaded ?? 0, total: info.total ?? 0 });
    let loaded = 0;
    let total = 0;
    files.forEach((f) => ((loaded += f.loaded), (total += f.total)));
    post({ type: 'progress', loaded, total });
  };
}

// A two-token test run. Some graphics drivers report WebGPU but can't build the model's GPU
// programs; this finds out now, while setting up, instead of in the middle of a chat.
async function warmUp({ tokenizer, model }: Loaded) {
  const options = { add_generation_prompt: true, return_dict: true, enable_thinking: false };
  const inputs = tokenizer.apply_chat_template([{ role: 'user', content: 'Hi' }] as never, options as never) as object;
  await model.generate({ ...inputs, max_new_tokens: 2, do_sample: false } as never);
}

// GPU: q4f16 (570 MB). CPU: q8 (618 MB): smaller than q4 (919 MB) on the CPU, which matters on phones.
const DTYPE = { webgpu: 'q4f16', wasm: 'q8' } as const;
const FILE = { webgpu: 'model_q4f16.onnx', wasm: 'model_quantized.onnx' } as const;

// Delete cached model files other than `keep`, such as the GPU copy after a fallback or an older download.
async function pruneModelFiles(keep: string) {
  const cache = await caches.open('transformers-cache');
  const stale = (await cache.keys()).filter((r) => /\/model[\w]*\.onnx/.test(r.url) && !r.url.endsWith(`/${keep}`));
  await Promise.all(stale.map((request) => cache.delete(request)));
}

// Forget the GPU copy: free its memory and delete its files.
async function dropGpuModel(loaded: Loaded | null) {
  await loaded?.model.dispose().catch(() => undefined);
  await pruneModelFiles(FILE.wasm);
  device = 'wasm';
  post({ type: 'gpu-failed' });
}

async function loadOn(target: 'webgpu' | 'wasm'): Promise<Loaded> {
  const progress_callback = progressReporter();
  // Transformers.js keeps the files in the browser cache, so the second load works offline.
  const tokenizer = await AutoTokenizer.from_pretrained(OFFLINE_MODEL.id, { progress_callback });
  const model = await AutoModelForCausalLM.from_pretrained(OFFLINE_MODEL.id, {
    dtype: DTYPE[target],
    device: target,
    progress_callback,
    // On the CPU, trade a little speed for a lower memory peak: phones run out of memory first.
    ...(target === 'wasm' ? { session_options: { enableCpuMemArena: false, enableMemPattern: false } } : {}),
  });
  if (target === 'wasm') await pruneModelFiles(FILE.wasm).catch(() => undefined);
  return { tokenizer, model };
}

async function loadModel({ cpu, allowFallback }: LoadOptions): Promise<Loaded> {
  device = await pickDevice(cpu);
  if (device === 'wasm') return loadOn('wasm');
  let loaded: Loaded | null = null;
  try {
    loaded = await loadOn('webgpu');
    await warmUp(loaded);
    await pruneModelFiles(FILE.webgpu).catch(() => undefined); // the GPU works: older files can go
    return loaded;
  } catch (err) {
    // A failed download is just a failed download: try again later, still on the GPU.
    if (!loaded && !isGpuError(err)) throw err;
    await dropGpuModel(loaded);
    // Setting up: carry on with the CPU version. Mid-chat: don't start a big download unasked.
    if (allowFallback) return loadOn('wasm');
    throw new Error(GPU_FAILED);
  }
}

function load(options: LoadOptions): Promise<Loaded> {
  if (!loading) {
    loading = loadModel(options);
    loading.catch(() => (loading = null)); // let the user try again after a failed download
  }
  return loading;
}

async function generate(messages: Message[], tools: object[], loadOptions: LoadOptions): Promise<string> {
  const loaded = await load(loadOptions);
  const { tokenizer, model } = loaded;
  // The chat template writes the tool list into the prompt in the format Qwen3 was trained on.
  const options = { tools, add_generation_prompt: true, return_dict: true, enable_thinking: false };
  const inputs = tokenizer.apply_chat_template(messages as never, options as never) as unknown as {
    input_ids: { dims: number[] };
  };
  let output: { slice: (...ranges: unknown[]) => unknown };
  try {
    output = (await model.generate({ ...inputs, max_new_tokens: 128, do_sample: false } as never)) as never;
  } catch (err) {
    if (device !== 'webgpu' || !isGpuError(err)) throw err;
    // The GPU failed on a longer prompt than the test run: switch to the CPU from now on.
    loading = null;
    await dropGpuModel(loaded);
    throw new Error(GPU_FAILED);
  }
  const promptLength = inputs.input_ids.dims[1];
  const newTokens = output.slice(null, [promptLength, null]);
  return tokenizer.batch_decode(newTokens as never, { skip_special_tokens: true })[0] ?? '';
}

self.addEventListener('message', async (event: MessageEvent) => {
  const { type, id, messages, tools, cpu = false, allowFallback = false } = event.data;
  try {
    if (type === 'load') {
      await load({ cpu, allowFallback });
      post({ type: 'loaded', id, device, file: FILE[device] });
    } else if (type === 'generate') {
      post({ type: 'result', id, text: await generate(messages, tools, { cpu, allowFallback: false }) });
    }
  } catch (err) {
    post({ type: 'error', id, message: err instanceof Error ? err.message : String(err) });
  }
});
