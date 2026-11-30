// Shared e2e helper for the module switches (v26 Les in focus). A spec never relies on which modules start on:
// it sets the switches itself. The helper always writes the focus id too, so the boot's focus step
// (src/content/focus.ts) does not undo the setup. Call it after the first openApp (the database exists),
// then reload, or call it before a reload that follows anyway.
import type { Page } from '@playwright/test';

// The e2e files have no node types, so node:fs comes from the process, as in the other specs.
interface Fs {
  existsSync(p: string): boolean;
  readFileSync(p: string, enc: string): string;
  readdirSync(p: string, o: { withFileTypes: true }): Array<{ name: string; isDirectory(): boolean }>;
}
const fs = (globalThis as unknown as { process: { getBuiltinModule(n: string): unknown } }).process.getBuiltinModule('node:fs') as Fs;

export const FOCUS_ID = 'happy-2026-11-30';
export const FOCUS_MODULE = 'engels-happy';
/** The built in Rekenen module (src/content/rekenen/module.ts). Every other module is a folder in docs/modules. */
export const REKENEN_MODULE = 'rekenen-basis';

/** Every module id: the built in Rekenen and Taal and each folder module on disk. */
export function allModuleIds(): string[] {
  const folders = fs
    .readdirSync('docs/modules', { withFileTypes: true })
    .filter((d) => d.isDirectory() && fs.existsSync(`docs/modules/${d.name}/module.json`))
    .map((d) => String((JSON.parse(fs.readFileSync(`docs/modules/${d.name}/module.json`, 'utf8')) as { id?: string }).id ?? d.name));
  return [...new Set([REKENEN_MODULE, ...folders])];
}

export interface SwitchSetup {
  /** `all`: every module on. A list: only those modules on, every other module off. */
  modules: 'all' | string[];
  /** Subject switches to merge in, for example `{ engels: false }`. */
  subjects?: Record<string, boolean>;
}

/** Merges the setup into the saved switches record (levels, weights, topics and skills stay) and writes the focus id. */
export async function setSwitches(page: Page, setup: SwitchSetup): Promise<void> {
  const ids = allModuleIds();
  await page.evaluate(
    ({ ids, setup, focusId }) =>
      new Promise<void>((resolve, reject) => {
        const open = indexedDB.open('dino-blokwereld');
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const tx = db.transaction('kv', 'readwrite');
          const store = tx.objectStore('kv');
          const get = store.get('switches');
          get.onsuccess = () => {
            const cur = (get.result ?? { modules: {} }) as { modules?: Record<string, Record<string, unknown>>; subjects?: Record<string, boolean> };
            const modules: Record<string, Record<string, unknown>> = { ...(cur.modules ?? {}) };
            for (const id of ids) {
              const on = setup.modules === 'all' || setup.modules.includes(id);
              modules[id] = { ...(modules[id] ?? {}), enabled: on };
            }
            const subjects = { ...(cur.subjects ?? {}), ...(setup.subjects ?? {}) };
            store.put({ ...cur, modules, subjects, focusId }, 'switches');
          };
          tx.oncomplete = () => {
            db.close();
            resolve();
          };
          tx.onerror = () => reject(tx.error);
        };
      }),
    { ids, setup, focusId: FOCUS_ID },
  );
}

/** Reads the saved switches record straight from IndexedDB. */
export async function readSwitches(page: Page): Promise<{ modules: Record<string, { enabled?: boolean; topics?: Record<string, boolean> }>; focusId?: string; subjects?: Record<string, boolean> }> {
  return page.evaluate(
    () =>
      new Promise((resolve, reject) => {
        const open = indexedDB.open('dino-blokwereld');
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const get = db.transaction('kv', 'readonly').objectStore('kv').get('switches');
          get.onsuccess = () => {
            db.close();
            resolve(get.result ?? { modules: {} });
          };
          get.onerror = () => reject(get.error);
        };
      }),
  );
}
