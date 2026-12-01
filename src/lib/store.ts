// Expenses, saved in localStorage on this device, plus small helpers for dates and rupees.
// Concept: the app's own data. Tools read and change it; the model never touches it directly.
import { persisted } from './persisted';
import type { Expense } from '../agent/types';

const pad = (n: number) => String(n).padStart(2, '0');

// Today (or a day before/after) as YYYY-MM-DD in the user's own time zone.
export function localDate(offsetDays = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function formatRs(amount: number): string {
  return `Rs ${amount.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
}

export function formatDay(date: string): string {
  if (date === localDate()) return 'Today';
  if (date === localDate(-1)) return 'Yesterday';
  const [y, m, d] = date.split('-').map(Number);
  return new Date(y, m - 1, d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
}

function sampleExpenses(): Expense[] {
  return [
    { id: 'momo1', amount: 180, category: 'food', note: 'Momo', date: localDate(), createdAt: 3 },
    { id: 'taxi1', amount: 450, category: 'travel', note: 'Taxi to Thamel', date: localDate(-1), createdAt: 2 },
    { id: 'chiya1', amount: 40, category: 'food', note: 'Chiya', date: localDate(-1), createdAt: 1 },
  ];
}

const expenses = persisted<Expense[]>('hisaab.expenses', sampleExpenses);
export const useExpenses = expenses.use;
export const getExpenses = expenses.get;

export function newestFirst(list: Expense[]): Expense[] {
  return [...list].sort((a, b) => b.date.localeCompare(a.date) || b.createdAt - a.createdAt);
}

// Other parts of the app (the "Added" toast) listen for changes here.
type Change = { kind: 'added' | 'deleted'; expense: Expense };
const changeListeners = new Set<(change: Change) => void>();
export function onExpenseChange(listener: (change: Change) => void) {
  changeListeners.add(listener);
  return () => void changeListeners.delete(listener);
}

// Short ids are easy for a model to copy back exactly.
function newId(): string {
  return Math.random().toString(36).slice(2, 8);
}

export function addExpense(input: Omit<Expense, 'id' | 'createdAt'>): Expense {
  const expense: Expense = { ...input, id: newId(), createdAt: Date.now() };
  expenses.set([expense, ...expenses.get()]);
  changeListeners.forEach((listener) => listener({ kind: 'added', expense }));
  return expense;
}

export function removeExpense(id: string): Expense | null {
  const found = expenses.get().find((e) => e.id === id) ?? null;
  if (!found) return null;
  expenses.set(expenses.get().filter((e) => e.id !== id));
  changeListeners.forEach((listener) => listener({ kind: 'deleted', expense: found }));
  return found;
}

export function resetSampleData() {
  expenses.set(sampleExpenses());
}
