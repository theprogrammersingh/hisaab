// The models you can pick: free Gemini and Gemma models with function calling, and the offline model.
// Concept: check capabilities at run time. The app asks Google which of these models your key can use.

export type ModelOption = { id: string; label: string; note: string };

// The free-tier models with function calling, from Google's pricing page (checked December 2026).
// Free status isn't in the API's model list, so this list is kept by hand. Gemini 4 Neon, Carbon
// and Argon are paid-only, so they're left out. Shown in this order.
export const FREE_MODELS: ModelOption[] = [
  { id: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen', note: 'Newest generation. The only Gemini 4 model with a free tier.' },
  { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash', note: 'Fast and reliable at multi-step requests.' },
  { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash', note: 'The previous Flash.' },
  { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite', note: 'Fastest, with the most free requests a day.' },
  { id: 'gemini-3.1-flash-lite', label: 'Gemini 3.1 Flash-Lite', note: 'The previous Flash-Lite.' },
  { id: 'gemma-4-31b-it', label: 'Gemma 4 31B', note: "Google's open model, run by Google." },
  { id: 'gemma-4-26b-a4b-it', label: 'Gemma 4 26B A4B', note: 'A faster mixture-of-experts Gemma.' },
];

export const DEFAULT_MODEL = 'gemini-3.8-flash';

export type Availability =
  | { ok: true; models: ModelOption[] }
  | { ok: false; reason: 'key' | 'network' | 'other'; message: string };

// Asks the Gemini API which models this key can use, and keeps the free ones above.
// This also checks the key: a wrong key fails here, before the first chat message.
export async function fetchAvailableModels(key: string): Promise<Availability> {
  const found = new Set<string>();
  let pageToken = '';
  try {
    do {
      const url = `https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000${pageToken ? `&pageToken=${pageToken}` : ''}`;
      // The key goes in a header, never in the URL.
      const response = await fetch(url, { headers: { 'x-goog-api-key': key } });
      if ([400, 401, 403].includes(response.status)) {
        return { ok: false, reason: 'key', message: "Google didn't accept this key. Check you copied all of it, or create a new one in AI Studio." };
      }
      if (!response.ok) return { ok: false, reason: 'other', message: `Couldn't load the model list (${response.status}). Try again in a moment.` };
      const data = await response.json();
      for (const m of data.models ?? []) {
        if (m.supportedGenerationMethods?.includes('generateContent')) found.add(String(m.name).replace(/^models\//, ''));
      }
      pageToken = data.nextPageToken ?? '';
    } while (pageToken);
  } catch {
    return { ok: false, reason: 'network', message: "Couldn't reach Google to check your key. Check your connection and try again." };
  }
  return { ok: true, models: FREE_MODELS.filter((m) => found.has(m.id)) };
}

export type Device = 'webgpu' | 'wasm';

export const OFFLINE_MODEL = {
  id: 'onnx-community/Qwen3-0.6B-ONNX',
  name: 'Qwen3-0.6B',
  // GPU: q4f16. CPU: q8, smaller than q4 (919 MB) on the CPU, which matters on phones.
  dtype: { webgpu: 'q4f16', wasm: 'q8' } as Record<Device, string>,
  file: { webgpu: 'model_q4f16.onnx', wasm: 'model_quantized.onnx' } as Record<Device, string>,
  // Approximate download sizes in MB (model file plus tokenizer).
  sizeMbWebGPU: 585,
  sizeMbWasm: 630,
};

export function hasWebGPU(): boolean {
  return typeof navigator !== 'undefined' && 'gpu' in navigator;
}

export function offlineDownloadMb(cpu = false): number {
  return hasWebGPU() && !cpu ? OFFLINE_MODEL.sizeMbWebGPU : OFFLINE_MODEL.sizeMbWasm;
}
