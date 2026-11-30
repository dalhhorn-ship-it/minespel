// AC363: the v26 build has version 0.17.0 and a kid readable 0.17.0 changelog entry.
// AC362 (strings): the new text holds no banned word of src/core/kid-words.ts.
import { describe, expect, it } from 'vitest';
import { findBannedWords } from '../../src/core/kid-words';
import { FOCUS } from '../../src/content/focus';

interface Fs {
  readFileSync(p: string, enc: string): string;
}
const fs = (globalThis as unknown as { process: { getBuiltinModule(n: string): unknown } }).process.getBuiltinModule('node:fs') as Fs;

const entry = (): string => {
  const log = fs.readFileSync('CHANGELOG.md', 'utf8');
  const start = log.indexOf('## 0.17.0');
  const end = log.indexOf('## 0.16.0');
  expect(start).toBeGreaterThan(-1);
  expect(start).toBeLessThan(end);
  expect(log).not.toContain('## Unreleased\n\n* ');
  return log.slice(start, end);
};

describe('v26 release', () => {
  it('AC363: package.json has version 0.17.0', () => {
    const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8')) as { version: string };
    expect(pkg.version).toBe('0.17.0');
  });

  it('AC363: CHANGELOG says the pauze practises the H.A.P.P.Y song words and a parent can switch other lessons on again', () => {
    const text = entry();
    expect(text).toMatch(/H\.A\.P\.P\.Y/);
    expect(text).toMatch(/pauze/i);
    expect(text).toMatch(/switch any other lesson on again/i);
    expect(text).not.toMatch(/ [-–—] /);
  });

  it('AC362: the CHANGELOG entry has no banned word', () => {
    expect(findBannedWords(entry())).toEqual([]);
  });

  it('AC353: the focus is the H.A.P.P.Y module with id happy-2026-11-30', () => {
    expect(FOCUS).toEqual({ id: 'happy-2026-11-30', moduleId: 'engels-happy' });
  });
});
