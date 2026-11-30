#!/usr/bin/env python3
"""Unit tests for scripts/module_sheet.py. Run from the repo root:
  python3 -m unittest scripts/test_module_sheet.py
  python3 scripts/test_module_sheet.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(HERE))
import module_sheet as ms  # noqa: E402

FIXTURE = HERE / "fixtures" / "sheet"
VALIDATOR = HERE.parent / "docs" / "modules" / "validate.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.dir = self.tmp / "tb"
        shutil.copytree(FIXTURE, self.dir)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_gen(self, **kw):
        return ms.generate(self.dir, **kw)

    def load(self, name):
        return json.loads((self.dir / f"{name}.json").read_text(encoding="utf-8"))


class ParseTest(Base):
    def test_parse_bron_parts_and_pairs(self):
        parts = ms.read_bron(self.dir / "BRON.md")
        self.assertEqual([h for h, _ in parts], ["Dieren", "Zinnen"])
        self.assertEqual(parts[0][1][0], ("cat", "kat"))
        self.assertEqual(len(parts[1][1]), 6)

    def test_parse_oefen_header_and_items(self):
        header, parts = ms.parse_oefen(self.dir / "OEFEN.txt", ["Dieren", "Zinnen"])
        self.assertEqual(header["prefix"], "tb")
        self.assertEqual(parts[0]["topic"], "dieren")
        self.assertEqual(parts[0]["skill"], "dier")
        self.assertEqual(parts[1]["skill"], "zinnen")
        self.assertEqual([i["kind"] for i in parts[0]["items"]], ["g", "t", "f", "f"])
        self.assertEqual(parts[0]["lesson"]["tip"], "Zeg de woorden hardop. Dat helpt.")

    def test_variants_cover_capital_apostrophe_and_end_mark(self):
        v = ms.variants("It’s a cat.")
        for want in ("It’s a cat.", "It’s a cat", "it’s a cat.", "It's a cat.", "it's a cat"):
            self.assertIn(want, v)
        self.assertEqual(v[:4], ["It’s a cat.", "It’s a cat", "it’s a cat.", "it’s a cat"])


class BuildTest(Base):
    def test_blad_both_ways_and_typed_variants(self):
        self.run_gen()
        blad = self.load("blad")
        pairs = sum(len(p) for _, p in ms.read_bron(self.dir / "BRON.md"))
        kinds = {}
        for it in blad["items"]:
            kinds.setdefault(it["type"], []).append(it)
        self.assertEqual(len(kinds["choice"]), 2 * pairs)
        self.assertEqual(len(kinds["type"]), pairs)
        self.assertEqual({i["level"] for i in kinds["choice"]}, {"M6"})
        self.assertEqual({i["level"] for i in kinds["type"]}, {"E6"})
        self.assertEqual(len(blad["lesson"]["pages"]), 1)
        self.assertEqual(len(blad["lesson"]["pages"][0]["examples"]), pairs)
        typed = next(i for i in kinds["type"] if "Het is een kat." in i["prompt"])
        self.assertIn("it's a cat", typed["answer"])
        self.assertIn("It’s a cat.", typed["answer"])
        for it in kinds["choice"]:  # distractors are never the right text twice
            self.assertEqual(len(set(it["options"])), len(it["options"]))

    def test_module_exams(self):
        files, _, _ = self.run_gen()
        exams = {e["id"]: e for e in files["module"]["exams"]}
        self.assertEqual(set(exams), {"toets-tb-dieren", "toets-tb-zinnen", "toets-tb-alles", "toets-tb-blad"})
        blad = exams["toets-tb-blad"]
        self.assertEqual((blad["questionCount"], blad["timeLimitMinutes"], blad["passPercent"]), (12, 12, 70))
        self.assertEqual(blad["mix"], {"blad": 1})
        self.assertEqual(files["module"]["topics"], ["dieren", "zinnen", "blad"])

    def test_oefen_items(self):
        self.run_gen()
        items = {i["skill"]: i for i in self.load("dieren")["items"] if i["skill"].startswith("dier-")}
        gap = items["dier-invullen"]
        self.assertTrue(gap["prompt"].endswith("Het betekent: Het is een kat."))
        errs = [i for i in self.load("dieren")["items"] if i["type"] == "find-error"]
        wrong = next(i for i in errs if i["answer"] >= 0)
        self.assertEqual(wrong["words"][wrong["answer"]], "hors")
        self.assertEqual(wrong["correction"], "horse")
        self.assertEqual(wrong["prompt"], "Welk Engels woord is fout geschreven? Het betekent: paard")
        self.assertTrue(any(i["answer"] == -1 and i["correction"] is None for i in errs))
        gap = next(i for i in self.load("zinnen")["items"] if i["skill"] == "zinnen-invullen")
        self.assertEqual(gap["options"][gap["answer"]], "morning")
        self.assertTrue(gap["prompt"].startswith("Welk woord past op de stippen?"))

    def test_validator_says_ok(self):
        self.run_gen()
        r = subprocess.run([sys.executable, str(VALIDATOR), str(self.dir)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK:", r.stdout)


class ValidatorRuleTest(Base):
    """validate.py: the sheet rule for every topic of a folder with BRON.md (decision 153)."""

    def setUp(self):
        super().setUp()
        self.run_gen()
        self.files = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in self.dir.glob("*.json") if p.stem != "ids"}

    def save(self, topic):
        (self.dir / f"{topic}.json").write_text(json.dumps(self.files[topic]), encoding="utf-8")

    def validate(self):
        r = subprocess.run([sys.executable, str(VALIDATOR), str(self.dir)], capture_output=True, text=True)
        return r.returncode, r.stdout

    def add(self, topic, item):
        base = {"id": f"x-{len(self.files[topic]['items'])}", "level": "M6", "skill": "s", "explain": "Op het blad staat: Good morning! = Goedemorgen!"}
        self.files[topic]["items"].append({**base, **item})
        self.save(topic)

    def assert_rejected(self, topic, item, expect):
        self.add(topic, item)
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn(expect, out)
        self.assertIn(f"{topic}.json item x-", out)

    def test_generated_module_passes(self):
        self.assertEqual(self.validate()[0], 0)

    def test_invented_option_in_a_normal_topic(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Wat betekent 'cat'?",
                                        "options": ["kat", "Wie is het?"], "answer": 0}, "'Wie is het?' is not a line side")

    def test_invented_prompt(self):
        self.assert_rejected("zinnen", {"type": "choice", "prompt": "Je wilt weten waar het vandaan komt. Wat vraag je?",
                                        "options": ["Goedemorgen!", "Tot straks."], "answer": 0}, "not one of the fixed wrappers")

    def test_prompt_quote_not_on_sheet(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Wat betekent 'unicorn'?",
                                        "options": ["kat", "hond"], "answer": 0}, "'unicorn' is not a line side")

    def test_gap_sentence_must_fill_to_a_sheet_line(self):
        self.assert_rejected("zinnen", {"type": "choice", "prompt": "Welk woord past op de stippen?",
                                        "sentence": "Good ... to you!", "options": ["morning", "later"], "answer": 0}, "is not a line side")

    def test_gap_sentence_on_the_sheet_is_fine(self):
        self.add("zinnen", {"type": "choice", "prompt": "Welk woord past op de stippen?",
                            "sentence": "Good ... !", "options": ["morning", "later"], "answer": 0,
                            "explain": "Het ontbrekende woord is morning. Op het blad staat: Good morning! = Goedemorgen!"})
        code, out = self.validate()
        self.assertEqual(code, 0, out)

    def test_meaning_must_be_the_sheet_meaning(self):
        self.assert_rejected("zinnen", {"type": "choice", "prompt": "Welk woord past op de stippen? Het betekent: Tot straks.",
                                        "sentence": "Good ... !", "options": ["morning", "later"], "answer": 0}, "is not the sheet meaning")

    def test_find_error_must_join_to_a_sheet_line_after_the_correction(self):
        self.assert_rejected("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                                        "words": ["Good", "mornin"], "answer": 1, "correction": "evening"}, "is not a line side")
        self.files["zinnen"]["items"].pop()
        self.add("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                            "words": ["Good", "mornin!"], "answer": 1, "correction": "morning",
                            "explain": "Het goede woord is morning. Op het blad staat: Good morning! = Goedemorgen!"})
        self.assertEqual(self.validate()[0], 0)

    def test_typed_answer_must_be_a_line_side(self):
        self.assert_rejected("dieren", {"type": "type", "prompt": "Typ het Engels van 'kat'.", "answer": ["cat", "kitten"]},
                             "'kitten' is not a line side")

    def test_lesson_example_must_be_sheet_text(self):
        self.files["dieren"]["lesson"]["pages"][0]["examples"].append({"good": "The cat sits on the roof."})
        self.save("dieren")
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn("dieren.json lesson page 0", out)
        self.assertIn("The cat sits on the roof.", out)

    def test_wrapper_list_is_explicit(self):
        v = ms.load_validator()
        self.assertIn("Wat betekent '{X}'?", v.PROMPT_WRAPPERS)
        self.assertIn("Welk Engels woord is fout geschreven?", v.PROMPT_WRAPPERS)

    # Review round rules: exact apostrophes, no doubled end marks, lesson order, visible errors.
    def test_straight_apostrophe_must_match_the_sheet(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Wat is het Engels van 'Het is een kat.'",
                                        "options": ["It's a cat.", "dog"], "answer": 0}, "is not a line side")

    def test_straight_apostrophe_in_a_prompt_quote_is_rejected(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Wat betekent 'It's a cat.'",
                                        "options": ["Het is een kat.", "hond"], "answer": 0}, "is not a line side")

    def test_typed_answer_may_use_either_apostrophe(self):
        self.add("dieren", {"type": "type", "prompt": "Schrijf in het Engels: 'Het is een kat.'",
                            "answer": ["It’s a cat.", "It's a cat."],
                            "explain": "Op het blad staat: It’s a cat. = Het is een kat. Let op elke letter."})
        self.assertEqual(self.validate()[0], 0, self.validate()[1])

    def test_doubled_end_mark_after_the_quote_is_rejected(self):
        self.assert_rejected("zinnen", {"type": "choice", "prompt": "Wat betekent 'Where is it?'?",
                                        "options": ["Waar is het?", "Wat is dat?"], "answer": 0,
                                        "explain": "Op het blad staat: Where is it? = Waar is het?"}, "doubled end mark")

    def test_wrapper_without_its_mark_is_fine_when_the_quote_has_one(self):
        self.add("zinnen", {"type": "choice", "prompt": "Wat betekent 'Where is it?'",
                            "options": ["Waar is het?", "Wat is dat?"], "answer": 0,
                            "explain": "Op het blad staat: Where is it? = Waar is het?"})
        self.assertEqual(self.validate()[0], 0, self.validate()[1])

    def test_wrapper_without_its_mark_is_refused_when_the_quote_has_none(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Wat betekent 'cat'",
                                        "options": ["kat", "hond"], "answer": 0}, "not one of the fixed wrappers")

    def test_generator_does_not_double_the_end_mark(self):
        self.assertEqual(ms.wrap_prompt("Wat betekent '{a}'?", a="Where is it?"), "Wat betekent 'Where is it?'")
        self.assertEqual(ms.wrap_prompt("Wat betekent '{a}'?", a="cat"), "Wat betekent 'cat'?")
        prompts = [i["prompt"] for i in self.files["zinnen"]["items"]]
        self.assertIn("Wat is het Nederlands van 'Where is it?'", prompts)
        self.assertFalse([p for p in prompts if "?'?" in p or ".'." in p or ".'?" in p])

    def test_lesson_example_must_keep_the_sheet_order(self):
        self.files["dieren"]["lesson"]["pages"][0]["examples"].append({"good": "kat = cat"})
        self.save("dieren")
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn("in BRON.md order", out)

    def test_find_error_wrong_word_must_not_be_a_real_word(self):
        self.assert_rejected("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                                        "words": ["Wear", "is", "it?"], "answer": 0, "correction": "Where",
                                        "explain": "Het goede woord is Where. Op het blad staat: Where is it? = Waar is het?"},
                             "real English word")

    def test_find_error_wrong_word_must_not_be_a_sheet_word(self):
        self.assert_rejected("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                                        "words": ["Thank", "is", "that?"], "answer": 0, "correction": "What",
                                        "explain": "Het goede woord is What. Op het blad staat: What is that? = Wat is dat?"},
                             "is a word of BRON.md")

    def test_find_error_non_word_is_fine(self):
        self.add("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                            "words": ["Wher", "is", "it?"], "answer": 0, "correction": "Where",
                            "explain": "Het goede woord is Where. Op het blad staat: Where is it? = Waar is het?"})
        self.assertEqual(self.validate()[0], 0, self.validate()[1])

    def test_find_error_correction_has_no_end_mark(self):
        self.assert_rejected("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                                        "words": ["What", "is", "thta?"], "answer": 2, "correction": "that?",
                                        "explain": "Het goede woord is that. Op het blad staat: What is that? = Wat is dat?"},
                             "carries an end mark")

    def test_find_error_correction_must_be_the_sheet_word_at_that_place(self):
        self.assert_rejected("zinnen", {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?",
                                        "words": ["Where", "is", "wht", "it?"], "answer": 2, "correction": "the",
                                        "explain": "Het goede woord is the. Op het blad staat: Where is it? = Waar is het?"},
                             "is not a line side")

    def test_confusable_list_is_explicit(self):
        v = ms.load_validator()
        for w in ("your", "you're", "wear", "where", "posh", "its", "it's", "plat", "spel", "leafs", "goin"):
            self.assertIn(w, v.CONFUSABLE_WORDS)

    def test_four_dots_are_refused(self):
        self.assert_rejected("dieren", {"type": "choice", "prompt": "Welk woord past op de stippen?",
                                        "sentence": "It’s a ....", "options": ["cat", "dog"], "answer": 0,
                                        "explain": "Het ontbrekende woord is cat. Op het blad staat: It’s a cat. = Het is een kat."},
                             "four dots")

    # Decision 154: explains and lesson prose are fixed wrappers around sheet text.
    def explain_item(self, explain, **kw):
        item = {"type": "choice", "prompt": "Wat betekent 'cat'?", "options": ["kat", "hond"], "answer": 0, "explain": explain}
        item.update(kw)
        return item

    def test_explain_fixed_wrapper_passes(self):
        self.add("dieren", self.explain_item("Op het blad staat: cat = kat."))
        self.assertEqual(self.validate()[0], 0)

    def test_explain_invented_text_is_rejected(self):
        self.assert_rejected("dieren", self.explain_item("Wear betekent iets anders: kleren dragen."), "must say 'Op het blad staat")

    def test_explain_invented_text_next_to_a_sheet_line_is_rejected(self):
        self.assert_rejected("dieren", self.explain_item("Op het blad staat: cat = kat. Een cat is een huisdier."), "not a BRON.md line")

    def test_explain_line_not_on_sheet_is_rejected(self):
        self.assert_rejected("dieren", self.explain_item("Op het blad staat: cat = poes."), "not a BRON.md line")

    def test_explain_must_be_about_this_item(self):
        self.assert_rejected("dieren", self.explain_item("Op het blad staat: dog = hond."), "not the line this item is about")

    def test_explain_doubled_end_mark_is_rejected(self):
        self.assert_rejected("zinnen", self.explain_item("Op het blad staat: Thank you. = Dank je..", prompt="Wat betekent 'Thank you.'?",
                                                         options=["Dank je.", "Tot straks."]), "not a BRON.md line")

    def test_explain_gap_needs_its_lead_and_the_answer(self):
        gap = {"type": "choice", "prompt": "Welk woord past op de stippen?", "sentence": "Good ... !",
               "options": ["morning", "later"], "answer": 0}
        self.assert_rejected("zinnen", {**gap, "explain": "Op het blad staat: Good morning! = Goedemorgen!"}, "must start with the fixed lead")
        self.files["zinnen"]["items"].pop()
        self.assert_rejected("zinnen", {**gap, "explain": "Het ontbrekende woord is later. Op het blad staat: Good morning! = Goedemorgen!"},
                             "not the answer of the item")

    def test_explain_correction_must_be_a_sheet_word(self):
        item = {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?", "words": ["Good", "mornin!"],
                "answer": 1, "correction": "morning!"}
        self.assert_rejected("zinnen", {**item, "explain": "Het goede woord is wear. Op het blad staat: Good morning! = Goedemorgen!"},
                             "not text from BRON.md")

    def test_build_explain_has_no_doubled_end_mark(self):
        v = ms.load_validator()
        sheet = v.Sheet(self.dir)
        it = {"type": "choice", "prompt": "Wat betekent 'Thank you.'?", "options": ["Dank je.", "Tot straks."], "answer": 0}
        self.assertEqual(v.build_explain(sheet, it), "Op het blad staat: Thank you. = Dank je.")
        it = {"type": "choice", "prompt": "Wat betekent 'Where is it?'?", "options": ["Waar is het?", "Wat is dat?"], "answer": 0}
        self.assertEqual(v.build_explain(sheet, it), "Op het blad staat: Where is it? = Waar is het?")

    def test_lesson_tip_invented_is_rejected(self):
        self.files["dieren"]["lesson"]["pages"][0]["tip"] = "Een cat is een kat."
        self.save("dieren")
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn("tip 'Een cat is een kat.' is not one of the fixed lesson sentences", out)

    def test_lesson_scenario_and_text_are_checked(self):
        page = self.files["zinnen"]["lesson"]["pages"][0]
        page["scenario"] = "Een kind kijkt naar een auto op straat."
        page["text"] = "Op de zijkant is on the side."
        self.save("zinnen")
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn("scenario", out)
        self.assertIn("text 'Op de zijkant is on the side.'", out)

    def test_lesson_wrappers_with_sheet_text_pass(self):
        page = self.files["dieren"]["lesson"]["pages"][0]
        page["tip"] = "Op het blad staat: cat = kat."
        page["text"] = "Dit staat op het blad bij 'Dieren'. Leer eerst het Engels, dan het Nederlands."
        self.save("dieren")
        self.assertEqual(self.validate()[0], 0)

    def test_lesson_page_may_not_have_other_text_fields(self):
        self.files["dieren"]["lesson"]["pages"][0]["story"] = "Er was eens een kat."
        self.save("dieren")
        code, out = self.validate()
        self.assertEqual(code, 1, out)
        self.assertIn("'story' is not allowed", out)

    def test_explain_wrapper_lists_are_explicit(self):
        v = ms.load_validator()
        self.assertIn("Op het blad staat: {L}", v.LESSON_WRAPPERS)
        self.assertEqual((v.LEAD_GAP, v.LEAD_FIX, v.LEAD_NONE), ("Het ontbrekende woord is ", "Het goede woord is ", "In deze zin staat geen fout."))


class IdTest(Base):
    def ids(self, topic):
        return {tuple(i["prompt"] for _ in [0]) + (i["type"], i["skill"]): i["id"] for i in self.load(topic)["items"]}

    def test_idempotent(self):
        self.run_gen()
        first = {p.name: p.read_bytes() for p in sorted(self.dir.glob("*.json"))}
        self.run_gen()
        second = {p.name: p.read_bytes() for p in sorted(self.dir.glob("*.json"))}
        self.assertEqual(first, second)
        self.assertIn("ids.json", first)

    def test_ids_survive_added_and_reordered_lines(self):
        self.run_gen()
        before = self.ids("dieren")
        bron = (self.dir / "BRON.md").read_text(encoding="utf-8")
        bron = bron.replace("- cat = kat\n", "- cow = koe\n- cat = kat\n")  # new line in front
        (self.dir / "BRON.md").write_text(bron, encoding="utf-8")
        oefen = (self.dir / "OEFEN.txt").read_text(encoding="utf-8")
        lines = oefen.splitlines()
        i = lines.index("f: It’s a cat.")
        lines[i], lines[i - 1] = lines[i - 1], lines[i]  # swap two items
        (self.dir / "OEFEN.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.run_gen()
        after = self.ids("dieren")
        for k, v in before.items():
            self.assertEqual(after[k], v, k)
        self.assertGreater(len(after), len(before))
        self.assertEqual(len(set(after.values())), len(after))

    def test_refuses_to_drop_an_id(self):
        self.run_gen()
        bron = (self.dir / "BRON.md").read_text(encoding="utf-8").replace("- bird = vogel\n", "")
        (self.dir / "BRON.md").write_text(bron, encoding="utf-8")
        with self.assertRaises(ms.SheetError) as cm:
            self.run_gen()
        self.assertIn("--drop", str(cm.exception))
        self.assertIn("bird", str(cm.exception))
        # on purpose: retire, and the number is never reused
        self.run_gen(drop=True)
        lock = json.loads((self.dir / "ids.json").read_text(encoding="utf-8"))
        self.assertTrue(any("bird" in k for k in lock["retired"]))

    def test_refuses_hand_written_module(self):
        (self.tmp / "hand").mkdir()
        (self.tmp / "hand" / "module.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ms.SheetError):
            ms.generate(self.dir, out=self.tmp / "hand")


class ErrorTest(Base):
    def bad(self, line, expect):
        path = self.dir / "OEFEN.txt"
        path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")
        n = len(path.read_text(encoding="utf-8").splitlines())
        with self.assertRaises(ms.SheetError) as cm:
            self.run_gen()
        msg = str(cm.exception)
        self.assertIn(f"OEFEN.txt:{n}:", msg)
        self.assertIn(expect, msg)

    def test_bad_kind(self):
        self.bad("x: nonsense", "cannot read")

    def test_gap_without_dots(self):
        self.bad("g: It’s a cat. | Het is een kat. | cat / dog", "'...'")

    def test_gap_with_one_option(self):
        self.bad("g: It’s a ... . | Het is een kat. | cat", "right answer then")

    def test_unknown_level(self):
        self.bad("t Z9: It’s a ... . | Het is een kat. | cat", "level 'Z9'")

    def test_two_stars(self):
        self.bad("f: *hors* *runz* | horse", "exactly one")

    # AC (decision 153): nothing off the sheet. The situation kind is gone.
    def test_situation_kind_is_gone(self):
        self.bad("s: Je weet niet hoe je iets schrijft. Wat vraag je? | Good morning! / Thank you.", "cannot read")

    def test_gap_sentence_not_on_sheet(self):
        self.bad("g: The ... sleeps on the sofa. | De kat slaapt op de bank. | cat / dog", "not sheet text")

    def test_typed_gap_sentence_not_on_sheet(self):
        self.bad("t: The ... swims in the pond. | De vis zwemt in de vijver. | fish", "not sheet text")

    def test_gap_wrong_meaning(self):
        self.bad("g: It’s a ... . | De kat slaapt. | cat / dog", "not a line side")

    def test_gap_option_not_on_sheet(self):
        self.bad("g: It’s a ... . | Het is een kat. | cat / unicorn", "unicorn")

    def test_find_error_sentence_not_on_sheet(self):
        self.bad("f: The *hors* runs fast. | horse | Het paard rent snel.", "not sheet text")

    def test_free_explain_text_is_refused(self):
        self.bad("g: It’s a ... . | Het is een kat. | cat / dog | Een cat is een kat.", "no explain text")

    def test_lesson_text_not_a_wrapper_is_refused(self):
        path = self.dir / "OEFEN.txt"
        path.write_text(path.read_text(encoding="utf-8").replace("tip: Zeg de woorden hardop. Dat helpt.", "tip: Een cat is een kat."), encoding="utf-8")
        with self.assertRaises(ms.SheetError) as cm:
            self.run_gen()
        self.assertIn("fixed lesson sentences", str(cm.exception))

    def test_cli_exit_code(self):
        path = self.dir / "OEFEN.txt"
        path.write_text(path.read_text(encoding="utf-8") + "x: nonsense\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(HERE / "module_sheet.py"), str(self.dir)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("OEFEN.txt:", r.stderr)


if __name__ == "__main__":
    unittest.main()
