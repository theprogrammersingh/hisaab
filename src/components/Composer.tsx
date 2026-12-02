// The bottom of the chat: suggestion chips, the message box, and Send (which turns into Stop while the agent works).
// Concept: the user stays in control. A request that takes too long, or went wrong, can be stopped.
import { useState } from 'react';
import { Icon } from './Icons';
import styles from './Chat.module.css';

const SUGGESTIONS = [
  'I paid 120 for a bus yesterday',
  'How much did I spend on food?',
  'Delete the momo one',
  'Add some money',
  'Add 250 for lunch',
];

type Props = { busy: boolean; onSend: (text: string) => void; onStop: () => void };

export function Composer({ busy, onSend, onStop }: Props) {
  const [input, setInput] = useState('');

  function send(text: string) {
    if (busy || !text.trim()) return;
    onSend(text);
    setInput('');
  }

  return (
    <div className={styles.composer}>
      <div className={styles.chips} aria-label="Suggestions">
        {SUGGESTIONS.map((s) => (
          <button key={s} className="chip" onClick={() => send(s)} disabled={busy}>
            {s}
          </button>
        ))}
      </div>
      <form className={styles.form} onSubmit={(e) => (e.preventDefault(), send(input))}>
        <label htmlFor="message" className="visually-hidden">Message</label>
        <input id="message" value={input} onChange={(e) => setInput(e.target.value)} placeholder="I paid 250 for lunch…" autoComplete="off" enterKeyHint="send" />
        {busy ? (
          <button type="button" className={`btn ${styles.send} ${styles.stop}`} onClick={onStop} aria-label="Stop" title="Stop">
            <Icon name="stop" />
          </button>
        ) : (
          <button className={`btn btn-primary ${styles.send}`} disabled={!input.trim()} aria-label="Send">
            <Icon name="send" />
          </button>
        )}
      </form>
    </div>
  );
}
