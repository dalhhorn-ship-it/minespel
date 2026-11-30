#!/usr/bin/env python3
"""Build a sheet module from BRON.md plus an optional OEFEN.txt (decision 151).

Usage: python3 scripts/module_sheet.py docs/modules/<id> [--out DIR] [--title T]
         [--subject S] [--prefix P] [--levels "M6 E6"] [--description D]
         [--groups "5 6"] [--sheet NAME] [--drop] [--force] [--no-validate]

Input (in the module folder):
  BRON.md    parts as `## Heading`, pairs as `- English = Nederlands`
  OEFEN.txt  optional: header, parts and hand written items. Format: docs/modules/README.md

Output (all generated, never edit by hand): module.json, blad.json, one <topic>.json per part,
ids.json (the lock file with every shipped item id). Re-running gives identical files.
Stdlib only. Runs docs/modules/validate.py at the end.

Hard rule (decisions 153 and 154): every English or Dutch text a kid sees as content is a
line side of BRON.md. A hand written item (g, t, f) whose sentence, options or meaning are
not sheet text is refused with its OEFEN.txt line number. Prompts, explains and lesson
text, tip and scenario are only the fixed wrappers listed in validate.py (PROMPT_WRAPPERS,
the explain wrappers and LESSON_WRAPPERS). Explains are built from the sheet line, never
written by hand, so a fourth field on a g or t line is refused.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "docs" / "modules" / "validate.py"
END_MARKS = ".!?"
KINDS = {"g": "gap choice", "t": "gap typed", "f": "find error"}
HEADER_KEYS = {"id", "title", "subject", "prefix", "levels", "description", "groups", "sheet"}
TIP_DEFAULT = "Dek het Nederlands af en zeg wat het Engels betekent. Dan andersom."


class SheetError(Exception):
    """A problem in the input. The message names the file and line."""


def load_validator():
    spec = importlib.util.spec_from_file_location("module_validate", VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in docs/modules
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


# ---------- text helpers ----------

def slug(text):
    t = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return t or "deel"


def norm(text):
    """Loose match for finding a sheet line: apostrophe, end mark, first capital."""
    t = " ".join(text.split()).replace("’", "'").rstrip(END_MARKS)
    return t[:1].lower() + t[1:]


def variants(text):
    """Every accepted way to type a sheet text: straight or curly apostrophe,
    capital or not, with or without the end mark. The sheet form comes first."""
    out = []
    forms = [text]
    for swapped in (text.replace("'", "’"), text.replace("’", "'")):
        if swapped not in forms:
            forms.append(swapped)
    for f in forms:
        for case in (f, f[:1].lower() + f[1:]):
            for mark in (case, case.rstrip(END_MARKS)):
                if mark and mark not in out:
                    out.append(mark)
    return out


def wrap_prompt(template, **kw):
    """Fill a prompt wrapper. When the quoted sheet text already ends in . ? or !, the
    wrapper's own end mark after the closing quote is dropped (no \"X?'?\")."""
    out = template.format(**kw)
    if re.search(r"[.?!]['’][.?!]$", out):
        out = out[:-1]
    return out


def explain_end(text):
    return text if text[-1:] in END_MARKS else text + "."


def seeded(*parts):
    h = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()
    return random.Random(int(h[:12], 16))


def shuffle_options(right, wrong, key):
    """Right answer plus wrong ones in a stable (seeded) order. Returns options, answer index."""
    opts = [right] + list(wrong)
    seeded("shuffle", key).shuffle(opts)
    return opts, opts.index(right)


# ---------- reading input ----------

def read_bron(path):
    """[(heading, [(english, dutch), ...]), ...] for every `## ` part that has pairs."""
    parts = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            parts.append((line[3:].strip(), []))
        elif line.startswith("- ") and " = " in line:
            if not parts:
                raise SheetError(f"{path.name}:{n}: a pair before any '## Heading' part")
            a, b = line[2:].split(" = ", 1)
            if not a.strip() or not b.strip():
                raise SheetError(f"{path.name}:{n}: empty side in '{line}'")
            parts[-1][1].append((a.strip(), b.strip()))
    parts = [(h, p) for h, p in parts if p]
    if not parts:
        raise SheetError(f"{path.name}: no '- English = Nederlands' lines under '## ' headings")
    return parts


def split_fields(text):
    return [f.strip() for f in text.split(" | ")]


def split_options(text):
    return [o.strip() for o in text.split(" / ") if o.strip()]


