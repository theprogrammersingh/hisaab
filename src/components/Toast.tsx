// The "Added Rs 250 · Undo" toast that appears whenever an expense is added, by you or the agent.
// Concept: feedback. When the agent changes your data, the app tells you and lets you undo it.
import { useEffect, useState } from 'react';
import { formatRs, onExpenseChange, removeExpense } from '../lib/store';
import type { Expense } from '../agent/types';
import { Icon } from './Icons';
import styles from './Toast.module.css';

export function Toast() {
  const [added, setAdded] = useState<Expense | null>(null);

  useEffect(
    () =>
      onExpenseChange((change) => {
        if (change.kind === 'added') setAdded(change.expense);
      }),
    [],
  );

  useEffect(() => {
    if (!added) return;
    const timer = setTimeout(() => setAdded(null), 5000);
    return () => clearTimeout(timer);
  }, [added]);

  return (
    <div className={styles.region} aria-live="polite">
      {added && (
        <div className={styles.toast} key={added.id}>
          <Icon name="checkCircle" className={`icon ${styles.ok}`} />
          <span>
            Added {formatRs(added.amount)}
            <span className="visually-hidden">, {added.note}</span>
          </span>
          <span aria-hidden="true" className="muted">·</span>
          <button
            className={styles.undo}
            onClick={() => {
              removeExpense(added.id);
              setAdded(null);
            }}
          >
            Undo
          </button>
        </div>
      )}
    </div>
  );
}
