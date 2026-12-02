// The offline model manager: shows the size, downloads Qwen3-0.6B on a tap, and removes it again.
// Concept: on-device AI. Download once at home, then the agent works with no internet at all.
import { useState } from 'react';
import { OFFLINE_MODEL, hasWebGPU, offlineDownloadMb } from '../agent/models';
import { loadOfflineModel, removeOfflineModel } from '../agent/offline-brain';
import { setPrefs, usePrefs } from '../lib/prefs';
import { Icon } from './Icons';
import { ProgressRing } from './Loader';
import styles from './Settings.module.css';

type State = { kind: 'idle' } | { kind: 'downloading'; loaded: number; total: number } | { kind: 'failed'; message: string };

export function OfflineModel() {
  const { offlineReady, brain, offlineCpu } = usePrefs();
  const gpu = hasWebGPU() && !offlineCpu;
  const [state, setState] = useState<State>({ kind: 'idle' });

  // Never downloads on its own: only after this button is tapped.
  async function download() {
    setState({ kind: 'downloading', loaded: 0, total: 0 });
    try {
      await loadOfflineModel((loaded, total) => setState({ kind: 'downloading', loaded, total }), true);
      setPrefs({ offlineReady: true });
      setState({ kind: 'idle' });
    } catch (err) {
      setState({ kind: 'failed', message: err instanceof Error ? err.message : String(err) });
    }
  }

  async function remove() {
    await removeOfflineModel();
    setPrefs({ offlineReady: false, brain: brain === 'offline' ? 'gemini' : brain });
  }

  return (
    <div>
      <p>
        <strong>{OFFLINE_MODEL.name}</strong> <span className="muted">· about {offlineDownloadMb(offlineCpu)} MB</span>
      </p>
      <p className="small muted">
        Runs in your browser with {gpu ? 'WebGPU' : 'WebAssembly, on the processor'}. Best on Wi-Fi, at home, before the event.
        It handles one step at a time well; Gemini is better at multi-step requests.
      </p>
      {offlineCpu && hasWebGPU() && (
        <p className="small muted">This device's graphics chip couldn't run the model, so it uses the processor instead. Replies are slower.</p>
      )}
      {state.kind === 'downloading' ? (
        <ProgressRing loaded={state.loaded} total={state.total} />
      ) : offlineReady ? (
        <p className={styles.downloaded}>
          <span className={styles.ok}>
            <Icon name="checkCircle" /> Downloaded
          </span>
          <button className="btn btn-danger" onClick={remove}>
            <Icon name="trash" /> Remove
          </button>
        </p>
      ) : (
        <button className={`btn btn-primary ${styles.offlineAction}`} onClick={download}>
          <Icon name="download" /> Download for offline use
        </button>
      )}
      {state.kind === 'failed' && (
        <p className={styles.failed}>
          <Icon name="error" /> The download failed: {state.message}. Check your connection and try again.
        </p>
      )}
    </div>
  );
}