def parse_oefen(path, bron_headings):
    """Returns (header dict, parts). A part is a dict: heading, topic, title, prefix, skill,
    lesson (title/text/tip), items (list of dicts with line number)."""
    header, parts, cur = {}, [], None
    if not path.exists():
        return header, parts
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        where = f"{path.name}:{n}"
        if not line or line.startswith("//"):
            continue
        if line.startswith("@"):
            if cur is not None:
                raise SheetError(f"{where}: header line '@' after the first part (put it at the top)")
            key, _, val = line[1:].partition(" ")
            if key not in HEADER_KEYS:
                raise SheetError(f"{where}: unknown header key '@{key}' (use {', '.join(sorted(HEADER_KEYS))})")
            header[key] = val.strip()
            continue
        if line.startswith("# "):
            head, _, rest = line[2:].partition(" = ")
            head = head.strip()
            if head not in bron_headings:
                raise SheetError(f"{where}: part '{head}' is not a '## ' heading in BRON.md ({', '.join(bron_headings)})")
            f = split_fields(rest) if rest else []
            topic = slug(f[0]) if f and f[0] else slug(head)
            cur = {"heading": head, "topic": topic, "title": f[1] if len(f) > 1 and f[1] else head,
                   "prefix": f[2] if len(f) > 2 and f[2] else topic[:3], "skill": f[3] if len(f) > 3 and f[3] else topic,
                   "lesson": {}, "items": []}
            parts.append(cur)
            continue
        if cur is None:
            raise SheetError(f"{where}: '{line[:30]}' comes before the first '# Part' line")
        m = re.match(r"^(title|text|tip):\s*(.+)$", line)
        if m:
            cur["lesson"][m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r"^([gtf])(?:\s+(\S+))?:\s*(.+)$", line)
        if not m:
            raise SheetError(f"{where}: cannot read '{line[:50]}'. A line starts with g, t or f (optional level), a colon, then fields split by ' | '")
        cur["items"].append({"kind": m.group(1), "level": m.group(2), "fields": split_fields(m.group(3)), "line": n, "where": where})
    return header, parts


# ---------- ids lock ----------

class IdLock:
    """ids.json: item key -> id. Ids are numbered once and never change or get reused."""

    def __init__(self, path, drop=False):
        self.path, self.drop = path, drop
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.ids = dict(data.get("ids", {}))
        self.retired = dict(data.get("retired", {}))
        self.used = set()

    def get(self, key, prefix, tprefix):
        self.used.add(key)
        if key in self.ids:
            return self.ids[key]
        stem = f"{prefix}-{tprefix}-"
        nums = [int(i[len(stem):]) for i in list(self.ids.values()) + list(self.retired.values())
                if i.startswith(stem) and i[len(stem):].isdigit()]
        new = f"{stem}{max(nums, default=0) + 1:03d}"
        self.ids[key] = new
        return new

    def finish(self):
        gone = sorted(k for k in self.ids if k not in self.used)
        if gone and not self.drop:
            lines = "\n  ".join(f"{k}  ({self.ids[k]})" for k in gone)
            raise SheetError("these shipped items are no longer in BRON.md or OEFEN.txt, so their ids would be dropped:\n  "
                             + lines + "\nPut the lines back, or run again with --drop to retire them on purpose.")
        for k in gone:
            self.retired[k] = self.ids.pop(k)

    def write(self):
        data = {"ids": dict(sorted(self.ids.items(), key=lambda kv: kv[1]))}
        if self.retired:
            data["retired"] = dict(sorted(self.retired.items(), key=lambda kv: kv[1]))
        self.path.write_text(dump(data), encoding="utf-8")


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


# ---------- building ----------

