# Handoff, 2026-11-30, sheet-only rule waits for go live

## Task
Founder: "Qua zinnen gebruik alleen de zinnen van het blad, verzin geen nieuwe stof enkel lesstof. Make hard condition." Done on the branch, not live.

## State
* Live on main: 0.17.0 (PR #31, merged as a9f79bd): Engels H.A.P.P.Y, Les in focus, switch per lesson.
* Done, not live: 18f8847 on `claude/tender-volta-avcetr`. validate.py makes every topic of a folder with BRON.md use only BRON line sides, with prompts from `PROMPT_WRAPPERS`. engels-happy now 106 items, engels-runaway 141 (klok only 11:00, 11:15, 11:30, 11:45).
* Full check in Chromium: 14 e2e fails, 11 on the known list, 3 passed on rerun (timing). WebKit CI must confirm.
* Uncommitted: none after this note.

## Decisions
* 154: sheet modules use only the sheet's own text (hard validator rule).

## Next steps
1. Wait for the founder's yes to go live. On yes: PR from this branch to main (fill the PR template), `subscribe_pr_activity`, merge only on green WebKit CI, then a decision row (fetch main, next free number is 155).
2. Founder checks: `docs/modules/engels-happy/BRON.md` against the photo (still "NOT YET CHECKED"); on the iPad only H.A.P.P.Y is on and the per lesson switch works; teacher or parent content check (AC124); optional photo of the Beautiful People sheet (its BRON.md is an unchecked reconstruction).

## Watch out
* New sheet modules: use `/module` and `scripts/module_sheet.py`. The `s:` item kind is gone (decision 154).
* Merging to main deploys. Never merge without the founder's yes.
* WebKit cannot download in this sandbox (proxy 403); local e2e falls back to Chromium.

## Pointers
* `docs/modules/validate.py`, `docs/modules/README.md`, `.claude/skills/module/SKILL.md`, `scripts/module_sheet.py`
* `src/content/focus.ts`, `src/content/switches.ts` (`toggleModule`), `src/ui/parent/content-screen.ts`
