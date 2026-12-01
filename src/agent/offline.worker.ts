// A Web Worker that runs Qwen3-0.6B with Transformers.js, so the page never freezes while it thinks.
// Concept: on-device AI. The same tools and prompt, decided by a small model with no internet.
import { AutoModelForCausalLM, AutoTokenizer } from '@huggingface/transformers';
import { OFFLINE_MODEL } from './models';

type Message = Record<string, unknown>;
type Loaded = { tokenizer: Awaited<ReturnType<typeof AutoTokenizer.from_pretrained>>; model: Awaited<ReturnType<typeof AutoModelForCausalLM.from_pretrained>> };
type ProgressInfo = { status: string; file?: string; loaded?: number; total?: number };

const post = (message: object) => self.postMessage(message);
let loading: Promise<Loaded> | null = null;

// WebGPU is much faster; WASM works everywhere else.
async function pickDevice(): Promise<'webgpu' | 'wasm'> {
  const gpu = (navigator as unknown as { gpu?: { requestAdapter: () => Promise<unknown> } }).gpu;
  if (!gpu) return 'wasm';
  try {
    return (await gpu.requestAdapter()) ? 'webgpu' : 'wasm';
  } catch {
    return 'wasm';
  }
}

async function loadModel(): Promise<Loaded> {
  const device = await pickDevice();
  const files = new Map<string, { loaded: number; total: number }>();
  const progress_callback = (info: ProgressInfo) => {
    if (info.status !== 'progress' || !info.file) return;
    files.set(info.file, { loaded: info.loaded ?? 0, total: info.total ?? 0 });
    let loaded = 0;
    let total = 0;
    files.forEach((f) => ((loaded += f.loaded), (total += f.total)));
    post({ type: 'progress', loaded, total });
  };
  // Transformers.js keeps the files in the browser cache, so the second load works offline.
  const tokenizer = await AutoTokenizer.from_pretrained(OFFLINE_MODEL.id, { progress_callback });
  const model = await AutoModelForCausalLM.from_pretrained(OFFLINE_MODEL.id, {
    dtype: device === 'webgpu' ? 'q4f16' : 'q4',
    device,
    progress_callback,
  });
  post({ type: 'ready', device });
  return { tokenizer, model };
}

function load(): Promise<Loaded> {
  if (!loading) {
    loading = loadModel();
    loading.catch(() => (loading = null)); // let the user try again after a failed download
  }
  return loading;
}

async function generate(messages: Message[], tools: object[]): Promise<string> {
  const { tokenizer, model } = await load();
  // The chat template writes the tool list into the prompt in the format Qwen3 was trained on.
  const options = { tools, add_generation_prompt: true, return_dict: true, enable_thinking: false };
  const inputs = tokenizer.apply_chat_template(messages as never, options as never) as unknown as {
    input_ids: { dims: number[] };
  };
  const output = (await model.generate({ ...inputs, max_new_tokens: 128, do_sample: false } as never)) as unknown as {
    slice: (...ranges: unknown[]) => unknown;
  };
  const promptLength = inputs.input_ids.dims[1];
  const newTokens = output.slice(null, [promptLength, null]);
  return tokenizer.batch_decode(newTokens as never, { skip_special_tokens: true })[0] ?? '';
}

self.addEventListener('message', async (event: MessageEvent) => {
  const { type, id, messages, tools } = event.data;
  try {
    if (type === 'load') {
      await load();
      post({ type: 'loaded', id });
    } else if (type === 'generate') {
      post({ type: 'result', id, text: await generate(messages, tools) });
    }
  } catch (err) {
    post({ type: 'error', id, message: err instanceof Error ? err.message : String(err) });
  }
});
