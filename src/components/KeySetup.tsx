// The first-run screen and the key form: paste your own free Gemini key, kept only in this browser.
// Concept: bring your own key. No server and no shared key, so nobody else pays for your requests.
import { useState } from 'react';
import { AI_STUDIO_URL, forgetKey, looksLikeKey, maskKey, saveKey, useKey } from '../lib/key';
import { setPrefs } from '../lib/prefs';
import { Icon, Robot } from './Icons';
import styles from './KeySetup.module.css';

export function KeyForm() {
  const key = useKey();
  const [draft, setDraft] = useState('');
  const [problem, setProblem] = useState('');

  if (key) {
    return (
      <div className={styles.saved}>
        <p>
          <Icon name="key" /> <span className="mono">{maskKey(key)}</span>
        </p>
        <button className="btn btn-danger" onClick={forgetKey}>
          Forget key
        </button>
      </div>
    );
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!looksLikeKey(draft)) {
      setProblem("That doesn't look like a Gemini API key. Copy the whole key from AI Studio and paste it here.");
      return;
    }
    saveKey(draft);
    setDraft('');
    setProblem('');
  }

  return (
    <form className={styles.form} onSubmit={submit}>
      <label htmlFor="gemini-key">Gemini API key</label>
      <div className={styles.row}>
        <input
          id="gemini-key" type="password" value={draft} onChange={(e) => setDraft(e.target.value)}
          placeholder="Paste your key" autoComplete="off" spellCheck={false} aria-describedby="key-help key-problem"
        />
        <button className="btn btn-primary" disabled={!draft.trim()}>Save</button>
      </div>
      {problem && (
        <p id="key-problem" className={styles.problem}>
          <Icon name="error" /> {problem}
        </p>
      )}
      <p id="key-help" className="small muted">
        Use a free key from AI Studio. Anyone with access to this browser can read it, so don't use a key you use elsewhere.
        The key is stored only in this browser and sent only to the Gemini API.
      </p>
      <a className="small" href={AI_STUDIO_URL} target="_blank" rel="noreferrer">
        Get a free key at aistudio.google.com/apikey <Icon name="external" className={`icon ${styles.inline}`} />
      </a>
    </form>
  );
}

export function KeySetup() {
  return (
    <main className={styles.setup}>
      <Robot size={72} />
      <h1>Welcome to Hisaab</h1>
      <p className="muted">
        Hisaab's agent runs on Google's Gemini, using your own free API key. It takes about a minute to get one.
      </p>
      <ol className={styles.steps}>
        <li>Open <a href={AI_STUDIO_URL} target="_blank" rel="noreferrer">aistudio.google.com/apikey</a> and sign in.</li>
        <li>Tap <strong>Create API key</strong> and copy it.</li>
        <li>Paste it below.</li>
      </ol>
      <KeyForm />
      <button className="btn btn-ghost" onClick={() => setPrefs({ keySkipped: true })}>
        Skip for now
      </button>
    </main>
  );
}
