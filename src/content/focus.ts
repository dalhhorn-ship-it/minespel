// The focus step (v26 Les in focus, PRD 12): one lesson on, every other lesson off, once per focus id.
// Pure function over SwitchesRecord and Catalog. The boot calls it after the catalog loads.

import type { SwitchesRecord } from '../storage/schema';
import type { Catalog } from './catalog';
import { setModuleOn, setSubjectOn } from './switches';

/** The one focus of this release. A later release can set a new id and module. */
export const FOCUS = { id: 'happy-2026-11-30', moduleId: 'engels-happy' } as const;

/** Key in the switches record that holds the focus id that was applied. */
export const FOCUS_KEY = 'focusId';

export function hasFocusId(record: SwitchesRecord): boolean {
  const raw = record[FOCUS_KEY];
  return typeof raw === 'string' && raw.length > 0;
}

/**
 * Applies the focus once. A record that already holds a focus id comes back unchanged, and so does any record
 * when the focus module is not in the catalog (it tries again next boot). Otherwise every other module is off,
 * the focus module and its subject are on and the focus id is saved. Levels, weights, topics, skills and the
 * other subject switches stay as they are.
 */
export function applyFocus(record: SwitchesRecord, catalog: Catalog): SwitchesRecord {
  if (hasFocusId(record)) return record;
  const focus = catalog.getModule(FOCUS.moduleId);
  if (!focus) return record;
  let next = record;
  for (const bundle of catalog.modules()) {
    if (bundle.module.id === FOCUS.moduleId) continue;
    next = setModuleOn(next, bundle.module.id, false);
  }
  next = setModuleOn(next, FOCUS.moduleId, true);
  next = setSubjectOn(next, focus.module.subject, true);
  return { ...next, [FOCUS_KEY]: FOCUS.id };
}
