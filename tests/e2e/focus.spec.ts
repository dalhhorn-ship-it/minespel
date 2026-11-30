// Release v26 Les in focus (0.17.0), AC356 to AC362 played in a real browser. The pure function has unit tests
// (src/content/focus.test.ts). The focus: only H.A.P.P.Y starts on, once per focus id (src/content/focus.ts).
import { expect, test, type Page } from '@playwright/test';
import pkg from '../../package.json' with { type: 'json' };
import { killApp, openApp, readState } from './helpers/app';
import { openCardAt, villagers } from './helpers/dorp';
import { loginAsParent, setupPin } from './helpers/gate';
import { FOCUS_ID, FOCUS_MODULE, REKENEN_MODULE, allModuleIds, readSwitches, setSwitches } from './helpers/switches';

const TAAL = 'cito-taalverzorging';
const REKENEN_EXAM = 'rekentoets-m6';
const HAPPY_ITEM = /^hp-/;

declare global {
  interface Window {
    __shared?: { name: string; text: string }[];
  }
}

interface Entry {
  item: { id: string };
}
interface Shape {
  entries: Entry[];
}

const breakState = (page: Page) => readState<Shape | null>(page, 'breakState');

async function reload(page: Page): Promise<void> {
  await page.reload();
  await openApp(page);
}

async function stubShare(page: Page) {
  await page.addInitScript(() => {
    window.__shared = [];
    (navigator as unknown as { canShare: () => boolean }).canShare = () => true;
    (navigator as unknown as { share: (d: { files: File[] }) => Promise<void> }).share = async (d) => {
      for (const f of d.files) window.__shared!.push({ name: f.name, text: await f.text() });
    };
  });
}

/** The state of every module: true when `enabled` is not false. */
async function moduleStates(page: Page): Promise<Record<string, boolean>> {
  const rec = await readSwitches(page);
  const out: Record<string, boolean> = {};
  for (const id of allModuleIds()) out[id] = rec.modules[id]?.enabled !== false;
  return out;
}

async function expectOnlyFocus(page: Page): Promise<void> {
  const states = await moduleStates(page);
  for (const [id, on] of Object.entries(states)) expect(on, id).toBe(id === FOCUS_MODULE);
  expect((await readSwitches(page)).focusId).toBe(FOCUS_ID);
}

async function openInhoud(page: Page): Promise<void> {
  await page.locator('.parent-nav-btn[data-section="inhoud"]').tap();
  await page.locator('.parent-content-picker').waitFor();
}

/** A module group of Inhoud kiezen is dimmed (opacity 0.6) when its module is off. */
const group = (page: Page, title: string) => page.locator('.parent-tree-group', { hasText: title }).first();

/** The on/off switch of one module row (In 13). */
const moduleSwitch = (page: Page, id: string) => page.locator(`[data-module-switch="${id}"]`);

async function startBreakAndEntries(page: Page): Promise<string[]> {
  await readState(page, 'startBreakNow');
  await expect.poll(async () => (await breakState(page))?.entries.length ?? 0).toBeGreaterThan(0);
  const ids = (await breakState(page))!.entries.map((e) => e.item.id);
  await readState(page, 'endBreakByParent');
  await expect.poll(() => readState<boolean>(page, 'isBreakActive')).toBe(false);
  return ids;
}

async function seedProgress(page: Page, records: Array<Record<string, unknown>>): Promise<void> {
  await page.evaluate(
    (records) =>
      new Promise<void>((resolve, reject) => {
        const open = indexedDB.open('dino-blokwereld');
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const tx = db.transaction('progress', 'readwrite');
          for (const r of records) tx.objectStore('progress').put(r, `${String(r.moduleId)}|${String(r.itemId)}`);
          tx.oncomplete = () => {
            db.close();
            resolve();
          };
          tx.onerror = () => reject(tx.error);
        };
      }),
    records,
  );
}

