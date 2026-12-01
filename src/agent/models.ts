// The short list of Gemini models to choose from in Settings, and the offline model's details.
// Concept: the model is a setting, not code. Swap it without touching the loop or the tools.

export const GEMINI_MODELS = [
  { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash (recommended)' },
  { id: 'gemini-3.7-flash', label: 'Gemini 3.7 Flash' },
  { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite (fastest)' },
];

export const DEFAULT_MODEL = 'gemini-3.8-flash';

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
