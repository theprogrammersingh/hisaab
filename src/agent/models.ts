// The models you can pick: free Gemini and Gemma models with function calling, and the offline model.
// Concept: check capabilities at run time. The app asks Google which models your key can actually use.

export type ModelOption = { id: string; label: string; note: string };

// Free-tier models on the Gemini API that support function calling (checked December 2026).
// Newer Gemini Flash, Flash-Lite and Gemma releases are added automatically from your key's model list.
export const KNOWN_MODELS: ModelOption[] = [
  { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash', note: 'Newest Flash. Best at multi-step requests.' },
  { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash', note: 'The previous Flash.' },
  { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite', note: 'Fastest, with the most free requests a day.' },
  { id: 'gemini-3.1-flash-lite', label: 'Gemini 3.1 Flash-Lite', note: 'The previous Flash-Lite.' },
  { id: 'gemma-4-31b-it', label: 'Gemma 4 31B', note: "Google's open model, run by Google." },
  { id: 'gemma-4-26b-a4b-it', label: 'Gemma 4 26B A4B', note: 'A faster mixture-of-experts Gemma.' },
];

export const DEFAULT_MODEL = 'gemini-3.8-flash';

// Stable Flash, Flash-Lite and Gemma 4+ models: the families with a free tier and function calling.
const FREE_FAMILIES = /^(gemini-\d+(\.\d+)?-flash(-lite)?|gemma-([4-9]|\d{2,})-[a-z0-9-]+-it)$/;

const version = (id: string) => parseFloat(id.match(/-(\d+(?:\.\d+)?)/)?.[1] ?? '0');

// Gemini before Gemma, newest first, Flash before Flash-Lite. Ties keep the order above.
function sortModels(list: ModelOption[]): ModelOption[] {
  const rank = (m: ModelOption) => [m.id.startsWith('gemma') ? 1 : 0, -version(m.id), m.id.endsWith('-lite') ? 1 : 0];
  return [...list].sort((a, b) => {
    const [x, y] = [rank(a), rank(b)];
    return x[0] - y[0] || x[1] - y[1] || x[2] - y[2];
  });
}

export type Availability =
  | { ok: true; models: ModelOption[] }
  | { ok: false; reason: 'key' | 'network' | 'other'; message: string };

// Asks the Gemini API which models this key can use, then keeps the free ones with function calling.
// This also checks the key: a wrong key fails here, before the first chat message.
export async function fetchAvailableModels(key: string): Promise<Availability> {
  const found = new Map<string, string>(); // model id → display name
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
        if (m.supportedGenerationMethods?.includes('generateContent')) found.set(String(m.name).replace(/^models\//, ''), m.displayName ?? '');
      }
      pageToken = data.nextPageToken ?? '';
    } while (pageToken);
  } catch {
    return { ok: false, reason: 'network', message: "Couldn't reach Google to check your key. Check your connection and try again." };
  }
  const known = KNOWN_MODELS.filter((m) => found.has(m.id));
  const newer = [...found.keys()]
    .filter((id) => FREE_FAMILIES.test(id) && !KNOWN_MODELS.some((m) => m.id === id))
    .map((id) => ({ id, label: found.get(id) || id, note: 'A newer release.' }));
  return { ok: true, models: sortModels([...known, ...newer]) };
}

export const OFFLINE_MODEL = {
  id: 'onnx-community/Qwen3-0.6B-ONNX',
  name: 'Qwen3-0.6B',
  // Approximate download sizes in MB: q4f16 on WebGPU, q4 on WASM (model file plus tokenizer).
  sizeMbWebGPU: 585,
  sizeMbWasm: 935,
};

export function hasWebGPU(): boolean {
  return typeof navigator !== 'undefined' && 'gpu' in navigator;
}

export function offlineDownloadMb(): number {
  return hasWebGPU() ? OFFLINE_MODEL.sizeMbWebGPU : OFFLINE_MODEL.sizeMbWasm;
}
