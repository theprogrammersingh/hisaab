// Ready-made replies for the offline brain once a tool has run, so the small model doesn't run twice.
// Concept: a hybrid agent. The model chooses the action; plain code confirms what happened.
import { formatDay, formatRs } from '../lib/store';
import type { Turn } from './types';

type Result = Record<string, unknown>;
type Brief = { amount: number; category: string; note: string; date: string };

const isBrief = (value: unknown): value is Brief =>
  typeof value === 'object' && value !== null && typeof (value as Brief).amount === 'number';

function replyFor(name: string, result: Result): string | null {
  if (typeof result.error === 'string') {
    // The user said no: nothing more to work out. Other errors go back to the model to handle.
    return result.error.startsWith('The user said no') ? "Okay, I didn't do that." : null;
  }
  if (name === 'addExpense' && isBrief(result.expense)) {
    const { amount, note, category, date } = result.expense;
    const day = formatDay(date);
    const when = day === 'Today' || day === 'Yesterday' ? day.toLowerCase() : `on ${day}`;
    return `Added ${formatRs(amount)} for ${note} (${category}), ${when}.`;
  }
  if (name === 'deleteExpense' && isBrief(result.deleted)) {
    return `Deleted ${result.deleted.note}, ${formatRs(result.deleted.amount)}.`;
  }
  if (name === 'shareSummary' && result.ok) return 'Shared.';
  return null; // e.g. listExpenses: the model may still need to act on the list
}

// The last turn holds the tool results. A reply only when every result has one.
export function quickReply(last: Turn | undefined): string | null {
  const results = (last?.parts ?? []).map((part) => part.functionResponse).filter((r) => r !== undefined);
  if (!results.length) return null;
  const replies = results.map((r) => replyFor(r.name ?? '', (r.response ?? {}) as Result));
  return replies.every((text) => text !== null) ? replies.join(' ') : null;
}
