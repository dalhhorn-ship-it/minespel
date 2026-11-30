#!/usr/bin/env python3
"""Check a learning module against the format in docs/modules/README.md.

Usage: python3 docs/modules/validate.py docs/modules/<module-id>
A folder with a BRON.md is a sheet module: in every topic every text a kid sees as
content must be a line side of BRON.md, prompts may only be the fixed wrappers
(decisions 127 and 153). Item explains and lesson text, tip and scenario are fixed
wrappers around BRON.md text too (decision 154). A `blad` topic needs BRON.md.
Prints every problem found and exits with 1 if there are any.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ITEM_TYPES = {"choice", "find-error", "type", "punctuate"}
COMMON = ["id", "type", "level", "skill", "prompt", "explain"]
MIN_ITEMS_PER_LEVEL = 6
# AC123: longest sentence in words, per level.
MAX_WORDS = {"M6": 15, "E6": 15, "M7": 20, "E7": 20}

errors = []


def err(where, msg):
    errors.append(f"{where}: {msg}")


def is_text(v):
    return isinstance(v, str) and v.strip() != ""


def sentence_of(it):
    """The sentence an item shows: 'sentence', else the 'words' joined."""
    if is_text(it.get("sentence")):
        return " ".join(it["sentence"].split())
    w = it.get("words")
    if isinstance(w, list) and all(isinstance(x, str) for x in w):
        return " ".join(w)
    return ""


def texts_of(it):
    """Every sentence an item shows: 'sentence', 'words', or each option when
    the options are the sentences (a choice without 'sentence')."""
    if is_text(it.get("sentence")):
        return [sentence_of(it)]
    w = it.get("words")
    if isinstance(w, list) and w and all(isinstance(x, str) for x in w):
        return [" ".join(w)]
    o = it.get("options")
    if isinstance(o, list) and all(isinstance(x, str) for x in o):
        return [" ".join(x.split()) for x in o]
    return []


def identity_of(it):
    """What makes a question the same question: sentence, words or options."""
    return " | ".join(sorted(texts_of(it)))


def check_item(where, it, levels):
    for key in COMMON:
        if not is_text(it.get(key)):
            err(where, f"missing or empty '{key}'")
    t = it.get("type")
    if t not in ITEM_TYPES:
        err(where, f"unknown type {t!r}")
        return
    if it.get("level") not in levels:
        err(where, f"level {it.get('level')!r} is not one of the module levels")
    for txt in texts_of(it):
        if "...." in txt:
            err(where, f"sentence {txt!r} has four dots: write the gap as '... ' and the full stop apart ('... .')")
    limit = MAX_WORDS.get(it.get("level"))
    n_words = max((len(t.split()) for t in texts_of(it)), default=0)
    if limit and n_words > limit:
        err(where, f"sentence has {n_words} words, at level {it.get('level')} the limit is {limit}")

    if t == "choice":
        opts = it.get("options")
        if not (isinstance(opts, list) and 2 <= len(opts) <= 4 and all(is_text(o) for o in opts)):
            err(where, "options must be 2 to 4 non empty strings")
            return
        if len(set(o.strip() for o in opts)) != len(opts):
            err(where, "two options are equal")
        a = it.get("answer")
        if not (isinstance(a, int) and 0 <= a < len(opts)):
            err(where, "answer must be an index into options")
    elif t == "find-error":
        words = it.get("words")
        if not (isinstance(words, list) and words and all(is_text(w) and " " not in w for w in words)):
            err(where, "words must be a list of single words")
            return
        a = it.get("answer")
        if not (isinstance(a, int) and -1 <= a < len(words)):
            err(where, "answer must be -1 or an index into words")
        elif a == -1 and it.get("correction") is not None:
            err(where, "correction must be null when answer is -1")
        elif a >= 0:
            c = it.get("correction")
            if not is_text(c):
                err(where, "correction is required when a word is wrong")
            elif c == words[a]:
                err(where, "correction is the same as the wrong word")
    elif t == "type":
        a = it.get("answer")
        if not (isinstance(a, list) and a and all(is_text(x) for x in a)):
            err(where, "type item needs an accepted answer: a non empty list of strings")
    elif t == "punctuate":
        words = it.get("words")
        if not (isinstance(words, list) and len(words) >= 2 and all(is_text(w) and " " not in w for w in words)):
            err(where, "words must be a list of at least 2 single words")
            return
        if not is_text(it.get("mark")):
            err(where, "mark is required")
        a = it.get("answer")
        if not (isinstance(a, list) and all(isinstance(i, int) and 0 <= i < len(words) - 1 for i in a)):
            err(where, "answer must list gap indices between 0 and len(words) - 2")
        elif len(set(a)) != len(a):
            err(where, "answer has duplicate gaps")
        else:
            mark = it.get("mark", "")
            for i in a:
                if words[i].endswith(mark):
                    err(where, f"word {i} already ends with the mark, the kid cannot add it")


def check_lesson(where, lesson):
    pages = (lesson or {}).get("pages")
    if not (isinstance(pages, list) and pages):
        err(where, "lesson needs at least one page")
        return
    for n, p in enumerate(pages):
        w = f"{where} page {n}"
        for key in ("title", "text"):
            if not is_text(p.get(key)):
                err(w, f"missing '{key}'")
        ex = p.get("examples")
        if not (isinstance(ex, list) and ex and all(is_text(e.get("good")) for e in ex)):
            err(w, "needs at least one example with 'good'")
        if "skill" in p and not is_text(p.get("skill")):
            err(w, "'skill' must be a non empty string when present")


# Decisions 127 and 153: a sheet module (a folder with BRON.md) keeps the sheet's
# text in BRON.md, and every English or Dutch text a kid sees as content, in every
# topic, must be a line side of BRON.md. Only fixed prompt wrappers, the fixed explain
# and lesson wrappers (decision 154) and titles may be anything else.
SHEET_TOPIC = "blad"

# The only prompt texts a sheet module may use. {X} is a quoted sheet text, in single
# quotes, that must be a line side. A prompt may end with " Het betekent: <Dutch>",
# which must be the Dutch side of the sentence the item shows.
PROMPT_WRAPPERS = [
    "Wat betekent '{X}'?",
    "Hoe zeg je '{X}' in het Engels?",
    "Wat is het Nederlands van '{X}'?",
    "Wat is het Engels van '{X}'?",
    "Typ het Engels van '{X}'.",
    "Typ het Nederlands van '{X}'.",
    "Schrijf in het Engels, precies zoals op het blad: '{X}'",
    "Schrijf in het Engels: '{X}'",
    "Schrijf in het Nederlands: '{X}'",
    "Welk woord past op de stippen?",
    "Schrijf het woord dat ontbreekt.",
    "Welk Engels woord is fout geschreven?",
]
MEANING = " Het betekent: "

# Decision 154: item explains are only these fixed wrappers around BRON.md text.
#   [lead] "Op het blad staat: <A> = <B>" [" Let op elke letter."]
# The lead is "Het ontbrekende woord is <word>." for a gap item (the word is the answer),
# "Het goede woord is <word>." for a find-error item with a mistake (the correction) and
# "In deze zin staat geen fout." for one without. <A> = <B> is one BRON.md line, as written
# there, with a full stop added when the line has no end mark. The tail is for typed items.
LEAD_GAP = "Het ontbrekende woord is "
LEAD_FIX = "Het goede woord is "
LEAD_NONE = "In deze zin staat geen fout."
EXPLAIN_LINE = "Op het blad staat: "
EXPLAIN_TAIL = " Let op elke letter."

# Decision 154: lesson text, tip and scenario are only these fixed sentences. {H} is a
# `## ` heading of BRON.md, {L} is a BRON.md line "A = B" (end mark as in explains).
LESSON_WRAPPERS = [
    "Dit staat op het blad. Leer de woorden en zinnen precies zoals ze hier staan: eerst het Engels, dan het Nederlands. In deze toets komt alleen wat op het blad staat.",
    "Dit staat op het blad bij '{H}'. Leer eerst het Engels, dan het Nederlands.",
    "Dit staat op het blad. Kijk naar het Engels en zeg wat het Nederlands is.",
    "Dit staat op het blad. Leer het Engels en het Nederlands bij elkaar.",
    "Nu andersom. Je ziet het Nederlands en schrijft het Engels, precies zoals op het blad.",
    "Kijk goed naar de letters. Schrijf elk woord precies zoals op het blad.",
    "Er mist een woord. Ken je de hele zin van het blad? Dan weet je welk woord er mist.",
    "Dek het Nederlands af en zeg wat het Engels betekent. Dan andersom.",
    "Zeg de woorden hardop. Dat helpt.",
    "Op het blad staat: {L}",
]
LESSON_PROSE = ("text", "tip", "scenario")
LESSON_PAGE_KEYS = {"title", "text", "tip", "scenario", "examples", "skill"}


def wrapper_regexes():
    """(regex, needs_end_mark) per wrapper. A wrapper that ends with a quote and a mark
    also exists without that mark, for a quoted text that already ends in . ? or !."""
    out = []
    for w in PROMPT_WRAPPERS:
        out.append((re.compile("^" + re.escape(w).replace(re.escape("{X}"), "(.+)") + "$"), False))
        if re.search(r"\{X\}'[.?!]$", w):
            out.append((re.compile("^" + re.escape(w[:-1]).replace(re.escape("{X}"), "(.+)") + "$"), True))
    return out


WRAPPER_RES = wrapper_regexes()
DOUBLE_MARK = re.compile(r"[.?!]['\u2019][.?!]")


def match_prompt(base):
    """(ok, quoted text or None) for a prompt without its 'Het betekent' tail."""
    for r, short in WRAPPER_RES:
        m = r.match(base)
        if m and (not short or m.group(1)[-1:] in ".?!"):
            return True, (m.group(1) if m.groups() else None)
    return False, None


def sheet_norm(text, loose=False):
    """Compare sheet text. Apostrophes must match BRON.md exactly (a straight ' is not a
    curly one), only the end mark and a capital first letter are ignored. loose=True also
    accepts either apostrophe: for typed answers only, where a kid may type either."""
    t = " ".join(str(text).split())
    if loose:
        t = t.replace("\u2019", "'")
    t = t.rstrip(".!?")
    return t[:1].lower() + t[1:]


def sheet_headings(folder):
    return [line[3:].strip() for line in (folder / "BRON.md").read_text(encoding="utf-8").splitlines() if line.startswith("## ")]


def end_mark(text):
    return text if text[-1:] in ".!?" else text + "."


def sheet_lines(folder):
    """[(english, dutch)] from every '- English = Nederlands' line in BRON.md."""
    out = []
    for line in (folder / "BRON.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("- ") and " = " in line:
            a, b = line[2:].split(" = ", 1)
            out.append((a.strip(), b.strip()))
    return out


class Sheet:
    def __init__(self, folder):
        self.lines = sheet_lines(folder)
        self.headings = sheet_headings(folder)
        self.sides = {}  # normalised side -> set of normalised partner sides
        self.loose = set()  # sides with either apostrophe, for typed answers
        self.loose_original = {}  # same, ignoring the apostrophe kind
        self.original = {}  # normalised side -> the side as written in BRON.md
        text = []
        for a, b in self.lines:
            self.sides.setdefault(sheet_norm(a), set()).add(sheet_norm(b))
            self.sides.setdefault(sheet_norm(b), set()).add(sheet_norm(a))
            text += [sheet_norm(a), sheet_norm(b)]
            for x in (a, b):
                self.loose.add(sheet_norm(x, True))
                self.original.setdefault(sheet_norm(x), x)
                self.loose_original.setdefault(sheet_norm(x, True), x)
        self.text = text
        words = set()
        for a, b in self.lines:
            for x in (a, b):
                words |= {w.strip(".,!?;:\"").lower() for w in re.split(r"[\s=]+", x.replace("\u2019", "'"))}
        self.words = words  # every word of BRON.md, lower case, for the find-error check

    def has(self, t):
        return sheet_norm(t) in self.sides

    def has_loose(self, t):
        return sheet_norm(t, True) in self.loose

    def partners(self, t):
        return self.sides.get(sheet_norm(t), set())

    def find_line(self, subject, other=None):
        """The first BRON.md line that has `subject` as a side (and `other` as the other side)."""
        n = sheet_norm(subject)
        for a, b in self.lines:
            for x, y in ((a, b), (b, a)):
                if sheet_norm(x) == n and (other is None or sheet_norm(y) == sheet_norm(other)):
                    return (a, b)
        return None

    def line_text(self, line):
        """The text after 'Op het blad staat: ' for a line: 'A = B' plus a full stop if needed."""
        return end_mark(f"{line[0]} = {line[1]}")

    def line_of_text(self, text):
        for line in self.lines:
            if self.line_text(line) == text:
                return line
        return None

    def has_fragment(self, t):
        """A gap option: a line side, or whole words inside a line side."""
        n = " " + re.sub(r"[.,!?]", "", sheet_norm(t)).lower() + " "
        if n.strip() == "":
            return False
        return self.has(t) or any(n in " " + re.sub(r"[.,!?]", "", x).lower() + " " for x in self.text)


def fill_gap(sentence, answer):
    t = " ".join(sentence.replace("...", answer.strip()).split())
    return re.sub(r"\s+([.,!?])", r"\1", t)


def gap_fill_ok(sheet, sentence, answer, loose=False):
    """Filling the gap with the answer must give a sheet line side. A capital first
    letter on the answer is ignored when the gap is not at the start."""
    for a in (answer, answer[:1].lower() + answer[1:]):
        if (sheet.has_loose if loose else sheet.has)(fill_gap(sentence, a)):
            return fill_gap(sentence, a)
    return None


def shown_sentence(it):
    """What the kid reads as a whole sentence, when the item has one: the gap sentence,
    else the words with the correction applied."""
    if is_text(it.get("sentence")):
        return " ".join(it["sentence"].split())
    w = it.get("words")
    if isinstance(w, list) and w and all(isinstance(x, str) for x in w):
        w = list(w)
        a = it.get("answer")
        if it.get("type") == "find-error" and isinstance(a, int) and 0 <= a < len(w) and is_text(it.get("correction")):
            w[a] = it["correction"]
        return " ".join(w)
    return None


def item_parts(sheet, it):
    """(kind, subject, other, word) of an item: kind is gap, fix, none or pair. subject is the
    sheet text the item is about, other the text it is asked from (pair items), word the
    answer word of a gap or the correction of a find-error."""
    t = it.get("type")
    sentence = shown_sentence(it)
    if sentence is not None and "..." in sentence and sentence.count("...") == 1:
        ans = None
        if t == "choice" and isinstance(it.get("options"), list) and isinstance(it.get("answer"), int) \
                and 0 <= it["answer"] < len(it["options"]):
            ans = it["options"][it["answer"]]
        elif t == "type" and isinstance(it.get("answer"), list) and it["answer"]:
            ans = it["answer"][0]
        if isinstance(ans, str):
            return "gap", gap_fill_ok(sheet, sentence, ans) or fill_gap(sentence, ans), None, ans
        return "gap", None, None, None
    if t == "find-error":
        if it.get("answer") == -1:
            return "none", sentence, None, None
        c = it.get("correction")
        return "fix", sentence, None, c if isinstance(c, str) else None
    quoted = None
    prompt = it.get("prompt") if is_text(it.get("prompt")) else ""
    quoted = match_prompt(prompt.split(MEANING, 1)[0])[1]
    if sentence is not None:
        return "pair", sentence, quoted, None
    ans = None
    if t == "choice" and isinstance(it.get("options"), list) and isinstance(it.get("answer"), int) \
            and 0 <= it["answer"] < len(it["options"]):
        ans = it["options"][it["answer"]]
    elif t == "type" and isinstance(it.get("answer"), list) and it["answer"]:
        ans = it["answer"][0]
    return "pair", ans if isinstance(ans, str) else None, quoted, None


def build_explain(sheet, it):
    """The explain for an item, made only of the fixed wrappers and one BRON.md line.
    Returns None when the item is not about a BRON.md line."""
    kind, subject, other, word = item_parts(sheet, it)
    if subject is None:
        return None
    line = sheet.find_line(subject, other) or sheet.find_line(subject)
    if line is None:
        return None
    lead = ""
    if kind == "gap" and word:
        lead = f"{LEAD_GAP}{word}. "
    elif kind == "fix" and word:
        lead = f"{LEAD_FIX}{word.rstrip('.!?')}. "
    elif kind == "none":
        lead = LEAD_NONE + " "
    elif kind in ("gap", "fix"):
        return None
    tail = EXPLAIN_TAIL if it.get("type") == "type" and kind == "pair" else ""
    return f"{lead}{EXPLAIN_LINE}{sheet.line_text(line)}{tail}"


def check_sheet_explain(sheet, it):
    """Problems with the explain of one item (decision 154)."""
    e = it.get("explain")
    if not is_text(e):
        return []
    rest = " ".join(e.split())
    kind, subject, other, word = item_parts(sheet, it)
    bad = lambda why: [f"explain {e!r} {why}"]  # noqa: E731
    lead = None
    if rest.startswith(LEAD_NONE):
        lead, rest = ("none", None), rest[len(LEAD_NONE):].lstrip()
    else:
        for p, k in ((LEAD_GAP, "gap"), (LEAD_FIX, "fix")):
            if rest.startswith(p):
                body = rest[len(p):]
                i = body.find(". " + EXPLAIN_LINE)
                if i >= 0:
                    lead, rest = (k, body[:i]), body[i + 2:]
                elif body.endswith(".") and EXPLAIN_LINE not in body:
                    lead, rest = (k, body[:-1]), ""
                else:
                    return bad("is not a fixed explain wrapper (see EXPLAIN in validate.py)")
                break
    if lead is not None:
        if lead[0] != kind:
            return bad(f"has the wrong lead for this item (a {kind} item)")
        if lead[1] is not None:
            w = lead[1]
            if not sheet.has_fragment(w):
                return bad(f"names {w!r}, which is not text from BRON.md")
            want = None
            if kind == "gap":
                want = [word] if t_is(it, "choice") else [x for x in (it.get("answer") or []) if isinstance(x, str)]
            elif kind == "fix":
                want = [word]
            if want is not None and sheet_norm(w) not in [sheet_norm(x) for x in want if isinstance(x, str)]:
                return bad(f"names {w!r}, which is not the {'answer' if kind == 'gap' else 'correction'} of the item")
    elif kind in ("gap", "fix", "none"):
        return bad("must start with the fixed lead for this item (Het ontbrekende woord is ... / Het goede woord is ... / In deze zin staat geen fout.)")
    if not rest.startswith(EXPLAIN_LINE):
        return bad("must say 'Op het blad staat: <A> = <B>' with one BRON.md line")
    r = rest[len(EXPLAIN_LINE):]
    if r.endswith(EXPLAIN_TAIL):
        r = r[:-len(EXPLAIN_TAIL)]
    line = sheet.line_of_text(r)
    if line is None:
        return bad(f"quotes {r!r}, which is not a BRON.md line (A = B, end mark as on the sheet)")
    if subject is not None:
        ok = any(sheet_norm(subject) == sheet_norm(x) for x in line)
        if not ok:
            return bad(f"quotes the line {r!r}, which is not the line this item is about")
    return []


def t_is(it, t):
    return it.get("type") == t


def check_sheet_page(sheet, where, n, page):
    """Problems with the prose and keys of one lesson page (decision 154)."""
    out = []
    for key in page:
        if key not in LESSON_PAGE_KEYS:
            out.append(f"{where} page {n}: field {key!r} is not allowed in a sheet module")
    for key in LESSON_PROSE:
        if key in page and not lesson_prose_ok(sheet, page[key]):
            out.append(f"{where} page {n}: {key} {page[key]!r} is not one of the fixed lesson sentences (LESSON_WRAPPERS in validate.py)")
    return out


def lesson_prose_ok(sheet, text):
    t = " ".join(str(text).split())
    for w in LESSON_WRAPPERS:
        if "{" not in w:
            if t == w:
                return True
            continue
        pre, rest = w.split("{", 1)
        kind, post = rest.split("}", 1)
        if t.startswith(pre) and t.endswith(post) and len(t) >= len(pre) + len(post):
            x = t[len(pre):len(t) - len(post)]
            if kind == "H" and x in sheet.headings:
                return True
            if kind == "L" and sheet.line_of_text(x) is not None:
                return True
    return False


# Real English words kids confuse: never a wrong word in a find-error item, because the
# kid could not see the error (the item looks like good English).
CONFUSABLE_WORDS = {
    "your", "you're", "wear", "where", "were", "their", "there", "posh", "to", "too", "two",
    "its", "it's", "then", "than", "of", "off", "no", "know", "by", "buy",
    "plat", "spel", "leafs", "goin",
}


def end_strip(w):
    return w.rstrip(".!?")


def check_find_error(sheet, it):
    """A wrong word must look wrong: not a real word, and the correction must be the
    BRON.md word at that place, without an end mark."""
    problems = []
    words, a, c = it.get("words"), it.get("answer"), it.get("correction")
    if it.get("type") != "find-error" or not isinstance(words, list) or len(words) < 2 \
            or not isinstance(a, int) or not 0 <= a < len(words) or not isinstance(c, str):
        return problems
    wrong = words[a]
    if c[-1:] in ".!?":
        problems.append(f"correction {c!r} carries an end mark: write the word without it")
    key = end_strip(wrong).strip(",;:").lower().replace("\u2019", "'")
    if key in CONFUSABLE_WORDS:
        problems.append(f"wrong word {wrong!r} is a real English word kids confuse (CONFUSABLE_WORDS), so the error is not visible: use a misspelling that is no word")
    elif key in sheet.words:
        problems.append(f"wrong word {wrong!r} is a word of BRON.md, so the error is not visible: use a misspelling that is no word")
    fixed = shown_sentence(it)
    orig = sheet.original.get(sheet_norm(fixed)) if fixed else None
    if orig is not None:
        ow = orig.split()
        if len(ow) == len(words):
            if end_strip(ow[a]) != end_strip(c):
                problems.append(f"correction {c!r} is not the BRON.md word at that place ({end_strip(ow[a])!r})")
        else:
            problems.append(f"the words do not line up with the BRON.md sentence {orig!r}")
    return problems


def check_sheet_item(sheet, where, it):
    """Every problem with one item of a sheet module, as 'where: message' strings."""
    t = it.get("type")
    problems = check_find_error(sheet, it)
    sentence = shown_sentence(it)
    gap = sentence is not None and "..." in sentence
    partner_of = None  # the sheet line the item is about, for 'Het betekent'

    if sentence is not None and not gap:
        if t == "punctuate":
            a = it.get("answer") or []
            w = list(it.get("words") or [])
            for i in sorted(a, reverse=True):
                if isinstance(i, int) and 0 <= i < len(w):
                    w[i] += str(it.get("mark", ""))
            sentence = " ".join(w)
        if not sheet.has(sentence):
            problems.append(f"sentence {sentence!r} is not a line side of BRON.md")
        else:
            partner_of = sentence
    if gap:
        if sentence.count("...") != 1:
            problems.append(f"sentence {sentence!r} needs exactly one '...'")
        else:
            answers = []
            if t == "choice" and isinstance(it.get("options"), list) and isinstance(it.get("answer"), int) \
                    and 0 <= it["answer"] < len(it["options"]):
                answers = [it["options"][it["answer"]]]
            elif t == "type" and isinstance(it.get("answer"), list):
                answers = [x for x in it["answer"] if isinstance(x, str)]
            for ans in answers:
                got = gap_fill_ok(sheet, sentence, ans, loose=(t == "type"))  # typed: either apostrophe
                if got is None:
                    problems.append(f"{fill_gap(sentence, ans)!r} (the gap filled with {ans!r}) is not a line side of BRON.md")
                else:
                    partner_of = sheet.loose_original.get(sheet_norm(got, True), got)

    # Options and typed answers.
    if t == "choice" and isinstance(it.get("options"), list):
        for o in it["options"]:
            if not isinstance(o, str):
                continue
            if gap:
                if not sheet.has_fragment(o):
                    problems.append(f"option {o!r} is not text from BRON.md")
            elif not sheet.has(o):
                problems.append(f"option {o!r} is not a line side of BRON.md")
    if t == "type" and isinstance(it.get("answer"), list) and not gap:
        for a in it["answer"]:
            if isinstance(a, str) and not sheet.has_loose(a):
                problems.append(f"typed answer {a!r} is not a line side of BRON.md")

    # The prompt: a fixed wrapper around sheet text.
    prompt = it.get("prompt")
    if is_text(prompt):
        meaning = None
        base = prompt
        if MEANING in prompt:
            base, meaning = prompt.split(MEANING, 1)
        ok, q = match_prompt(base)
        if DOUBLE_MARK.search(base):
            problems.append(f"prompt {prompt!r} has a doubled end mark after the closing quote: the quoted text already ends in a mark, so the wrapper must not add one")
        elif not ok:
            problems.append(f"prompt {prompt!r} is not one of the fixed wrappers (PROMPT_WRAPPERS in validate.py)")
        elif q is not None and not sheet.has(q):
            problems.append(f"prompt text {q!r} is not a line side of BRON.md")
        if meaning is not None:
            if not sheet.has(meaning):
                problems.append(f"'Het betekent: {meaning}' is not a line side of BRON.md")
            elif partner_of is not None and sheet_norm(meaning) not in sheet.partners(partner_of):
                problems.append(f"'Het betekent: {meaning}' is not the sheet meaning of {partner_of!r}")
    problems += check_sheet_explain(sheet, it)
    return [f"{where}: {p}" for p in problems]


def check_sheet_lesson(sheet, where, lesson):
    for n, page in enumerate((lesson or {}).get("pages") or []):
        errors.extend(check_sheet_page(sheet, where, n, page))
        reverse_ok = str(page.get("text", "")).startswith("Nu andersom.")
        for ex in page.get("examples") or []:
            for key in ("good", "bad"):
                if key not in ex:
                    continue
                text = str(ex.get(key, ""))
                for side in text.split(" = "):
                    if not sheet.has(side):
                        err(f"{where} lesson page {n}", f"example {key} {side!r} is not a line side of BRON.md")
                if " = " in text:
                    a, b = text.split(" = ", 1)
                    pairs = [(sheet_norm(x), sheet_norm(y)) for x, y in sheet.lines]
                    if reverse_ok:  # only the 'Nu andersom' page may show Nederlands = Engels
                        pairs += [(y, x) for x, y in pairs]
                    if (sheet_norm(a), sheet_norm(b)) not in pairs:
                        err(f"{where} lesson page {n}", f"example {key} {text!r} is not a BRON.md line in BRON.md order (English = Nederlands, as on the sheet)")


def check_sheet_topic(folder, name, data, sheet):
    for it in data.get("items") or []:
        errors.extend(check_sheet_item(sheet, f"{name} item {it.get('id')}", it))
    check_sheet_lesson(sheet, name, data.get("lesson"))


def main(folder):
    folder = Path(folder)
    mod = json.loads((folder / "module.json").read_text(encoding="utf-8"))
    levels = mod.get("levels") or []
    for key in ("id", "title", "subject", "language"):
        if not is_text(mod.get(key)):
            err("module.json", f"missing '{key}'")

    sheet = Sheet(folder) if (folder / "BRON.md").exists() else None
    ids = Counter()
    module_seen = {}  # (prompt, sentence) -> where it first appeared
    pool = {}  # topic -> list of items
    for topic in mod.get("topics", []):
        path = folder / f"{topic}.json"
        if not path.exists():
            err(path.name, "topic file is missing")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            err(path.name, f"not valid JSON: {e}")
            continue
        if data.get("id") != topic:
            err(path.name, f"id {data.get('id')!r} does not match the file name")
        if not is_text(data.get("title")):
            err(path.name, "missing 'title'")
        check_lesson(path.name, data.get("lesson"))
        if sheet is not None:
            check_sheet_topic(folder, path.name, data, sheet)
        elif topic == SHEET_TOPIC:
            err(path.name, "a blad topic needs a BRON.md with the sheet text (decision 127)")
        items = data.get("items") or []
        seen_q = set()
        for n, it in enumerate(items):
            where = f"{path.name} item {it.get('id', n)}"
            ids[it.get("id")] += 1
            check_item(where, it, levels)
            q = (it.get("prompt"), it.get("sentence"), json.dumps(it.get("words"), ensure_ascii=False), json.dumps(it.get("options"), ensure_ascii=False))
            if q in seen_q:
                err(where, "same question appears twice in this topic")
            seen_q.add(q)
            sentence = identity_of(it)
            if sentence:
                key = (it.get("prompt"), sentence)
                if key in module_seen:
                    err(where, f"same prompt and sentence as {module_seen[key]}")
                else:
                    module_seen[key] = it.get("id", n)
        per_level = Counter(it.get("level") for it in items)
        for lv in levels:
            if per_level[lv] < MIN_ITEMS_PER_LEVEL:
                err(path.name, f"only {per_level[lv]} items at level {lv}, need {MIN_ITEMS_PER_LEVEL}")
        pool[topic] = items

    for i, c in ids.items():
        if c > 1:
            err("module", f"id {i!r} is used {c} times")

    for ex in mod.get("exams", []):
        w = f"exam {ex.get('id')}"
        mix = ex.get("mix") or {}
        total = sum(mix.values())
        for topic, weight in mix.items():
            if topic not in pool:
                err(w, f"mix names unknown topic {topic!r}")
                continue
            need = -(-ex.get("questionCount", 0) * weight // total)
            have = sum(1 for it in pool[topic] if it.get("level") in ex.get("levels", []))
            if have < need:
                err(w, f"topic {topic} has {have} items at the exam levels, needs {need}")

    total_items = sum(len(v) for v in pool.values())
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} problem(s) in {total_items} items.")
        sys.exit(1)
    print(f"OK: {len(pool)} topics, {total_items} items, {len(mod.get('exams', []))} exams.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
