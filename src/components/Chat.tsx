// The Chat screen: talk to the agent, watch it work, and open the trace under each reply.
// Concept: this is where the loop runs. One message in, any number of tool calls, one reply out.
import { useEffect, useRef, useState } from 'react';
import { runAgent } from '../agent/loop';
import { activeDeclarations } from '../agent/declarations';
import { systemInstruction } from '../agent/prompt';
import { geminiBrain } from '../agent/gemini-brain';
import { offlineBrain } from '../agent/offline-brain';
import { BrainError, type TraceEvent, type Turn } from '../agent/types';
import { getStudio, isToolEnabled } from '../lib/studio';
import { usePrefs } from '../lib/prefs';
import { AI_STUDIO_URL } from '../lib/key';
import { askToConfirm } from './ConfirmSheet';
import { Icon, Robot } from './Icons';
import { Loader } from './Loader';
import { Trace } from './Trace';
import styles from './Chat.module.css';

type Message = { id: number; role: 'user' | 'agent'; text: string; trace?: TraceEvent[]; error?: BrainError['kind'] };

const SUGGESTIONS = [
  'I paid 120 for a bus yesterday',
  'How much did I spend on food?',
  'Delete the momo one',
  'Add some money',
  'Add 250 for lunch',
];

export function Chat({ onOpenSettings }: { onOpenSettings: () => void }) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [phase, setPhase] = useState('');
  const history = useRef<Turn[]>([]); // the conversation the brain sees, kept for follow-ups
  const end = useRef<HTMLDivElement>(null);
  const { brain } = usePrefs();

  // Keep the newest message in view by scrolling the screen's own container (not the whole page).
  useEffect(() => {
    const scroller = end.current?.closest('main');
    if (scroller) scroller.scrollTop = scroller.scrollHeight;
  }, [messages, busy, phase]);

  const addMessage = (message: Omit<Message, 'id'>) => setMessages((list) => [...list, { ...message, id: Date.now() + list.length }]);

  async function send(raw: string) {
    const text = raw.trim();
    if (!text || busy) return;
    addMessage({ role: 'user', text });
    setInput('');
    setBusy(true);
    let trace: TraceEvent[] = [];
    const studio = getStudio(); // Studio changes apply from the next message
    try {
      const result = await runAgent(history.current, text, {
        brain: brain === 'offline' ? offlineBrain : geminiBrain,
        declarations: activeDeclarations(studio),
        system: systemInstruction(studio.persona),
        guard: { isEnabled: isToolEnabled, confirm: askToConfirm },
        onTrace: (latest) => (trace = latest),
        onPhase: setPhase,
      });
      history.current = result.history;
      addMessage({ role: 'agent', text: result.reply, trace: result.trace });
    } catch (err) {
      const error = err instanceof BrainError ? err : new BrainError('Something went wrong. Please try again.');
      addMessage({ role: 'agent', text: error.message, trace, error: error.kind });
    } finally {
      setBusy(false);
      setPhase('');
    }
  }

  function newChat() {
    history.current = [];
    setMessages([]);
  }

  return (
    <section className={styles.chat} aria-labelledby="chat-title">
      <div className={styles.top}>
        <h2 id="chat-title" className="visually-hidden">Chat</h2>
        <button className="btn btn-ghost" onClick={newChat} disabled={busy || !messages.length}>
          <Icon name="plus" /> New chat
        </button>
      </div>

      <div className={styles.log} role="log" aria-live="polite">
        {!messages.length && (
          <div className={styles.empty}>
            <Robot size={56} />
            <p>Tell me what you spent, ask about your spending, or ask me to delete something.</p>
          </div>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`${styles.bubble} ${styles[m.role]} ${m.error ? styles.error : ''}`}>
            {m.error && <Icon name="error" className={`icon ${styles.errorIcon}`} />}
            <p>{m.text}</p>
            {m.error === 'key' && (
              <p className={styles.links}>
                <a href={AI_STUDIO_URL} target="_blank" rel="noreferrer">Get a free key from AI Studio</a>
                <button className={styles.linkButton} onClick={onOpenSettings}>Open Settings</button>
              </p>
            )}
            {m.trace && <Trace trace={m.trace} />}
          </div>
        ))}
        {busy && (
          <div className={`${styles.bubble} ${styles.agent}`}>
            <Loader text={phase || 'Thinking…'} />
          </div>
        )}
        <div ref={end} />
      </div>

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
          <button className={`btn btn-primary ${styles.send}`} disabled={busy || !input.trim()} aria-label={busy ? 'Working' : 'Send'}>
            {busy ? <span className={styles.spinner} /> : <Icon name="send" />}
          </button>
        </form>
      </div>
    </section>
  );
}
