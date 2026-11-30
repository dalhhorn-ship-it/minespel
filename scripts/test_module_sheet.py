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
        self.assertEqual(parts[0]["lesson"]["tip"], "Een cat is een kat.")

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
        self.assertTrue(gap["prompt"].endswith("Het betekent: De kat slaapt op de bank.") or "Het betekent:" in gap["prompt"])
        errs = [i for i in self.load("dieren")["items"] if i["type"] == "find-error"]
        wrong = next(i for i in errs if i["answer"] >= 0)
        self.assertEqual(wrong["words"][wrong["answer"]], "hors")
        self.assertEqual(wrong["correction"], "horse")
        self.assertTrue(any(i["answer"] == -1 and i["correction"] is None for i in errs))
        situation = next(i for i in self.load("zinnen")["items"] if i["skill"] == "zinnen-situatie")
        self.assertEqual(situation["options"][situation["answer"]], "Good morning!")

    def test_validator_says_ok(self):
        self.run_gen()
        r = subprocess.run([sys.executable, str(VALIDATOR), str(self.dir)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK:", r.stdout)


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
        i = lines.index("f: The horse runs fast.")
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
        bron = (self.dir / "BRON.md").read_text(encoding="utf-8").replace("- dog = hond\n", "")
        (self.dir / "BRON.md").write_text(bron, encoding="utf-8")
        with self.assertRaises(ms.SheetError) as cm:
            self.run_gen()
        self.assertIn("--drop", str(cm.exception))
        self.assertIn("dog", str(cm.exception))
        # on purpose: retire, and the number is never reused
        self.run_gen(drop=True)
        lock = json.loads((self.dir / "ids.json").read_text(encoding="utf-8"))
        self.assertTrue(any("dog" in k for k in lock["retired"]))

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
        self.bad("g: The cat sleeps. | De kat slaapt. | cat / dog", "'...'")

    def test_gap_with_one_option(self):
        self.bad("g: The ... sleeps. | De kat slaapt. | cat", "right answer then")

    def test_unknown_level(self):
        self.bad("t Z9: The ... sleeps. | De kat slaapt. | cat", "level 'Z9'")

    def test_two_stars(self):
        self.bad("f: The *hors* *runz* fast. | horse", "exactly one")

    def test_cli_exit_code(self):
        path = self.dir / "OEFEN.txt"
        path.write_text(path.read_text(encoding="utf-8") + "x: nonsense\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(HERE / "module_sheet.py"), str(self.dir)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("OEFEN.txt:", r.stderr)


if __name__ == "__main__":
    unittest.main()