class Builder:
    def __init__(self, meta, bron, oefen_parts, lock, sheet=None):
        self.meta, self.bron, self.lock = meta, bron, lock
        self.sheet = sheet
        self.validator = load_validator() if sheet is not None else None
        self.levels = meta["levels"]
        self.lo, self.hi = self.levels[0], self.levels[-1]
        self.by_heading = {p["heading"]: p for p in oefen_parts}
        self.all_pairs = [pair for _, pairs in bron for pair in pairs]

    def new_id(self, key, tprefix):
        return self.lock.get(key, self.meta["prefix"], tprefix)

    def part_info(self, heading):
        p = self.by_heading.get(heading)
        if p:
            return p
        t = slug(heading)
        return {"heading": heading, "topic": t, "title": heading, "prefix": t[:3], "skill": t, "lesson": {}, "items": []}

    def distractors(self, pairs, idx, side, n=3):
        """Up to n other texts from the same part (else the whole sheet), never equal to the right one."""
        right = pairs[idx][side]
        pool = [p[side] for i, p in enumerate(pairs) if i != idx]
        if len({t for t in pool if t != right}) < 1:
            pool = [p[side] for p in self.all_pairs]
        pool = sorted({t for t in pool if t != right})
        rng = seeded("wrong", pairs[idx][0], str(side))
        rng.shuffle(pool)
        return pool[:n]

    def pair_items(self, topic, tprefix, skill, pairs, prompts, blad):
        """Automatic items: meaning choice and English choice at the low level, typed at the high level."""
        ex = "Op het blad staat: {a} = {b}"
        items = []

        def add(kind, level, sk, prompt, a, b, **fields):
            it = {"id": self.new_id(f"{topic}|{kind}|{a}", tprefix), "type": fields.pop("type"), "level": level, "skill": f"{skill}-{sk}", "prompt": prompt}
            it.update(fields)
            it["explain"] = explain_end(ex.format(a=a, b=b)) + (" Let op elke letter." if it["type"] == "type" else "")
            items.append(it)

        for i, (a, b) in enumerate(pairs):
            opts, ans = shuffle_options(b, self.distractors(pairs, i, 1), f"nl|{topic}|{a}")
            add("nl-choice", self.lo, "betekenis", wrap_prompt(prompts["nl-choice"], a=a), a, b, type="choice", options=opts, answer=ans)
        for i, (a, b) in enumerate(pairs):
            opts, ans = shuffle_options(a, self.distractors(pairs, i, 0), f"en|{topic}|{a}")
            add("en-choice", self.lo, "engels", wrap_prompt(prompts["en-choice"], b=b), a, b, type="choice", options=opts, answer=ans)
        for a, b in pairs:
            add("en-type", self.hi, "schrijven", wrap_prompt(prompts["en-type"], b=b), a, b, type="type", answer=variants(a))
        if not blad:
            for a, b in pairs:
                add("nl-type", self.hi, "vertalen", wrap_prompt(prompts["nl-type"], a=a), a, b, type="type", answer=variants(b))
        return items

    def oefen_item(self, part, spec, pairs):
        kind, f, where = spec["kind"], spec["fields"], spec["where"]
        level = spec["level"] or (self.lo if kind == "g" else self.hi)
        if level not in self.levels:
            raise SheetError(f"{where}: level '{level}' is not one of the module levels ({' '.join(self.levels)})")
        topic, tprefix, skill = part["topic"], part["prefix"], part["skill"]
        key = f"{topic}|{kind}|{f[0]}"

        def need(n, what):
            if len(f) < n or not all(f[:n]):
                raise SheetError(f"{where}: a '{kind}' line needs {what}")

        if kind in "gt":
            need(3, "'sentence with ... | Dutch meaning | answer(s)'")
            if "..." not in f[0]:
                raise SheetError(f"{where}: the sentence needs '...' where the word is missing")
            if len(f) > 3 and f[3]:
                raise SheetError(f"{where}: no explain text on a '{kind}' line (decision 154): the explain is built from the sheet line")
            if kind == "g":
                opts = split_options(f[2])
                if not 2 <= len(opts) <= 4 or len(set(opts)) != len(opts):
                    raise SheetError(f"{where}: a 'g' line needs the right answer then 1 to 3 different wrong ones, split by ' / '")
                options, ans = shuffle_options(opts[0], opts[1:], key)
                base = {"type": "choice", "prompt": f"Welk woord past op de stippen? Het betekent: {f[1]}",
                        "sentence": f[0], "options": options, "answer": ans}
                right = opts[0]
            else:
                answers = split_options(f[2])
                right = answers[0]
                base = {"type": "type", "prompt": f"Schrijf het woord dat ontbreekt. Het betekent: {f[1]}",
                        "sentence": f[0], "answer": [v for a in answers for v in variants(a)]}
                base["answer"] = list(dict.fromkeys(base["answer"]))
            sk = "invullen"
        else:
            need(1, "'sentence' with the wrong word between stars, like *blu*")
            words = f[0].split()
            marked = [i for i, w in enumerate(words) if "*" in w]
            if len(marked) > 1 or any(w.count("*") not in (0, 2) for w in words):
                raise SheetError(f"{where}: mark exactly one wrong word, like *blu* (or none for a sentence without a mistake)")
            clean = [w.replace("*", "") for w in words]
            meaning = f" Het betekent: {f[2]}" if len(f) > 2 and f[2] else ""
            if marked:
                if len(f) < 2 or not f[1]:
                    raise SheetError(f"{where}: a find-error line with a *marked* word needs the right spelling as second field")
                if f[1] == clean[marked[0]]:
                    raise SheetError(f"{where}: the correction is the same as the wrong word")
                base = {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?" + meaning, "words": clean,
                        "answer": marked[0], "correction": f[1]}
            else:
                base = {"type": "find-error", "prompt": "Welk Engels woord is fout geschreven?" + meaning, "words": clean,
                        "answer": -1, "correction": None}
            sk = "fout-zoeken"
        item = {"id": self.new_id(key, tprefix), "type": base.pop("type"), "level": level, "skill": f"{skill}-{sk}"}
        item.update(base)
        if self.sheet is not None:  # decisions 153 and 154: nothing the kid sees may be off the sheet
            explain = self.validator.build_explain(self.sheet, item)
            if explain is None:
                raise SheetError(f"{where}: not sheet text (decision 153): no BRON.md line matches this item, so no explain can be built")
            item["explain"] = explain
            problems = self.validator.check_sheet_item(self.sheet, "item", item)
            if problems:
                raise SheetError(f"{where}: not sheet text (decision 153): " + "; ".join(p.split(": ", 1)[1] for p in problems))
        return item

    def build(self):
        meta, files, summary = self.meta, {}, []
        topics, exams = [], []
        pt = {
            "nl-choice": "Wat is het Nederlands van '{a}'?", "en-choice": "Wat is het Engels van '{b}'?",
            "en-type": "Typ het Engels van '{b}'.", "nl-type": "Typ het Nederlands van '{a}'.",
        }
        for heading, pairs in self.bron:
            part = self.part_info(heading)
            items = self.pair_items(part["topic"], part["prefix"], part["skill"], pairs, pt, blad=False)
            items += [self.oefen_item(part, spec, pairs) for spec in part["items"]]
            lesson = part["lesson"]
            files[part["topic"]] = {
                "id": part["topic"], "title": part["title"], "groups": meta["groups"],
                "lesson": {"pages": [{
                    "title": lesson.get("title", part["title"]),
                    "text": lesson.get("text", f"Dit staat op het blad bij '{heading}'. Leer eerst het Engels, dan het Nederlands."),
                    "examples": [{"good": f"{a} = {b}"} for a, b in pairs],
                    "tip": lesson.get("tip", TIP_DEFAULT)}]},
                "items": items}
            topics.append(part["topic"])
            summary.append((part["topic"], items))
            exams.append({"id": f"toets-{meta['prefix']}-{part['topic']}", "title": f"Toets {part['title']}",
                          "levels": self.levels, "questionCount": len(pairs), "timeLimitMinutes": len(pairs),
                          "passPercent": 70, "mix": {part["topic"]: 1}})
        total = len(self.all_pairs)
        if len(self.bron) > 1:
            count = min(total, 30)
            exams.append({"id": f"toets-{meta['prefix']}-alles", "title": f"Toets {meta['sheet']}", "levels": self.levels,
                          "questionCount": count, "timeLimitMinutes": count, "passPercent": 70,
                          "mix": {self.part_info(h)["topic"]: len(p) for h, p in self.bron}})
        # The sheet topic: only BRON.md text, also for every wrong option (decision 127).
        bp = {"nl-choice": "Wat betekent '{a}'?", "en-choice": "Hoe zeg je '{b}' in het Engels?",
              "en-type": "Schrijf in het Engels, precies zoals op het blad: '{b}'"}
        blad_items = []
        for heading, pairs in self.bron:
            part = self.part_info(heading)
            blad_items += self.pair_items("blad", "bl", f"blad-{part['skill']}", pairs, bp, blad=True)
        files["blad"] = {
            "id": "blad", "title": "Precies van het blad", "groups": meta["groups"],
            "lesson": {"pages": [{
                "title": f"Het blad van {meta['sheet']}",
                "text": "Dit staat op het blad. Leer de woorden en zinnen precies zoals ze hier staan: eerst het Engels, dan het Nederlands. In deze toets komt alleen wat op het blad staat.",
                "examples": [{"good": f"{a} = {b}"} for a, b in self.all_pairs],
                "tip": TIP_DEFAULT}]},
            "items": blad_items}
        topics.append("blad")
        summary.append(("blad", blad_items))
        exams.append({"id": f"toets-{meta['prefix']}-blad", "title": "Toets: precies van het blad", "levels": self.levels,
                      "questionCount": total, "timeLimitMinutes": total, "passPercent": 70, "mix": {"blad": 1}})
        files["module"] = {"id": meta["id"], "title": meta["title"], "subject": meta["subject"], "version": 1,
                           "language": "nl", "description": meta["description"], "levels": self.levels,
                           "topics": topics, "exams": exams}
        if self.sheet is not None:  # decision 154: lesson text, tip and scenario are fixed wrappers
            for name, data in files.items():
                if name == "module":
                    continue
                for it in data["items"]:
                    problems = self.validator.check_sheet_item(self.sheet, f"{name} item {it['id']}", it)
                    if problems:
                        raise SheetError("not sheet text (decision 154): " + "; ".join(problems))
                for n, page in enumerate(data["lesson"]["pages"]):
                    problems = self.validator.check_sheet_page(self.sheet, name, n, page)
                    if problems:
                        raise SheetError("not sheet text (decision 154): " + "; ".join(problems))
        return files, summary


