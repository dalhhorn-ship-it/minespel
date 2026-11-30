# Learning modules

A module is a pack of lessons, practice questions and exams for one subject. The game loads modules. Parents can make their own modules in the same format.

Every folder here with a `module.json` is a built in module. The game loads them all by itself (`src/content/folder-modules.ts`), with no copy step and no code change. To make a new one from photos of a workbook or test, run `/module` (`.claude/skills/module/SKILL.md`).

| Folder | Module | Levels |
|---|---|---|
| `cito-taalverzorging/` | Taalverzorging (Cito en IEP stijl), groep 6 and 7 | M6, E6, M7, E7 |
| `taal-e6/` | Taal E6: lastige woorden, meervoud, ontleden, leestekens, werkwoorden | M6, E6 |
| `leestekens/` | Leestekens: punt, komma, dubbele punt, puntkomma en apostrof | M6, E6 |
| `kofschip/` | 't Kofschip: verleden tijd en voltooid deelwoord | M6, E6 |
| `engels-beautiful-people/` | Engels: woorden en zinnen uit het liedje Beautiful People | M6, E6 |
| `engels-runaway/` | Engels: reizen, op het station en hoe laat het is, uit het liedje Runaway | M6, E6 |
| `engels-happy/` | Engels: auto's en vrachtwagens, en zeggen hoe iets eruitziet, uit het liedje H.A.P.P.Y | M6, E6 |
| `engels-klok/` | Engels: hoe laat is het? Klok lezen in het Engels en waarom half anders werkt | M6, E6, M7 |

A folder may also hold a `COVERAGE.md` that says which source the content is based on. The validator and the game only read the `.json` files.

## Sheet modules: the sheet is the only source (decision 127)

For every module made from a school sheet, a workbook page or a test:

