// Saves, reads and forgets the user's own Gemini API key, in this browser only.
// Concept: bring your own key. The key is sent to Google's Gemini API and nowhere else.
import { persisted } from './persisted';

// There is no default key in the code, ever. Each person pastes their own.
const key = persisted<string>('hisaab.geminiKey', () => '');

export const useKey = key.use;
export const getKey = key.get;

export function saveKey(value: string) {
  key.set(value.trim());
}

export function forgetKey() {
  key.set('');
}

// Show only the last 4 characters, so the key never appears on screen in full.
export function maskKey(value: string): string {
  return value ? `•••• ${value.slice(-4)}` : '';
}

// A light check that catches obvious paste mistakes; Google does the real check.
export function looksLikeKey(value: string): boolean {
  return /^[A-Za-z0-9_-]{20,}$/.test(value.trim());
}

export const AI_STUDIO_URL = 'https://aistudio.google.com/apikey';
