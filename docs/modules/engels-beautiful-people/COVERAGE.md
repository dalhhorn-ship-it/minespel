# Engels: Beautiful People: where the content comes from

Source: a photo of an English school sheet from the founder on 2026-10-24 (song "Beautiful People", song 3, lesson 2). The sheet has three parts: Words to know, Phrases and Zo moedig je iemand aan. No photo is kept in the repo.

The sheet text is in `BRON.md` (decision 127). It is rebuilt from the lessons and NOT YET CHECKED against the sheet: the founder still has to send a photo. The `blad` topic is made from it.

Sheet text only (decision 153, founder 2026-11-30: only the sentences of the sheet, no new material): every option, distractor, typed answer, gap sentence, find-error sentence and lesson example in every topic is a line side of `BRON.md`, prompts are the fixed wrappers, and `validate.py` fails the module otherwise. Invented sentences and all situation questions were removed on 2026-11-30 (ids are never reused); a gap is a word left out of a sheet phrase and a find-error is a sheet phrase with one word misspelled. Note: BRON.md is still a reconstruction, so the rule is checked against an unconfirmed list.

| Source part | Topic | Skills | Question styles |
|---|---|---|---|
| Words to know (9 words) | `woorden` | `woord-betekenis`, `woord-engels`, `woord-spellen` | pick the meaning, pick the English word, type the word both ways, find the misspelled word |
| Phrases (4 sentences) | `zinnen` | `zin-betekenis`, `zin-engels`, `zin-afmaken` | pick the meaning, pick the English sentence, pick or type the missing word of a sheet phrase, find the wrong word |
| Zo moedig je iemand aan (5 sentences) | `aanmoedigen` | `aanmoedigen-betekenis`, `aanmoedigen-engels` | pick the meaning, pick the English sentence, type the English sentence, pick or type the missing word, find the wrong word |
| The whole sheet, as it is | `blad` (Precies van het blad) | `blad-woord-betekenis`, `blad-woord-engels`, `blad-woord-schrijven`, `blad-zin-betekenis`, `blad-zin-engels`, `blad-zin-schrijven`, `blad-aanmoedigen-betekenis`, `blad-aanmoedigen-engels`, `blad-aanmoedigen-schrijven` | pick the meaning, pick the English word or sentence, type it exactly as on the sheet |

Levels: M6 asks the meaning and the translation, E6 adds typing, gaps and spelling.

Numbers: `woorden` 23 items (M6 11, E6 12), `zinnen` 19 (M6 8, E6 11), `aanmoedigen` 20 (M6 8, E6 12). 62 in all, plus the parked `blad` topic (54, it already passes the rule).

Exams: one per sheet part (Words to know 12, Phrases 8, Zo moedig je iemand aan 8), Toets Beautiful People (20 questions over all parts, words weigh double like on the sheet) and Toets: precies van het blad (18 questions, 18 minutes, only the `blad` topic).

Only sheet text, founder 2026-11-15 ("ja alleen het blad zelf, verzin er nooit iets bij!"): the topic `blad` and its exam Toets: precies van het blad use only what is on the sheet. Every question is a sheet word or sentence with its sheet meaning, in a short wrapper like "Wat betekent ...?". The answer options are only other words or meanings from the same sheet part. No new sentences, situations, names or invented distractors. The lesson is one page that lists the sheet. M6 has the choice questions both ways (36), E6 the typed ones (18).

Typed answers accept a lower case or a capital first letter.

Overlap: no other module teaches English yet.

The content still needs one check by a teacher or parent (AC124).

**Hidden for now (founder, 2026-11-15):** the `blad` topic and its exam are parked in `blad.json.wacht-op-foto` and left out of `module.json`, because BRON.md is not yet checked against the sheet (decision 127). To bring them back: fix BRON.md from the photo, rerun the generator, rename the file to `blad.json`, and add the topic and the exam to `module.json` again.