* `BRON.md` in the module folder holds a verbatim transcription of every word, phrase, meaning and example on the source: same spelling, same punctuation (also the curly ’), same Dutch meaning, in the source's own parts. Write it before any item. Each pair goes on its own line as `- English = Nederlands` (for a clock time `- 11:15 = a quarter past eleven`). No photos in the repo.
* The operator compares the transcription to the photo line by line itself (decision 155) before the module ships. A `BRON.md` that is not checked yet says so at the top, in bold.
* Every new module goes through a check loop (decision 155): a fresh `verifier` agent reviews every item as a strict teacher, the findings are fixed, a kind of problem the validator could catch becomes a `validate.py` rule, and a new fresh verifier runs, until a round finds nothing. Steps in `.claude/skills/module/SKILL.md`.
* Every sheet word, phrase and meaning in lessons and items is copied exactly from `BRON.md`. Never invent or "improve" a meaning, and never add a second meaning.
* **Hard rule (decision 154, founder 2026-11-30: only the sentences of the sheet, no new material, only lesson material).** In a folder with `BRON.md`, in every topic, every English or Dutch word, phrase or sentence a kid sees as content must be a line side of `BRON.md`. `validate.py` fails the module otherwise. Never invent a sentence, a situation, a name or a distractor.
  * Choice options and typed answers: a line side. A choice with a gap (`sentence` with `...`): the options are line sides or words that stand in a line side.
  * `sentence` with a gap `...`: allowed only when the gap filled with the right answer (every accepted answer, for typed) gives a line side. A `sentence` without a gap must be a line side itself.
  * Find the error: `words` joined, with the correction applied (as is when `answer` is -1), must be a line side. The misspelled word itself is fine.
  * "Het betekent: X" in a prompt: X is the Dutch side of the line the item shows.
  * No situation questions ("Je wilt weten ... Wat vraag je?"), no new example sentences, no clock times or numbers that are not on the sheet.
  * The prompt is one of the fixed wrappers in `PROMPT_WRAPPERS` in `validate.py`, with a quoted sheet text: `Wat betekent '...'?`, `Hoe zeg je '...' in het Engels?`, `Wat is het Nederlands van '...'?`, `Wat is het Engels van '...'?`, `Typ het Engels van '...'.`, `Typ het Nederlands van '...'.`, `Schrijf in het Engels, precies zoals op het blad: '...'`, `Schrijf in het Engels: '...'`, `Schrijf in het Nederlands: '...'`, `Welk woord past op de stippen?`, `Schrijf het woord dat ontbreekt.`, `Welk Engels woord is fout geschreven?`. The last three may end with ` Het betekent: ...`. Any other prompt text fails.
  * Explains and lesson prose are fixed wrappers too (decision 154). An `explain` is `Op het blad staat: <A> = <B>` (one `BRON.md` line, a full stop added only when the line has no end mark), optionally after a lead: `Het ontbrekende woord is <answer>.` (gap items), `Het goede woord is <correction>.` (find-error with a mistake) or `In deze zin staat geen fout.`, and a typed item may end with ` Let op elke letter.` The quoted line must be the line the item is about. A lesson `text`, `tip` or `scenario` is one of the fixed sentences in `LESSON_WRAPPERS` in `validate.py` (for example `Op het blad staat: <A> = <B>` or `Dek het Nederlands af en zeg wat het Engels betekent. Dan andersom.`). No other text field is allowed on a lesson page. Only the `title` is free. Lesson examples (`good`, and `bad` when present) are sheet text, so a sheet lesson has no `bad` example. A rule or a hint that is not on the sheet has no place here.
  * Exactness rules (review round, decision 154): apostrophes match `BRON.md` exactly (a straight ' is not a curly ’; only typed answers may use either); when a quoted sheet text already ends in . ? or !, the wrapper adds no mark after the closing quote (`Wat betekent 'Where is it?'`, never `'?'?`); lesson examples keep the `BRON.md` order `A = B` (only the `Nu andersom.` page may show Nederlands = Engels); in a find-error item the wrong word must be no real word (not a `BRON.md` word and not in `CONFUSABLE_WORDS` in `validate.py`), the correction is the `BRON.md` word at that place without an end mark; a gap is written `... .` never `....`.
  * The only loose matching is the straight or curly apostrophe, the end mark and a capital first letter. The app's `validate.ts` does not have this rule, because `BRON.md` is not part of a module bundle.
* The topic `blad` (Precies van het blad) and its exam "Toets: precies van het blad" are the plain form of the same rule: one question per sheet line, both ways and typed.
* Practice topics make the sheet sentences harder (a gap, a misspelled word, typed), never longer or newer. A word on the sheet is practised inside the sheet phrase that holds it, not in a sentence of our own.

## Making a sheet module with the script (decision 151)

`python3 scripts/module_sheet.py docs/modules/<id>` builds the whole module from `BRON.md` and an optional `OEFEN.txt`. It writes `module.json`, `blad.json`, one topic file per `## ` part of `BRON.md`, and `ids.json`, then runs `validate.py`. Never edit those files by hand: change `BRON.md` or `OEFEN.txt` and run it again. A second run gives identical files.

What it makes by itself:

* The generator only writes sheet text and the fixed wrappers, so its items already pass the rule (decision 153). A hand written line that is not sheet text stops the run with its `OEFEN.txt:<line>`.
* `blad`: choice both ways at the first level (wrong options from the same part), typed English at the last level with every accepted variant (capital or not, straight or curly apostrophe, with or without end mark), one lesson page that lists the sheet.
* One topic per part: choice both ways at the first level, typed English and typed Dutch at the last level, plus the `OEFEN.txt` items. One lesson page with every pair as an example.
* Exams: one per part, one over all parts (when there are 2 or more), and "Toets: precies van het blad" (one question per sheet line, one minute each, pass 70).
* `ids.json`: the lock file. Every item gets its number once (`hp-wo-001`) and keeps it when lines are added or reordered. If a line that shipped is removed or its first field is edited, the script stops and lists the ids. Put the line back, or run with `--drop` to retire them on purpose (the number is never reused). A folder with a `module.json` but no `ids.json` is refused unless `--force`.

### OEFEN.txt

Plain text, one thing per line. Blank lines and lines starting with `//` are ignored. Fields are split by ` | ` and options by ` / `.

```
@title Engels: H.A.P.P.Y          header, top of the file: @id @title @subject @prefix @levels @description @groups @sheet
@subject engels                   (@id defaults to the folder name, @levels to "M6 E6", @groups to "5 6", @sheet to the title)
@prefix hp                        the same keys can be passed as flags: --title "..." --prefix hp

# Words to know = woorden | Words to know | wo | woord      a part: BRON.md heading = topic id | title | id prefix | skill name
tip: Zeg de woorden hardop. Dat helpt.  optional lesson tip; also text: and title:. Tip and text must be a fixed sentence from LESSON_WRAPPERS in validate.py
g: It’s a big, blue ... . | Het is een grote, blauwe vrachtwagen. | truck / van / roof
t E6: There’s a ... on the side. | Er staat een logo op de zijkant. | logo
f: *Wear* is it from? | Where | Waar komt het vandaan?
f: Where is it from?
```

* The part line after `#` is only needed for the heading. `# Phrases` alone gives topic `phrases`, the heading as title, a 3 letter id prefix and the topic id as skill name.
* `g`: gap sentence (`...` marks the gap), the Dutch meaning of the whole sentence, then the right answer first and 1 to 3 wrong ones. The sentence must be a sheet sentence with one word left out, the meaning must be its sheet meaning, and the wrong ones must be words from the sheet (decision 153). The prompt gets `Het betekent: ...` (decision 102). An optional 4th field replaces the explanation.
* `t`: the same, but typed. Several accepted answers split by ` / `. Variants (capital, apostrophe) are added by the script.
* There is no situation kind (`s`) any more: a situation is invented text (decision 153). The script rejects an `s:` line.
* `f`: find the error. A sheet sentence with one word misspelled between stars (`*Wear*`, punctuation stays outside or inside as in the sentence), then the right spelling, then an optional Dutch meaning (the sheet meaning). No stars and no more fields means a sentence without a mistake (the kid taps "Geen fout").
* Add a level after the letter (`t E6:`) to override the default: `g` at the first level, `t` and `f` at the last level.
* An answer that is also a sheet word gets "Op het blad staat: ..." in its explanation by itself.
* A bad line stops the script with `OEFEN.txt:<line>: ...`.

A part needs at least 6 items per level (a validator rule). The generator gives that for parts of 3 or more pairs; for fewer, add `g`, `t` and `f` lines on sheet sentences.

## Folder layout

```
docs/modules/<module-id>/
  module.json        about the module, its topics and its exams
  <topic-id>.json    one file per topic: the lesson plus the questions
  BRON.md            sheet modules only: the verbatim sheet text (decision 127)
  OEFEN.txt          sheet modules made with scripts/module_sheet.py: the hand written items
  ids.json           the id lock file written by the script
  COVERAGE.md        optional: which source parts map to which topics
```

Check a module with:

```
python3 docs/modules/validate.py docs/modules/<module-id>
```

## module.json

```json
{
  "id": "cito-taalverzorging",
  "title": "Taalverzorging",
  "subject": "taal",
  "version": 1,
  "language": "nl",
  "levels": ["M6", "E6", "M7", "E7"],
  "topics": ["komma", "apostrof"],
  "exams": [
    {
      "id": "examen-m6",
      "title": "Oefenexamen M6",
      "levels": ["M6"],
      "questionCount": 30,
      "timeLimitMinutes": 30,
      "passPercent": 70,
      "mix": { "komma": 2, "apostrof": 1 }
    }
  ]
}
```

* `levels`: the levels this module uses, easiest first. Cito and IEP style levels are used here: M6 (midden groep 6), E6 (eind groep 6), M7, E7.
* `topics`: topic file names without `.json`, in teaching order.
* `generator`: optional, for example `"rekenen-basis"`. Only built in code modules use it. Such a module has no topic files, and its items come from code. `validate.py` is for folder modules and does not check these.
* `exams`: fixed blueprints. An exam picks `questionCount` questions from the listed `levels`. `mix` gives each topic a weight, so a topic with weight 2 gets twice as many questions as one with weight 1. `timeLimitMinutes` may be `null` for no time limit.

## Topic file

```json
{
  "id": "komma",
  "title": "De komma",
  "groups": [6, 7],
  "lesson": {
    "pages": [
      {
        "title": "Komma bij een opsomming",
        "text": "Noem je een rijtje dingen op? Zet dan een komma tussen de dingen. Voor het laatste ding staat 'en' of 'of'. Daar komt geen komma.",
        "examples": [
          { "good": "Ik zag een T-rex, een raptor en een stegosaurus.", "bad": "Ik zag een T-rex, een raptor, en een stegosaurus." }
        ],
        "tip": "Tel de dingen. Tussen elk paar komt een komma, behalve bij 'en'."
      }
    ]
  },
  "items": []
}
```

* `groups`: the school years (groep) the topic is for.
* `lesson.pages`: short pages the kid reads one by one. Each page has a `title`, a `text`, one or more `examples` (`good` is required, `bad` and `why` are optional) and an optional `tip`.
* `lesson.pages[].skill`: optional. It names the skill (the same text as the item `skill`) that the page teaches. The teach moment shows the page whose `skill` matches the item, else the first page. When present it must not be empty.

### Module bundle

In the app, a module is one object, also used as the export file:

```json
{
  "app": "Dino Blokwereld",
  "kind": "module",
  "formatVersion": 1,
  "createdAt": "2026-10-17T10:00:00.000Z",
  "module": { "id": "...", "title": "...", "subject": "taal", "version": 1, "language": "nl", "levels": ["M6"], "topics": ["komma"], "exams": [] },
  "topics": [ { "id": "komma", "title": "...", "groups": [6], "lesson": { "pages": [] }, "items": [] } ]
}
```

`module` is the `module.json` content. `topics` holds every topic file, in `module.topics` order. The built in Taal module is built from exactly the folder `docs/modules/cito-taalverzorging/`.

## Items (questions)

Every item has these fields:

| Field | Meaning |
|---|---|
| `id` | Unique within the module, for example `komma-012`. Never reuse or renumber an id: progress is saved by id. |
| `type` | `choice`, `find-error`, `type` or `punctuate` (see below). |
| `level` | One of the module `levels`. |
| `skill` | A short name for the exact rule practised, for example `opsomming`. Parents can switch skills on and off. |
| `prompt` | The question, in Dutch. |
| `explain` | Kid friendly feedback shown after the answer: the right answer and the rule, in one or two short sentences. |

### `choice`: pick the right answer

```json
{ "id": "ww-tt-001", "type": "choice", "level": "M6", "skill": "hij-t",
  "prompt": "Welk woord moet op de stippen?",
  "sentence": "De dino ... over het hek.",
  "options": ["springd", "springt", "sprindt", "spring"],
  "answer": 1,
  "explain": "Hij springt: stam (spring) plus t." }
```

`sentence` is optional. `answer` is the index in `options`, starting at 0. Use 2 to 4 options.

### `find-error`: tap the word that is spelled wrong

```json
{ "id": "spel-004", "type": "find-error", "level": "E6", "skill": "ei-ij",
  "prompt": "Welk woord is fout geschreven?",
  "words": ["De", "dino", "legt", "een", "groot", "ij", "in", "het", "nest."],
  "answer": 5,
  "correction": "ei",
  "explain": "Een ei schrijf je met ei. Het is een ei uit de lijst met ei-woorden." }
```

`words` is the sentence split on spaces, with punctuation stuck to its word. `answer` is the index of the wrong word, or `-1` when there is no mistake (the kid then taps "Geen fout"). `correction` is the right spelling of the wrong word, or `null` when `answer` is `-1`. At most one wrong word per sentence.

### `type`: type the answer

```json
{ "id": "ww-vt-010", "type": "type", "level": "M7", "skill": "verleden-kofschip",
  "prompt": "Schrijf het werkwoord in de verleden tijd.",
  "sentence": "Gisteren (fietsen) ik naar de dinoschool.",
  "answer": ["fietste"],
  "explain": "Fietsen: de s zit in 't kofschip, dus te. Ik fietste." }
```

`answer` lists every accepted answer. The check ignores spaces at the start and end, and is case sensitive (capital letters matter in spelling).

### `punctuate`: tap where the mark goes

```json
{ "id": "komma-003", "type": "punctuate", "level": "M6", "skill": "opsomming",
  "prompt": "Tik waar een komma moet.",
  "mark": ",",
  "words": ["Ik", "zag", "een", "raptor", "een", "T-rex", "en", "een", "ei."],
  "answer": [3],
  "explain": "Tussen raptor en een T-rex komt een komma. Voor 'en' niet." }
```

Gap `i` is the space right after `words[i]`. `answer` lists every gap that needs the mark, and may be empty when no mark is needed. The kid must tap all the right gaps and no wrong ones. `mark` is `,` for this module. Other marks may be added later.

## What `validate.py` checks

Besides the fields and types above, it fails on:

* two equal options in a `choice` item;
* two items in the module with the same `prompt` and the same sentence (`sentence`, else `words`, else `options`), also across topics;
* a `type` item without an accepted answer;
* a sentence over 15 words at M6 or E6, or over 20 words at M7 or E7;
* an empty lesson page `skill`;
* a `blad` topic without `BRON.md`;
* in a folder with `BRON.md`, in every topic: an option, typed answer, gap sentence, find-error sentence, "Het betekent" meaning or lesson example that is not a line side of `BRON.md`, a distractor off the sheet, or a prompt, explain, lesson text, tip or scenario that is not one of the fixed wrappers (decisions 127, 153 and 154, see "Sheet modules");
* too few items per level, an exam that asks for more items than exist, duplicate ids.

## Rules for writing content

* Write original sentences. Copy the style and the skills of Cito and IEP tests, never their actual questions. Exception: a sheet module (a folder with `BRON.md`) uses only the sheet's own text, no original sentences (decision 153).
* Dinos, blocks, nature, school and family make good sentences. Nothing scary, nothing violent, no real people's names other than common first names.
* Follow the official Dutch spelling (Groene Boekje, woordenlijst.org).
* Keep sentences short: at most 15 words at M6 and E6, 20 at M7 and E7. The validator counts the `sentence`, the `words`, or each option when the options are the sentences.
* Every `explain` names the rule, not only the answer.
* E2E and unit tests never depend on which modules exist. Pick subjects and topics by role, or switch every other subject off, so a new module cannot break them.
