# Handoff, 2026-11-30, sheet-only rule waits for go live

## Task
Founder: "Qua zinnen gebruik alleen de zinnen van het blad, verzin geen nieuwe stof enkel lesstof. Make hard condition." Done on the branch, not live.

## State
* Live on main: 0.17.0 (PR #31, merged as a9f79bd): Engels H.A.P.P.Y, Les in focus, switch per lesson.
* Done, not live: 18f8847 to c7acd97 on `claude/tender-volta-avcetr`. validate.py makes every topic of a folder with BRON.md use only BRON line sides, with prompts from `PROMPT_WRAPPERS`. engels-happy now 106 items, engels-runaway 141 (klok only 11:00, 11:15, 11:30, 11:45).
* Full check in Chromium: 14 e2e fails, 11 on the known list, 3 passed on rerun (timing). WebKit CI must confirm.
* Uncommitted: none after this note.

## Decisions
* 154: sheet modules use only the sheet's own text (hard validator rule).
* 155: the rule also covers explains, lesson prose, apostrophes, end marks, find-error words. The founder wants the operator to check its own work.

## Next steps
1. Wait for the founder's yes to go live. On yes: PR from this branch to main (fill the PR template), `subscribe_pr_activity`, merge only on green WebKit CI, then a decision row (fetch main, next free number is 156).
2. Done by the operator (decision 155): BRON.md of engels-happy matches the photo; focus e2e 12 of 12 in Chromium; three teacher style reviews, all findings fixed up to c7acd97. Only open: a photo of the Beautiful People sheet (its BRON.md is unchecked) and iPad hardware checks.

## Watch out
* New sheet modules: use `/module` and `scripts/module_sheet.py`. The `s:` item kind is gone (decision 154).
* Merging to main deploys. Never merge without the founder's yes.
* WebKit cannot download in this sandbox (proxy 403); local e2e falls back to Chromium.

## Pointers
* `docs/modules/validate.py`, `docs/modules/README.md`, `.claude/skills/module/SKILL.md`, `scripts/module_sheet.py`
* `src/content/focus.ts`, `src/content/switches.ts` (`toggleModule`), `src/ui/parent/content-screen.ts`
