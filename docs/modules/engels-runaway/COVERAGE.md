# Engels: Runaway: where the content comes from

Source: a photo of an English school sheet from the founder on 2026-11-15 (Blink Engels groep 5-6 niveau b, song "Runaway", song 4, lesson 2). The sheet has three parts: Words to know, Phrases and Zo zeg je hoe laat het is. No photo is kept in the repo.

The exact sheet text is in `BRON.md`, transcribed from the founder's photo of 2026-11-15 and the single source for every sheet word, phrase and meaning here (decision 127). On the sheet Excuse me. means Sorry.; the earlier longer meaning was made up and is fixed in the lesson, rw-zi-001 and the `blad` topic.

Sheet text only (decision 153, founder 2026-11-30: only the sentences of the sheet, no new material): every option, distractor, typed answer, gap sentence, find-error sentence and lesson example in every topic is a line side of `BRON.md`, prompts are the fixed wrappers, and `validate.py` fails the module otherwise. Invented sentences and all situation questions were removed on 2026-11-30 (ids are never reused); a gap is a word left out of a sheet phrase and a find-error is a sheet phrase with one word misspelled.

| Source part | Topic | Skills | Question styles |
|---|---|---|---|
| Words to know (12 words) | `woorden` | `woord-betekenis`, `woord-engels`, `woord-spellen` | pick the meaning, pick the English word, type the word both ways, find the misspelled word |
| Phrases (7 sentences) | `zinnen` | `zin-betekenis`, `zin-engels`, `zin-afmaken` | pick the meaning, pick the English sentence, type or pick the missing word of a sheet phrase, find the wrong word |
| Zo zeg je hoe laat het is (4 clock times) | `klok` | `klok-heel-uur`, `klok-half`, `klok-kwart` | the four sheet times to English and back (choice and typed), the missing word of a sheet time |
| The whole sheet, as it is | `blad` (Precies van het blad) | `blad-woord-betekenis`, `blad-woord-engels`, `blad-woord-schrijven`, `blad-zin-betekenis`, `blad-zin-engels`, `blad-zin-schrijven`, `blad-klok-engels`, `blad-klok-tijd`, `blad-klok-schrijven` | pick the meaning, pick the English word or phrase, type it exactly as on the sheet; clock times both ways and typed |

Levels: M6 asks the meaning, the translation and the four sheet clock times. E6 adds typing, gaps and spelling. The old clock questions with other times and the half past trap were removed: those times are not on the sheet.

Numbers: `woorden` 29 items (M6 12, E6 17), `zinnen` 19 (M6 10, E6 9), `klok` 24 (M6 12, E6 12), `blad` 69 (46 choice at M6, 23 typed at E6). 141 in all.

Exams: one per sheet part (Words to know 12, Phrases 8, Zo zeg je hoe laat het is 8), Toets Runaway (20 questions over all parts, words weigh double) and Toets: precies van het blad (23 questions, 23 minutes, only the `blad` topic).

Only sheet text, founder 2026-11-15 ("ja alleen het blad zelf, verzin er nooit iets bij!"): the topic `blad` and its exam Toets: precies van het blad use only what is on the sheet. Every question is a sheet word, phrase or clock time with its sheet meaning, in a short wrapper like "Wat betekent ...?". The answer options are only other words, meanings or times from the same sheet part. No new sentences, situations, names or invented distractors. The lesson is one page that lists the sheet. M6 has the choice questions both ways (46), E6 the typed ones (23). The clock part uses the sheet's four times: 11:00 eleven o'clock, 11:15 a quarter past eleven, 11:30 half past eleven, 11:45 a quarter to twelve.

Typed answers accept a lower case or a capital first letter, and both the straight ' and the curly ’ apostrophe (the iPad keyboard types the curly one).

Overlap: Engels: Beautiful People teaches other words. No other module teaches the clock in English.

The content still needs one check by a teacher or parent (AC124).
