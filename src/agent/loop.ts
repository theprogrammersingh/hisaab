// The agent loop: ask the brain to decide, run the tools it asks for, and repeat, at most 6 times.
// Concept: this is the whole "agent". The model decides; the browser acts; the results go back.
import type { Brain, Declaration, ToolCall, TraceEvent, Turn } from './types';
import { runTool, type Guard } from './tools';

export const MAX_STEPS = 6;
export const MAX_TURNS = 30;
export const STEP_LIMIT_MESSAGE = 'I stopped after too many steps. Please try a simpler request.';

export type LoopSetup = {
  brain: Brain;
  declarations: Declaration[];
  system: string;
  guard: Guard;
  onTrace: (trace: TraceEvent[]) => void; // called whenever the trace changes
  onPhase: (text: string) => void; // the loader's line: "Asking Gemini…", "Running addExpense…"
};

export type LoopResult = { reply: string; history: Turn[]; trace: TraceEvent[] };

export async function runAgent(history: Turn[], userText: string, setup: LoopSetup): Promise<LoopResult> {
  const { brain, declarations, system, guard, onTrace, onPhase } = setup;
  // 1. Add the user's message to the conversation.
  const contents: Turn[] = [...history, { role: 'user', parts: [{ text: userText }] }];
  const trace: TraceEvent[] = [];
  const update = () => onTrace([...trace]);

  for (let step = 1; step <= MAX_STEPS; step++) {
    // 2. Ask the current brain to decide.
    onPhase(brain.thinking);
    const decision = await brain.decide(contents, declarations, system, onPhase);
    contents.push(decision.turn); // kept exactly as the brain returned it

    // 3. Text: that's the answer. Stop.
    if (decision.kind === 'text') {
      return { reply: decision.text, history: trimHistory(contents), trace };
    }

    // 4. Tool calls: run each one in the browser, record it, and send the results back.
    const responses = [];
    for (const call of decision.calls) {
      responses.push({ functionResponse: await runOne(call, guard, trace, update, onPhase) });
    }
    contents.push({ role: 'user', parts: responses });
  }

  // 5. Too many steps: stop rather than loop forever.
  trace.push({ kind: 'stop', message: `Stopped after ${MAX_STEPS} steps.` });
  update();
  contents.push({ role: 'model', parts: [{ text: STEP_LIMIT_MESSAGE }] });
  return { reply: STEP_LIMIT_MESSAGE, history: trimHistory(contents), trace };
}

async function runOne(call: ToolCall, guard: Guard, trace: TraceEvent[], update: () => void, onPhase: (t: string) => void) {
  onPhase(`Running ${call.name}…`);
  const index = trace.push({ kind: 'call', name: call.name, args: call.args, status: 'running' }) - 1;
  update();
  const outcome = await runTool(call, guard);
  trace[index] = { kind: 'call', name: call.name, args: call.args, status: outcome.status, result: outcome.result };
  update();
  return { id: call.id, name: call.name, response: outcome.result };
}

// Keep the last MAX_TURNS turns for follow-ups like "delete that one". We cut only at a turn where
// the user typed text, so a tool call is never separated from its result.
export function trimHistory(contents: Turn[]): Turn[] {
  if (contents.length <= MAX_TURNS) return contents;
  for (let i = contents.length - MAX_TURNS; i < contents.length; i++) {
    const turn = contents[i];
    if (turn.role === 'user' && turn.parts?.some((p) => p.text !== undefined)) return contents.slice(i);
  }
  return contents.slice(-2);
}