test.describe('the focus step (v26)', () => {
  test('AC357 AC362: a fresh iPad asks only H.A.P.P.Y in 3 breaks, in Extra oefenen and by a villager, with no outside request', async ({ page }) => {
    const outside: string[] = [];
    page.on('request', (r) => {
      const u = r.url();
      if (!u.startsWith('http://localhost') && !u.startsWith('data:') && !u.startsWith('blob:')) outside.push(u);
    });
    await openApp(page);
    await expectOnlyFocus(page);
    for (let i = 0; i < 3; i++) {
      const ids = await startBreakAndEntries(page);
      expect(ids.length).toBeGreaterThan(0);
      for (const id of ids) expect(id, `break ${i + 1}`).toMatch(HAPPY_ITEM);
    }
    // Extra oefenen lists only the H.A.P.P.Y topics.
    await readState(page, 'openPractice');
    await page.locator('[data-practice-topic]').first().waitFor();
    const topics = await page.locator('[data-practice-topic]').evaluateAll((els) => els.map((e) => e.getAttribute('data-practice-topic') ?? ''));
    expect(topics.length).toBeGreaterThan(0);
    for (const t of topics) expect(t.startsWith(`${FOCUS_MODULE}:`), t).toBe(true);
    await page.locator('[data-practice-topic]').first().tap();
    await page.locator('.break-screen').waitFor();
    await page.locator('.q-view, .lesson-view').first().waitFor();
    expect(outside).toEqual([]);
  });

  test('AC357: a villager asks the H.A.P.P.Y question when a Rekenen sum and a H.A.P.P.Y word are both seen', async ({ page }) => {
    await openApp(page);
    await seedProgress(page, [
      { moduleId: REKENEN_MODULE, itemId: 'tafels:7x8', box: 2, due: '2000-01-01', level: 'E6', topic: 'tafels', skill: 'tafels', seen: 1 },
      { moduleId: FOCUS_MODULE, itemId: 'hp-wo-001', box: 2, due: '2000-01-01', level: 'M6', topic: 'woorden', skill: 'woord-betekenis', seen: 1 },
    ]);
    await reload(page);
    await expectOnlyFocus(page);
    await readState(page, 'setPlayRemainingMs', 5 * 60_000);
    const v = (await villagers(page))[0]!;
    await openCardAt(page, v.id);
    await expect(page.locator('[data-testid="village-card"] .q-prompt')).toContainText('truck');
  });

  test('AC356: an iPad in use (Rekenen and Taal on, H.A.P.P.Y off, no focus id) gets the step once, a later choice stays', async ({ page }) => {
    await openApp(page);
    // The state of an iPad from before 0.17.0: the focus step has not run, the parent had chosen otherwise.
    await page.evaluate(
      () =>
        new Promise<void>((resolve, reject) => {
          const open = indexedDB.open('dino-blokwereld');
          open.onerror = () => reject(open.error);
          open.onsuccess = () => {
            const db = open.result;
            const tx = db.transaction('kv', 'readwrite');
            tx.objectStore('kv').put({ modules: { 'engels-happy': { enabled: false } } }, 'switches');
            tx.oncomplete = () => {
              db.close();
              resolve();
            };
            tx.onerror = () => reject(tx.error);
          };
        }),
    );
    await reload(page);
    await expectOnlyFocus(page);
    // The parent switches Rekenen on with its module switch in Inhoud kiezen (In 13) and the app boots again.
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(group(page, 'Rekenen basis')).toHaveCSS('opacity', '1');
    await readState(page, 'flushSave');
    await expect.poll(async () => (await moduleStates(page))[REKENEN_MODULE]).toBe(true);
    const before = JSON.stringify(await readSwitches(page));
    await reload(page);
    expect(JSON.stringify(await readSwitches(page))).toBe(before);
    expect((await moduleStates(page))[REKENEN_MODULE]).toBe(true);
    expect((await moduleStates(page))[FOCUS_MODULE]).toBe(true);
  });

  test('AC358: Inhoud kiezen shows H.A.P.P.Y on and the other modules off, and a choice of the parent survives a reload', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    await expect(group(page, 'Engels: H.A.P.P.Y')).toHaveCSS('opacity', '1');
    await expect(group(page, 'Rekenen basis')).toHaveCSS('opacity', '0.6');
    await expect(group(page, 'Taalverzorging')).toHaveCSS('opacity', '0.6');
    await expect(group(page, 'Engels: Runaway')).toHaveCSS('opacity', '0.6');
    await expect(group(page, 'Rekenen basis')).toContainText('0 vragen aan');
    // AC77 to AC79 still work after the step: the Rekenen module switch of the parent is saved and kept.
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(group(page, 'Rekenen basis')).toHaveCSS('opacity', '1');
    await expect.poll(async () => (await moduleStates(page))[REKENEN_MODULE]).toBe(true);
    await reload(page);
    await loginAsParent(page);
    await openInhoud(page);
    await expect(group(page, 'Rekenen basis')).toHaveCSS('opacity', '1');
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'true');
    await expect(moduleSwitch(page, FOCUS_MODULE)).toHaveAttribute('aria-pressed', 'true');
    await expect(moduleSwitch(page, TAAL)).toHaveAttribute('aria-pressed', 'false');
    expect((await readSwitches(page)).focusId).toBe(FOCUS_ID);
    // A later break can hold Rekenen questions.
    let sawRekenen = false;
    for (let i = 0; i < 25 && !sawRekenen; i++) {
      sawRekenen = (await startBreakAndEntries(page)).some((id) => !HAPPY_ITEM.test(id));
    }
    expect(sawRekenen).toBe(true);
  });

  test('AC359: a restored 0.17.0 backup keeps its switches, a backup without the focus id gets the step once, Alles wissen gives a fresh iPad', async ({ page }) => {
    await stubShare(page);
    await openApp(page);
    await setupPin(page);
    // Made with 0.17.0 after the parent switched Taal on.
    await setSwitches(page, { modules: [FOCUS_MODULE, TAAL] });
    await loginAsParent(page);
    await page.locator('.parent-nav-btn[data-section="import-export"]').tap();
    await page.locator('[data-testid="backup-make"]').tap();
    await page.waitForFunction(() => window.__shared!.length > 0);
    const file = (await page.evaluate(() => window.__shared!))[0]!;
    const json = JSON.parse(file.text) as { format: number; kv: { switches: { focusId?: string } } };
    expect(json.format).toBe(7);
    expect(json.kv.switches.focusId).toBe(FOCUS_ID);
    const nodeBuffer = (globalThis as unknown as { Buffer: { from: (s: string) => unknown } }).Buffer;
    const restore = async (name: string, text: string) => {
      await page.locator('.parent-nav-btn[data-section="import-export"]').tap();
      const chooser = page.waitForEvent('filechooser');
      await page.locator('[data-testid="backup-restore"]').tap();
      await (await chooser).setFiles({ name, mimeType: 'application/json', buffer: nodeBuffer.from(text) as never });
      await page.evaluate(() => ((window as unknown as { __oldPage?: boolean }).__oldPage = true));
      await page.locator('[data-testid="restore-yes"]').tap();
      await expect
        .poll(() => page.evaluate(() => (window as unknown as { __oldPage?: boolean }).__oldPage === true).catch(() => true), { timeout: 20_000 })
        .toBe(false);
      await page.waitForFunction(() => (window as unknown as { __dino?: { ready?: () => boolean } }).__dino?.ready?.() === true);
    };
    // Something else is set on this iPad, then the backup comes back: Taal is on again and nothing ran.
    await setSwitches(page, { modules: [FOCUS_MODULE] });
    await restore(file.name, file.text);
    let states = await moduleStates(page);
    expect(states[TAAL]).toBe(true);
    expect(states[FOCUS_MODULE]).toBe(true);
    expect(states[REKENEN_MODULE]).toBe(false);
    // A backup of 0.16.0 or earlier: no focus id, Rekenen on.
    const old = JSON.parse(file.text) as { kv: { switches: Record<string, unknown> } };
    delete old.kv.switches.focusId;
    old.kv.switches.modules = { [REKENEN_MODULE]: { enabled: true }, [FOCUS_MODULE]: { enabled: false } };
    await loginAsParent(page);
    await restore('old.json', JSON.stringify(old));
    states = await moduleStates(page);
    for (const [id, on] of Object.entries(states)) expect(on, id).toBe(id === FOCUS_MODULE);
    expect((await readSwitches(page)).focusId).toBe(FOCUS_ID);
    // Alles wissen: a fresh iPad, the step runs again.
    await loginAsParent(page);
    await page.locator('.parent-nav-btn[data-section="instellingen"]').tap();
    await setSwitches(page, { modules: 'all' });
    for (const name of ['Alles wissen', 'Ja, ga verder', 'Ja, wis alles echt']) {
      const b = page.locator('.parent-settings button', { hasText: name }).first();
      await b.scrollIntoViewIfNeeded();
      if (name === 'Ja, wis alles echt') await page.evaluate(() => ((window as unknown as { __oldPage?: boolean }).__oldPage = true));
      await b.tap();
    }
    await expect
      .poll(() => page.evaluate(() => (window as unknown as { __oldPage?: boolean }).__oldPage === true).catch(() => true), { timeout: 20_000 })
      .toBe(false);
    await page.waitForFunction(() => (window as unknown as { __dino?: { ready?: () => boolean } }).__dino?.ready?.() === true);
    await expectOnlyFocus(page);
  });

  test('AC360: Examens still lists every exam and an exam of a switched off module can be started and finished', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await expectOnlyFocus(page);
    await loginAsParent(page);
    await page.locator('.parent-nav-btn[data-section="examens"]').tap();
    await expect(page.locator('[data-testid="parent-exams"]')).toBeVisible();
    // Every lesson (module) with exams is listed, also the ones that are off.
    for (const id of [REKENEN_MODULE, TAAL, FOCUS_MODULE]) await expect(page.locator(`[data-lesson="${id}"]`)).toHaveCount(1);
    await page.locator(`[data-lesson="${REKENEN_MODULE}"]`).tap();
    await page.locator(`[data-exam="${REKENEN_MODULE}/${REKENEN_EXAM}"]`).tap();
    await page.locator('[data-testid="exam-begin"]').tap();
    await expect(page.locator('[data-testid="exam-number"]')).toHaveText(/^Vraag 1 van \d+$/);
    const count = Number((await page.locator('[data-testid="exam-number"]').innerText()).replace(/^Vraag 1 van /, ''));
    for (let i = 0; i < count; i++) {
      await readState(page, 'examAnswer', true);
      if (i < count - 1) await expect.poll(async () => (await readState<{ index: number } | null>(page, 'examState'))?.index).toBe(i + 1);
    }
    await expect.poll(async () => (await readState<{ phase: string } | null>(page, 'examState'))?.phase).toMatch(/end|review/);
  });

  test('AC362 AC363: no new setting, and Instellingen shows 0.17.0', async ({ page }) => {
    expect(pkg.version).toBe('0.17.0');
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await page.locator('.parent-nav-btn[data-section="instellingen"]').tap();
    await expect(page.locator('.parent-settings')).toContainText('Versie 0.17.0');
    await expect(page.locator('.parent-settings')).not.toContainText(/focus/i);
  });
});

