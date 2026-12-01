// Settings: your Gemini key and model, the brain switch, the offline model, installing, and your data.
// Concept: one place for everything that stays on this device, including the key.
import { useEffect, useState } from 'react';
import { GEMINI_MODELS } from '../agent/models';
import { getPrefs, setPrefs, usePrefs, type BrainId } from '../lib/prefs';
import { resetSampleData } from '../lib/store';
import { Icon, type IconName } from './Icons';
import { KeyForm } from './KeySetup';
import { OfflineModel } from './OfflineModel';
import styles from './Settings.module.css';

type InstallPrompt = Event & { prompt: () => Promise<void> };
const BRAINS: { id: BrainId; label: string; icon: IconName }[] = [
  { id: 'gemini', label: 'Gemini (online)', icon: 'cloud' },
  { id: 'offline', label: 'On-device (offline)', icon: 'cpu' },
];

export function Settings() {
  const prefs = usePrefs();
  const [install, setInstall] = useState<InstallPrompt | null>(null);
  const base = import.meta.env.BASE_URL;

  // Chrome offers "install" through this event; we show our own button for it.
  useEffect(() => {
    const capture = (event: Event) => (event.preventDefault(), setInstall(event as InstallPrompt));
    window.addEventListener('beforeinstallprompt', capture);
    return () => window.removeEventListener('beforeinstallprompt', capture);
  }, []);

  return (
    <section className={styles.settings} aria-labelledby="settings-title">
      <h2 id="settings-title">Settings</h2>

      <div className={styles.card}>
        <h3>Your Gemini key</h3>
        <KeyForm />
      </div>

      <div className={styles.card}>
        <label htmlFor="model"><h3>Gemini model</h3></label>
        <select id="model" value={getPrefs().model} onChange={(e) => setPrefs({ model: e.target.value })}>
          {GEMINI_MODELS.map((m) => (
            <option key={m.id} value={m.id}>{m.label}</option>
          ))}
        </select>
      </div>

      <div className={styles.card}>
        <h3 id="brain-label">Brain</h3>
        <div className={styles.segmented} role="radiogroup" aria-labelledby="brain-label">
          {BRAINS.map((b) => {
            const unavailable = b.id === 'offline' && !prefs.offlineReady;
            return (
              <button key={b.id} role="radio" aria-checked={prefs.brain === b.id} disabled={unavailable} onClick={() => setPrefs({ brain: b.id })}>
                <Icon name={b.icon} /> {b.label}
              </button>
            );
          })}
        </div>
        {!prefs.offlineReady && <p className="small muted">Download the offline model below to use On-device.</p>}
      </div>

      <div className={styles.card}>
        <h3>Offline model</h3>
        <OfflineModel />
      </div>

      {install && (
        <div className={styles.card}>
          <h3>Install Hisaab</h3>
          <p className="small muted">Add Hisaab to your home screen. It opens full screen, like an app.</p>
          <button className="btn" onClick={() => install.prompt().then(() => setInstall(null))}>
            <Icon name="download" /> Add to home screen
          </button>
        </div>
      )}

      <div className={styles.card}>
        <h3>Your data</h3>
        <p className="small muted">
          Expenses, Studio settings and your key are stored only in this browser. In Gemini mode, the conversation, including
          any expenses the agent lists, is sent to Google's Gemini API under your key. In On-device mode nothing leaves this device.
        </p>
        <button className="btn" onClick={resetSampleData}>
          <Icon name="reset" /> Reset sample data
        </button>
      </div>

      <footer className={styles.footer}>
        <picture>
          <source srcSet={`${base}bpn/bpn-horizontal-on-light.svg`} media="(prefers-color-scheme: light)" />
          <img src={`${base}bpn/bpn-horizontal-on-dark.svg`} alt="Be Programming Nerd" width="168" height="34" loading="lazy" />
        </picture>
        <p className="tagline">succeed &amp; help others succeed</p>
        <p className="small muted">
          <a href={base}>About Hisaab</a> · <a href="https://github.com/theprogrammersingh/hisaab">Source code</a>
        </p>
      </footer>
    </section>
  );
}
