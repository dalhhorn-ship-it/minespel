import { describe, expect, it } from 'vitest';
import { defaultKv, type SwitchesRecord } from '../storage/schema';
import { createCatalog, REKENEN_MODULE_ID, TAAL_MODULE_ID, type Catalog } from './catalog';
import { applyFocus, FOCUS } from './focus';
import { isModuleOn, isSubjectOn, setModuleLevels, setModuleOn, setModuleWeight, setSkillOn, setSubjectOn, setTopicOn } from './switches';

const catalog = createCatalog();
const others = catalog.modules().map((b) => b.module.id).filter((id) => id !== FOCUS.moduleId);

/** The same catalog without the focus module (its folder failed to load). */
function withoutFocus(): Catalog {
  const full = createCatalog();
  return {
    ...full,
    modules: () => full.modules().filter((b) => b.module.id !== FOCUS.moduleId),
    getModule: (id: string) => (id === FOCUS.moduleId ? undefined : full.getModule(id)),
  };
}

describe('focus step (v26)', () => {
  it('AC353: the catalog holds the focus module, Rekenen, Taal and another English module', () => {
    expect(FOCUS.id).toBe('happy-2026-11-30');
    expect(catalog.getModule(FOCUS.moduleId)).toBeTruthy();
    expect(others).toContain(REKENEN_MODULE_ID);
    expect(others).toContain(TAAL_MODULE_ID);
    expect(others.some((id) => catalog.getModule(id)?.module.subject === 'engels')).toBe(true);
  });

  it('AC353: only the focus module is on, the engels subject is on and the focus id is saved', () => {
    const out = applyFocus(defaultKv('switches'), catalog);
    expect((out.modules[FOCUS.moduleId] as { enabled: boolean }).enabled).toBe(true);
    for (const id of others) expect((out.modules[id] as { enabled: boolean }).enabled).toBe(false);
    expect(isModuleOn(out, catalog, FOCUS.moduleId)).toBe(true);
    expect(isSubjectOn(out, 'engels')).toBe(true);
    expect(out.focusId).toBe('happy-2026-11-30');
  });

  it('AC353: engels subject off comes back on, other changes stay as they were', () => {
    const topic = catalog.getModule(TAAL_MODULE_ID)!.topics[0]!.id;
    let rec: SwitchesRecord = defaultKv('switches');
    rec = setSubjectOn(rec, 'rekenen', false);
    rec = setSubjectOn(rec, 'engels', false);
    rec = setModuleLevels(rec, catalog, TAAL_MODULE_ID, ['M6']);
    rec = setModuleWeight(rec, TAAL_MODULE_ID, 4);
    rec = setTopicOn(rec, TAAL_MODULE_ID, topic, false);
    rec = setSkillOn(rec, TAAL_MODULE_ID, topic, 'x', false);
    const out = applyFocus(rec, catalog);
    const strip = (r: SwitchesRecord) => {
      const copy = JSON.parse(JSON.stringify(r)) as SwitchesRecord;
      for (const [id, m] of Object.entries(copy.modules) as [string, { enabled?: boolean }][]) {
        delete m.enabled;
        if (Object.keys(m).length === 0) delete copy.modules[id];
      }
      delete copy.focusId;
      delete (copy as { subjects?: Record<string, boolean> }).subjects!.engels;
      return copy;
    };
    expect(strip(out)).toEqual(strip(rec));
    expect(isSubjectOn(out, 'rekenen')).toBe(false);
    expect(isSubjectOn(out, 'engels')).toBe(true);
  });

  it('AC354: a record with the focus id comes out unchanged', () => {
    let rec: SwitchesRecord = { ...defaultKv('switches'), focusId: FOCUS.id };
    rec = setModuleOn(rec, FOCUS.moduleId, false);
    rec = setModuleOn(rec, REKENEN_MODULE_ID, true);
    const before = JSON.stringify(rec);
    expect(JSON.stringify(applyFocus(rec, catalog))).toBe(before);
  });

  it('AC355: without the focus module nothing changes and no focus id is saved, the next boot applies it', () => {
    const rec = setModuleOn(defaultKv('switches'), REKENEN_MODULE_ID, true);
    const before = JSON.stringify(rec);
    const out = applyFocus(rec, withoutFocus());
    expect(JSON.stringify(out)).toBe(before);
    expect(out.focusId).toBeUndefined();
    const next = applyFocus(out, catalog);
    expect(next.focusId).toBe(FOCUS.id);
    expect(isModuleOn(next, catalog, REKENEN_MODULE_ID)).toBe(false);
  });

  it('AC356: the step runs once, a later choice of the parent stays', () => {
    const first = applyFocus(setModuleOn(defaultKv('switches'), FOCUS.moduleId, false), catalog);
    const parent = setModuleOn(first, REKENEN_MODULE_ID, true);
    const again = applyFocus(parent, catalog);
    expect(again).toBe(parent);
    expect(isModuleOn(again, catalog, REKENEN_MODULE_ID)).toBe(true);
  });
});
