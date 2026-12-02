// Writes training/tools.json: the tool declarations and system prompt exactly as the app sends them.
// Concept: train on what the model will really see, so the fine-tune and the app never drift apart.
import { createServer } from 'vite';
import { writeFileSync } from 'node:fs';

// The app's prompt reads today's date through its storage layer; give it a stand-in.
const memory = new Map();
globalThis.localStorage = { getItem: (k) => memory.get(k) ?? null, setItem: (k, v) => memory.set(k, v), removeItem: (k) => memory.delete(k) };
globalThis.window = { addEventListener() {} };

// Vite compiles the app's TypeScript on the fly, so this reads the real source files.
const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
const { declarations } = await vite.ssrLoadModule('/src/agent/declarations.ts');
const { systemInstruction } = await vite.ssrLoadModule('/src/agent/prompt.ts');
const { localDate } = await vite.ssrLoadModule('/src/lib/store.ts');
await vite.close();

const weekday = new Date().toLocaleDateString('en-GB', { weekday: 'long' });
const system = systemInstruction('').replace(localDate(), '{DATE}').replace(weekday, '{WEEKDAY}');
const tools = declarations.map((d) => ({ type: 'function', function: { name: d.name, description: d.description, parameters: d.parametersJsonSchema } }));
writeFileSync('training/tools.json', JSON.stringify({ system, persona: 'Extra instructions from the app owner: {PERSONA}', tools }, null, 2) + '\n');
console.log(`Wrote training/tools.json: ${tools.length} tools.`);