test.describe('the module switch in Inhoud kiezen (v26 In 13)', () => {
  test('AC364: every module row has its own switch, at least 44 by 44, labelled with the module name', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    const ids = allModuleIds();
    await expect(page.locator('[data-module-switch]')).toHaveCount(ids.length);
    for (const id of ids) {
      const sw = moduleSwitch(page, id);
      await sw.scrollIntoViewIfNeeded();
      const box = (await sw.boundingBox())!;
      expect(box.width, id).toBeGreaterThanOrEqual(44);
      expect(box.height, id).toBeGreaterThanOrEqual(44);
      const label = (await sw.getAttribute('aria-label'))!;
      expect(label.length, id).toBeGreaterThan(0);
      // The label is the module name shown in the row, and the switch reads as on or off.
      await expect(page.locator('.parent-tree-group', { has: sw })).toContainText(label);
      expect(['true', 'false']).toContain(await sw.getAttribute('aria-pressed'));
    }
    await expect(moduleSwitch(page, FOCUS_MODULE)).toHaveAttribute('aria-label', 'Engels: H.A.P.P.Y');
    // Same look as the subject and topic switches: the same button class, the same Aan and Uit words.
    const cls = (await moduleSwitch(page, FOCUS_MODULE).getAttribute('class'))!;
    expect(cls).toContain('parent-btn');
    expect(cls).toContain('parent-btn-primary');
    await expect(moduleSwitch(page, FOCUS_MODULE)).toHaveText('Aan');
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveText('Uit');
  });

  test('AC365: a tap saves at once, a second tap switches off, and the choice survives reload and a kill', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    const before = await readSwitches(page);
    const sw = moduleSwitch(page, REKENEN_MODULE);
    await sw.tap();
    await expect(sw).toHaveAttribute('aria-pressed', 'true');
    await expect.poll(async () => (await readSwitches(page)).modules[REKENEN_MODULE]?.enabled).toBe(true);
    // No other change to the record: the subject was already on, every other module is as it was.
    const after = await readSwitches(page);
    for (const id of allModuleIds().filter((i) => i !== REKENEN_MODULE)) {
      expect(after.modules[id]?.enabled, id).toBe(before.modules[id]?.enabled);
    }
    expect(after.subjects?.rekenen).not.toBe(false);
    await reload(page);
    await loginAsParent(page);
    await openInhoud(page);
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'true');
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'false');
    await expect.poll(async () => (await readSwitches(page)).modules[REKENEN_MODULE]?.enabled).toBe(false);
    await moduleSwitch(page, TAAL).tap();
    await expect.poll(async () => (await readSwitches(page)).modules[TAAL]?.enabled).toBe(true);
    const fresh = await killApp(page);
    await loginAsParent(fresh);
    await openInhoud(fresh);
    await expect(moduleSwitch(fresh, TAAL)).toHaveAttribute('aria-pressed', 'true');
    await expect(moduleSwitch(fresh, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'false');
    await expect(moduleSwitch(fresh, FOCUS_MODULE)).toHaveAttribute('aria-pressed', 'true');
  });

  test('AC366: an off module dims its topics and keeps their values, and the line counts update after each tap', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    const rekenen = group(page, 'Rekenen basis');
    await expect(rekenen).toHaveCSS('opacity', '0.6');
    await expect(rekenen).toContainText('0 vragen aan');
    const topic = rekenen.locator('button[aria-label^="Onderwerp"]').first();
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(rekenen).toHaveCSS('opacity', '1');
    await expect(rekenen).not.toContainText('0 vragen aan');
    // The parent switches the first topic off: its own value is off.
    await topic.tap();
    await expect(topic).toHaveAttribute('aria-pressed', 'false');
    await expect.poll(async () => Object.values((await readSwitches(page)).modules[REKENEN_MODULE]?.topics ?? {})).toContain(false);
    const ownTopics = JSON.stringify((await readSwitches(page)).modules[REKENEN_MODULE]?.topics);
    const withTopicOff = (await rekenen.innerText()).split('\n').find((l) => l.startsWith('Rekenen basis'))!;
    // The module goes off: dimmed again, line count 0, the topic values in the record stay.
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(rekenen).toHaveCSS('opacity', '0.6');
    await expect(rekenen).toContainText('0 vragen aan');
    await expect.poll(async () => (await readSwitches(page)).modules[REKENEN_MODULE]?.enabled).toBe(false);
    expect(JSON.stringify((await readSwitches(page)).modules[REKENEN_MODULE]?.topics)).toBe(ownTopics);
    // The module comes back: normal again, the same topic stays off and the line count is as before.
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(rekenen).toHaveCSS('opacity', '1');
    await expect(topic).toHaveAttribute('aria-pressed', 'false');
    expect(JSON.stringify((await readSwitches(page)).modules[REKENEN_MODULE]?.topics)).toBe(ownTopics);
    expect((await rekenen.innerText()).split('\n').find((l) => l.startsWith('Rekenen basis'))).toBe(withTopicOff);
  });

  test('AC367: switching a module on also switches an off subject on, switching it off leaves the subject', async ({ page }) => {
    await openApp(page);
    await setupPin(page);
    await setSwitches(page, { modules: [FOCUS_MODULE], subjects: { rekenen: false } });
    await reload(page);
    await loginAsParent(page);
    await openInhoud(page);
    const subj = page.locator('button[aria-label="Vak Rekenen"]');
    await expect(subj).toHaveAttribute('aria-pressed', 'false');
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(subj).toHaveAttribute('aria-pressed', 'true');
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'true');
    await expect
      .poll(async () => {
        const r = await readSwitches(page);
        return [r.subjects?.rekenen, r.modules[REKENEN_MODULE]?.enabled];
      })
      .toEqual([true, true]);
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await expect(subj).toHaveAttribute('aria-pressed', 'true');
    await expect.poll(async () => (await readSwitches(page)).modules[REKENEN_MODULE]?.enabled).toBe(false);
    expect((await readSwitches(page)).subjects?.rekenen).toBe(true);
  });

  test('AC368: Rekenen on and H.A.P.P.Y off with the module switches survive a backup and restore, and the step does not run', async ({ page }) => {
    await stubShare(page);
    await openApp(page);
    await setupPin(page);
    await loginAsParent(page);
    await openInhoud(page);
    await moduleSwitch(page, REKENEN_MODULE).tap();
    await moduleSwitch(page, FOCUS_MODULE).tap();
    await expect.poll(async () => (await moduleStates(page))[FOCUS_MODULE]).toBe(false);
    await expect.poll(async () => (await moduleStates(page))[REKENEN_MODULE]).toBe(true);
    await page.locator('.parent-nav-btn[data-section="import-export"]').tap();
    await page.locator('[data-testid="backup-make"]').tap();
    await page.waitForFunction(() => window.__shared!.length > 0);
    const file = (await page.evaluate(() => window.__shared!))[0]!;
    // Something else is set, then the backup comes back.
    await setSwitches(page, { modules: [TAAL] });
    const nodeBuffer = (globalThis as unknown as { Buffer: { from: (s: string) => unknown } }).Buffer;
    await page.locator('.parent-nav-btn[data-section="import-export"]').tap();
    const chooser = page.waitForEvent('filechooser');
    await page.locator('[data-testid="backup-restore"]').tap();
    await (await chooser).setFiles({ name: file.name, mimeType: 'application/json', buffer: nodeBuffer.from(file.text) as never });
    await page.evaluate(() => ((window as unknown as { __oldPage?: boolean }).__oldPage = true));
    await page.locator('[data-testid="restore-yes"]').tap();
    await expect
      .poll(() => page.evaluate(() => (window as unknown as { __oldPage?: boolean }).__oldPage === true).catch(() => true), { timeout: 20_000 })
      .toBe(false);
    await page.waitForFunction(() => (window as unknown as { __dino?: { ready?: () => boolean } }).__dino?.ready?.() === true);
    await loginAsParent(page);
    await openInhoud(page);
    await expect(moduleSwitch(page, REKENEN_MODULE)).toHaveAttribute('aria-pressed', 'true');
    await expect(moduleSwitch(page, FOCUS_MODULE)).toHaveAttribute('aria-pressed', 'false');
    await expect(moduleSwitch(page, TAAL)).toHaveAttribute('aria-pressed', 'false');
    const states = await moduleStates(page);
    expect(states[REKENEN_MODULE]).toBe(true);
    expect(states[FOCUS_MODULE]).toBe(false);
    expect((await readSwitches(page)).focusId).toBe(FOCUS_ID);
  });
});