# ---------- main ----------

def resolve_meta(folder, header, args):
    def pick(key, default=None):
        v = getattr(args, key, None)
        return v if v else header.get(key, default)

    meta = {
        "id": pick("id", folder.name),
        "title": pick("title"), "subject": pick("subject"), "prefix": pick("prefix"),
        "description": pick("description", ""),
        "levels": (pick("levels", "M6 E6") or "").split(),
        "groups": [int(x) for x in (pick("groups", "5 6") or "").split()],
    }
    meta["sheet"] = pick("sheet", meta["title"])
    for k in ("title", "subject", "prefix"):
        if not meta[k]:
            raise SheetError(f"missing {k}: add '@{k} ...' to OEFEN.txt or pass --{k}")
    if not meta["levels"]:
        raise SheetError("no levels")
    return meta


def generate(folder, out=None, args=None, drop=False, force=False):
    """Writes the module files. Returns (files, summary, out folder)."""
    folder = Path(folder)
    out = Path(out) if out else folder
    args = args or argparse.Namespace()
    bron = read_bron(folder / "BRON.md")
    header, parts = parse_oefen(folder / "OEFEN.txt", [h for h, _ in bron])
    meta = resolve_meta(folder, header, args)
    if (out / "module.json").exists() and not (out / "ids.json").exists() and not force:
        raise SheetError(f"{out} has a module.json but no ids.json: it was not made by this script. Pass --force to take it over")
    lock = IdLock(out / "ids.json", drop=drop)
    validator = load_validator()
    files, summary = Builder(meta, bron, parts, lock, validator.Sheet(folder)).build()
    lock.finish()
    out.mkdir(parents=True, exist_ok=True)
    if out.resolve() != folder.resolve():
        shutil.copyfile(folder / "BRON.md", out / "BRON.md")
    for name, data in files.items():
        (out / f"{name}.json").write_text(dump(data), encoding="utf-8")
    lock.write()
    return files, summary, out


def print_summary(files, summary):
    print(f"module {files['module']['id']}: {len(summary)} topics")
    for topic, items in summary:
        per = {}
        for it in items:
            per[it["level"]] = per.get(it["level"], 0) + 1
        print(f"  {topic}: {len(items)} items (" + ", ".join(f"{k} {v}" for k, v in per.items()) + ")")
    print("  exams: " + "; ".join(f"{e['title']} ({e['questionCount']})" for e in files["module"]["exams"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--out")
    for k in ("id", "title", "subject", "prefix", "levels", "description", "groups", "sheet"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--drop", action="store_true", help="retire ids whose lines were removed on purpose")
    ap.add_argument("--force", action="store_true", help="take over a folder that has no ids.json")
    ap.add_argument("--no-validate", action="store_true")
    args = ap.parse_args(argv)
    try:
        files, summary, out = generate(args.folder, args.out, args, args.drop, args.force)
    except SheetError as e:
        print(f"module_sheet: {e}", file=sys.stderr)
        return 1
    print_summary(files, summary)
    if args.no_validate:
        return 0
    return subprocess.call([sys.executable, str(VALIDATOR), str(out)])


if __name__ == "__main__":
    sys.exit(main())
