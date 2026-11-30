# Engels: H.A.P.P.Y: where the content comes from

Source: a photo of an English school sheet from the founder on 2026-11-30 (Jessie J "H.A.P.P.Y", song 5, lesson 2, "Words and phrases"). The sheet has two parts: Words to know and Phrases. No photo is kept in the repo.

The exact sheet text is in `BRON.md`, the single source for every sheet word, phrase and meaning here (decision 127). The operator checked it line by line against the founder's photo on 2026-11-30 and it matches.

Sheet text only (decision 153, founder 2026-11-30: only the sentences of the sheet, no new material): every option, distractor, typed answer, gap sentence, find-error sentence and lesson example in every topic is a line side of `BRON.md`, prompts are the fixed wrappers, and `validate.py` fails the module otherwise. Invented sentences and all situation questions were removed on 2026-11-30 (ids are never reused); a gap is a word left out of a sheet phrase and a find-error is a sheet phrase with one word misspelled.

| Source part | Topic | Skills | Question styles |
|---|---|---|---|
| Words to know (11 words) | `woorden` | `woord-betekenis`, `woord-engels`, `woord-spellen` | pick the meaning, pick the English word, type the word both ways, find the misspelled word |
| Phrases (6 sentences) | `zinnen` | `zin-betekenis`, `zin-engels`, `zin-afmaken` | pick the meaning, pick the English sentence, type or pick the missing word of a sheet phrase, find the wrong word (one with no mistake) |
| The whole sheet, as it is | `blad` (Precies van het blad) | `blad-woord-betekenis`, `blad-woord-engels`, `blad-woord-schrijven`, `blad-zin-betekenis`, `blad-zin-engels`, `blad-zin-schrijven` | pick the meaning, pick the English word or phrase, type it exactly as on the sheet |

Levels: M6 asks the meaning and the translation. E6 adds typing, gaps and spelling.

Numbers: `woorden` 26 items (M6 12, E6 14), `zinnen` 29 items (M6 13, E6 16), `blad` 51 items (34 choice at M6, 17 typed at E6). 106 in all.

Exams: Toets Words to know (11), Toets Phrases (8), Toets H.A.P.P.Y (16, words weigh double) and Toets: precies van het blad (17 questions, 17 minutes, only `blad`).

Typed answers accept a lower case or a capital first letter, with or without the end mark, and both the straight ' and the curly ’ apostrophe.

Overlap: Engels: Runaway and Beautiful People teach other words. Only the word bus comes back, inside bestelbus here.

The content still needs one check by a teacher or parent (AC124).
