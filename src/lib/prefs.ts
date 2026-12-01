// Which brain answers, which Gemini model it uses, and whether the offline model is downloaded.
// Concept: the brain switch. Same tools and loop; only the "decide" step changes.
import { persisted } from './persisted';
import { DEFAULT_MODEL, GEMINI_MODELS } from '../agent/models';

export type BrainId = 'gemini' | 'offline';

export type Prefs = {
  brain: BrainId;
  model: string;
  offlineReady: boolean; // the offline model has been downloaded to this browser
  keySkipped: boolean; // the user chose to skip the first-run key screen
};

const prefs = persisted<Prefs>('hisaab.prefs', () => ({
  brain: 'gemini',
  model: DEFAULT_MODEL,
  offlineReady: false,
  keySkipped: false,
}));

export const usePrefs = prefs.use;

export function getPrefs(): Prefs {
  const current = prefs.get();
  // A model removed from the list falls back to the default.
  const known = GEMINI_MODELS.some((m) => m.id === current.model);
  return known ? current : { ...current, model: DEFAULT_MODEL };
}

export function setPrefs(patch: Partial<Prefs>) {
  prefs.set({ ...prefs.get(), ...patch });
}
