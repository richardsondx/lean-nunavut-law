#!/usr/bin/env python3
"""Generate the Nunavut structure and reference model from extracted PDF text.

Pipeline: data/official-inventory.json + data/pdf-map/verified-sample-*.json
give the instrument list and the official PDF for each language.
data/pdf-map/cache-manifest.json gives the cached raw PDF per record.
src-data/extracted/<lang>/<slug>.txt is the layout-preserving extraction
made by tools/pdf_extract.py. Instruments whose English and French PDFs
are the same bilingual file are parsed from column-split text made with
pdftotext crop boxes (src-data/split/), because the flattened layout text
interleaves the two language columns line by line.

Output: src-data/cache.json (one record per instrument per language),
NunavutLaw/Index.lean (chapter index per language), Gen/*.lean shards
that kernel-prove the exact fault lists against NunavutLaw/Basic.lean,
and results/ (counts.json and the fault CSV files).

Model rules honoured here (see MODEL.md):
- The table of contents is not structure. Section starts must be
  left-anchored numbered lines, which contents entries are not.
- A section identity is (context, label). Part, division and schedule
  headings set the context. Numbering restarts stay distinct.
- Amendment citation lines and front matter are not body references.
- A failed or empty extraction is recorded as a failure, never as an
  empty instrument.
"""
from __future__ import annotations

import csv
import json
import pathlib
import re
import subprocess
import sys
import unicodedata
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_DIR = ROOT / "data" / "pdf-map"
EXTRACTED = ROOT / "src-data" / "extracted"
SPLIT = ROOT / "src-data" / "split"
RAW = ROOT / "src-data" / "raw"

# ---------------------------------------------------------------- text utils

def slug_of(url: str) -> str:
    return urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]


def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("’", "'").replace("`", "'")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^(the|la|le|les|du|de la|des)\s+", "", s)
    return s


SMALL_WORDS = {"of", "the", "and", "to", "a", "an", "for", "in", "on", "sur", "sous", "de", "la",
               "le", "les", "des", "du", "et", "à", "au", "aux", "d", "l"}


def smart_title(t: str) -> str:
    words = t.split(" ")
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if i > 0 and lw in SMALL_WORDS:
            out.append(lw)
        else:
            out.append(w[:1].upper() + w[1:].lower() if w else w)
    return " ".join(out)


def clean_title(raw: str) -> str:
    t = raw.strip()
    t = re.sub(r",?\s*(Official\s+)?Consolidation of\s*$", "", t, flags=re.I)
    t = re.sub(r",?\s*Codification( officielle)?( de| du| des| d')?\s*$", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    if t.isupper():
        t = smart_title(t)
    return t


def fr_title_from_text(text: str) -> str | None:
    """Best French title candidate from a French PDF's first page."""
    lines = [ln.strip() for ln in text.split("\n")[:60]]
    cands = []
    for i, ln in enumerate(lines):
        if not ln.isupper():
            continue
        m = re.search(r"\b(LOI|RÈGLEMENT|CODE|DÉCRET|ARRÊTÉ|RÈGLES|ORDONNANCE)\b.*$", ln)
        if m and 12 <= len(m.group(0)) <= 90 and "ÉDICTÉE" not in ln \
                and "MODIFIÉE" not in ln and "VERTU" not in ln:
            cand = m.group(0)
            if i + 1 < len(lines) and lines[i + 1] and lines[i + 1].isupper() \
                    and not re.match(r"^(C\.S\.|L\.C\.|S\.|R\.|L\.T\.|MODIFIÉE|AS |IN FORCE|EN VIGUEUR)", lines[i + 1]) \
                    and len(lines[i + 1]) < 80:
                cand = cand + " " + lines[i + 1]
            cands.append(cand)
    if not cands:
        return None
    best = max(cands, key=len)
    return smart_title(re.sub(r"\s+", " ", best).strip(" ,"))


# ---------------------------------------------------------------- chapters

CH_PATTERNS = [
    r"C\.S\.Nu\.,?\s*c\.\s*[A-Z]-\d+",
    r"L\.C\.Nun\.,?\s*ch\.\s*[A-Z]-\d+",
    r"S\.Nu\.\s*\d{4},\s*c\.\s*\d+",
    r"L\.Nu\.\s*\d{4},\s*ch\.\s*\d+",
    r"S\.N\.W\.T\.\s*\d{4},\s*c\.\s*\d+",
    r"L\.T\.N\.-O\.\s*\d{4},\s*ch\.\s*\d+",
    r"R\.S\.N\.W\.T\.\s*1988,\s*c\.\s*[A-Z]-\d+(?:\(Supp\.\))?",
    r"R\.S\.N\.W\.T\.\s*1988,\s*c\.\s*\d+(?:\(Supp\.\))?",
    r"R\.R\.N\.W\.T\.\s*1990,\s*c\.\s*[A-Z]-\d+",
    r"R\.R\.T\.N\.-O\.\s*1990,\s*ch\.\s*[A-Z]-\d+",
    r"R-\d{2,3}-\d{2}",
]


def find_chapter(text: str, pdf_name: str) -> str:
    head = text[:4000]
    best = None
    for pat in CH_PATTERNS:
        m = re.search(pat, head)
        if m and (best is None or m.start() < best.start()):
            best = m
    if best:
        return re.sub(r"\s+", "", best.group(0))
    return pathlib.Path(pdf_name).stem


# ---------------------------------------------------------------- parsing

SECTION_RE = re.compile(r"^ {0,14}(\d+(?:\.\d+)*)\.\s+(\S.*)$")
SECTION_BARE_RE = re.compile(r"^ {0,14}(\d+(?:\.\d+)*)\.\s*$")
# Older consolidations print the heading in a left column and the section
# number after it: "Definitions   1. In this Act,". The heading is at most
# five letter-only words inside the first 24 columns, and the number is
# followed by a dot and text. Contents lines give the number with no dot.
MARGIN_RE = re.compile(r"^(.{0,24}?)(\d+(?:\.\d+)*)\.\s+(\S.*)$")


def margin_match(line: str):
    m = MARGIN_RE.match(line)
    if not m:
        return None
    prefix = m.group(1).strip()
    if prefix:
        toks = prefix.split()
        if len(toks) > 5 or not all(re.fullmatch(r"[A-Za-zÀ-ÿ'’\-]+", t) for t in toks):
            return None
        if not toks[0][0].isupper():
            return None  # headings are capitalized; "l’article 6." is prose
        if any(t.lower() in ("l’article", "article", "section", "paragraphe",
                             "subsection", "alinéa") for t in toks):
            return None
    rest = m.group(3)
    if rest[0] == "(" and not (len(rest) > 1 and rest[1].isdigit()):
        return None  # a gloss like "(applicant)", not a subsection start
    if not (rest[0].isupper() or rest[0] in '0123456789("“«'):
        return None
    return m
PART_RE = re.compile(r"^\s*(?:PART|PARTIE)\s+(\d+|[IVX]+)\b\s*(?:[—\-–].*)?$", re.I)
DIV_RE = re.compile(r"^\s*DIVISION\s+([A-Z])\b", re.I)
# French consolidations print some divisions as SECTION A, SECTION B.
DIV_FR_RE = re.compile(r"^\s*SECTION\s+([A-Z])\b\s*(?:[—\-–].*)?$")
SCH_RE = re.compile(r"^\s*(?:SCHEDULE|ANNEXE)\s+([A-Z0-9]+)?\s*(?:\(.*\))?\s*$", re.I)
FORM_RE = re.compile(r"^\s*(?:FORM|FORMULE)\s+(\d+|[A-Z])\b")
CITATION_LINE_RE = re.compile(
    r"^\s*(S\.Nu\.|S\.N\.W\.T\.|R\.S\.N\.W\.T\.|C\.S\.Nu\.|L\.C\.Nun\.|L\.T\.N\.-O\.|"
    r"R\.R\.N\.W\.T\.|R\.R\.T\.N\.-O\.|L\.Nu\.)\s*\d{4}")
SS_RE = re.compile(r"^\s*\((\d+(?:\.\d+)?)\)\s")
PARA_RE = re.compile(r"^\s*\(([a-z])\)\s")
ROMAN_RE = re.compile(r"^\s*\(([ivx]{1,4})\)\s")
FR_PARA_RE = re.compile(r"^\s*([a-z])\)\s")
DEF_RE = re.compile(r"^\s*[\"“«]\s*([^\"”»]{2,60}?)\s*[\"”»](?:\s+\S|\s*$)")


def parse_text(text: str, lang: str) -> list[dict]:
    """Return sections: {context, label, subdivisions, text}."""
    sections: list[dict] = []
    ctx = "body"
    part = None
    started = False
    cur = None
    entered: dict[str, int] = {}
    sections_at_last_heading = 0

    def enter(base: str) -> str:
        nonlocal sections_at_last_heading
        done = len(sections) + (1 if cur is not None else 0)
        if base in entered and done > sections_at_last_heading:
            entered[base] += 1
        else:
            entered.setdefault(base, 1)
        sections_at_last_heading = done
        n = entered[base]
        return base if n == 1 else f"{base}#{n}"

    def flush():
        nonlocal cur
        if cur is not None:
            sections.append(cur)
            cur = None

    for raw_line in text.split("\n"):
        line = raw_line.replace("\f", "")
        stripped = line.strip()
        # context headings: only after the body has started, so the
        # table of contents cannot set the context of the first sections.
        if started:
            m = PART_RE.match(line)
            if m and len(stripped) < 70:
                part = m.group(1)
                ctx = enter(f"part:{part}")
                continue
            m = DIV_RE.match(line)
            if m and part is not None and len(stripped) < 70:
                ctx = enter(f"part:{part}/division:{m.group(1)}")
                continue
            if lang == "fr" and part is not None:
                m = DIV_FR_RE.match(line)
                if m and len(stripped) < 70:
                    ctx = enter(f"part:{part}/division:{m.group(1)}")
                    continue
            m = SCH_RE.match(line)
            if m:
                ctx = enter(f"sch:{m.group(1) or ''}")
                continue
            m = FORM_RE.match(line)
            if m and len(stripped) < 70:
                ctx = enter(f"form:{m.group(1)}")
                continue
        m = SECTION_RE.match(line) or SECTION_BARE_RE.match(line)
        if not m:
            mm = margin_match(line)
            if mm:
                m = mm
        if m:
            label = m.group(1) if m.re is SECTION_RE or m.re is SECTION_BARE_RE else m.group(2)
            gi = 2 if m.re is SECTION_RE else (3 if m.re is MARGIN_RE else 0)
            rest = m.group(gi) if gi and (m.lastindex or 0) >= gi and m.group(gi) else ""
            if rest and rest[0].islower():
                m = None  # a wrapped prose line, not a section start
            if m and re.match(r"(S\.Nu\.|R\.S\.N\.W\.T\.|C\.S\.Nu\.|L\.C\.Nun\.)", rest):
                m = None  # a page footer: page number plus chapter
        if m:
            flush()
            first = rest
            cur = {"context": ctx, "label": label, "subdivisions": [],
                   "text_lines": [first]}
            started = True
            # the first subsection or paragraph can sit on the section line
            m2 = re.match(r"\((\d+(?:\.\d+)?)\)\s", first)
            if m2:
                tok = f"({m2.group(1)})"
                cur["subdivisions"].append(tok)
                cur["_ss"] = tok
            continue
        if cur is None:
            continue
        cur["text_lines"].append(line)
        # subdivisions
        subs = cur["subdivisions"]
        m = SS_RE.match(line)
        if m:
            tok = f"({m.group(1)})"
            if tok not in subs:
                subs.append(tok)
            cur["_ss"] = tok
            continue
        m = ROMAN_RE.match(line)
        if m and len(m.group(1)) > 1:
            base = cur.get("_par") or cur.get("_ss")
            tok = f"{base}({m.group(1)})" if base else f"({m.group(1)})"
            if tok not in subs:
                subs.append(tok)
            continue
        m = PARA_RE.match(line) if lang == "en" else None
        if m:
            letter = m.group(1)
            base = cur.get("_ss")
            # a single roman letter under a paragraph is a subclause,
            # not a new paragraph: (1)(c)(i), not (1)(i) then (1)(i)(ii)
            if letter in "ivx" and cur.get("_par"):
                tok = f"{cur['_par']}({letter})"
                if tok not in subs:
                    subs.append(tok)
                continue
            tok = f"{base}({letter})" if base else f"({letter})"
            if tok not in subs:
                subs.append(tok)
            cur["_par"] = tok
            continue
        if lang == "fr":
            m = FR_PARA_RE.match(line)
            if m and len(line) - len(line.lstrip()) >= 4:
                base = cur.get("_ss")
                tok = f"{base}({m.group(1)})" if base else f"({m.group(1)})"
                if tok not in subs:
                    subs.append(tok)
                cur["_par"] = tok
                continue
        m = ROMAN_RE.match(line)
        if m:
            base = cur.get("_par") or cur.get("_ss")
            tok = f"{base}({m.group(1)})" if base else f"({m.group(1)})"
            if tok not in subs:
                subs.append(tok)
            continue
        m = DEF_RE.match(line)
        if m:
            term = m.group(1).strip().lower()
            if 1 < len(term) <= 60:
                cur.setdefault("_defs", []).append(f"def:{term}")
            continue
    flush()
    for s in sections:
        defs = s.pop("_defs", [])
        if len(defs) >= 3:
            seen = set(s["subdivisions"])
            for d in defs:
                if d not in seen:
                    s["subdivisions"].append(d)
                    seen.add(d)
        s.pop("_ss", None)
        s.pop("_par", None)
        s["text"] = "\n".join(s.pop("text_lines"))
    return sections


# ---------------------------------------------------------------- references

NAMED_TAIL = re.compile(
    r"of the\s+([A-Z][A-Za-zÀ-ÿ'’\-]+(?:\s+[A-Za-zÀ-ÿ'’\-]+){0,8}?\s+"
    r"(?:Act|Regulations|Regulation|Code|Rules|Order|Bylaw|Ordinance))")
FR_NAMED_TAIL = re.compile(
    r"d(?:e la|u|es)\s+([A-ZÀ-Þ][A-Za-zÀ-ÿ'’\-]+(?:\s+[A-Za-zÀ-ÿ'’\-]+){0,8}?)"
    r"(?=\s*(?:,|;|\)|\.|\s+et\s|\s+ou\s|$))")


def _join_section_text(section: dict) -> str:
    lines = []
    for line in section["text"].split("\n"):
        if CITATION_LINE_RE.match(line):
            continue
        if "À jour au" in line or "Current to:" in line:
            continue  # a running header line, not provision text
        lines.append(line)
    text = re.sub(r"\s+", " ", " ".join(lines)).strip()
    # References in related-provisions and historical-note blocks belong
    # to the instrument those blocks name, not to this one. Cut them.
    for marker in ("RELATED PROVISIONS", "HISTORICAL NOTE",
                   "PROVISIONS CONNEXES", "NOTE HISTORIQUE"):
        idx = text.upper().find(marker)
        if idx > 0:
            text = text[:idx].rstrip()
    return text


STATUTE_WORDS = ("Act", "Loi", "Code", "Regulations", "Regulation",
                 "Règlement", "Rules", "Règles", "Order", "Ordinance",
                 "Bylaw", "Décret", "Arrêté")


def valid_instrument_name(name: str) -> bool:
    """A captured instrument name, not a sentence fragment."""
    if len(name) < 4:
        return False
    # A name that ends in a statute word may run long (Legislative
    # Assembly and Executive Council Act). Other captures are capped.
    if len(name) > 45 and not (len(name) <= 64
                               and name.rsplit(" ", 1)[-1] in STATUTE_WORDS):
        return False
    low = " " + name.lower() + " "
    for bad in (" under ", " appointed ", " established ", " referred ",
                " means ", " this act", " present act",
                " ont été", " sont ", " est ", " énoncés",
                " are ", " is ", " was ", " were ", " has ", " have ",
                " comes ", " set out", " into force", " on the day",
                " shall ", " may ", " must ", " when ", " where ",
                " peut", " qui ", " lorsque",
                " responsible for ", " or otherwise ", " à moins",
                " subject to the ", " regarding compliance "):
        if bad in low:
            return False
    # "Loi sur l' Renonciation": an apostrophe, a space, and a capital
    # means a heading was glued into the capture.
    if re.search(r"[lL]['’]\s+[A-ZÀ-Þ]", name):
        return False
    # A name cannot end in a single letter. That is a paragraph
    # label, not part of a title ("Loi sur l' b").
    last = name.rsplit(" ", 1)[-1].strip("'’")
    if len(last) <= 1:
        return False
    return True


def trim_fr_name(name: str) -> str:
    """Cut a French capture where the next citation begins."""
    name = re.sub(r"\s+", " ", name)
    name = re.split(r",\s+(?=(?:de\s+)?l['’])", name)[0]
    return name.rstrip(", ").strip()


def range_labels(a: str, b: str) -> list[str]:
    """Labels covered by a range a to b. Endpoints may be decimal
    (66 to 67.2). Whole numbers between the endpoints are included."""
    fa, fb = float(a), float(b)
    if fb < fa or fb - fa > 60:
        return []
    labels = [a]
    n = int(fa) + 1 if float(int(fa)) == fa else int(fa) + 1
    while n < fb:
        labels.append(str(n))
        n += 1
    if b != a:
        labels.append(b)
    return labels


def extract_refs_en(section: dict, parent_act: bool = False) -> list[tuple[str, str]]:
    """Return (kind, payload) refs: internal label, or external name."""
    text = _join_section_text(section)
    out = []
    # ranges first: sections 5 to 9 / sections 5 and 6. A range that
    # names another Act is an external reference to that Act, not a
    # set of internal references.
    def range_tail_external(tail: str):
        nm = re.match(r"\s+of the\s+([A-Z][A-Za-zÀ-ÿ'’,\-]+(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,8}?\s+(?:Act|Regulations|Regulation|Code|Rules|Order|Bylaw|Ordinance))\b", tail)
        if nm and valid_instrument_name(nm.group(1)):
            return nm.group(1)
        return None

    def emit_labels(labels, tail):
        if parent_act and re.match(r"\s+(?:\d{1,4}\s+)?of the Act\b", tail):
            for lab in labels:
                out.append(("external", "the Act"))
            return
        ext = range_tail_external(tail)
        if ext:
            out.append(("external", ext))
            return
        for lab in labels:
            out.append(("internal", lab))

    def repl_compound2(m):  # sections A and B to C
        labels = [m.group(1)] + range_labels(m.group(2), m.group(3))
        emit_labels(labels, text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\bsections\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)"
                  r"\s+to\s+(\d+(?:\.\d+)?)\b",
                  repl_compound2, text, flags=re.I)

    def repl_compound1(m):  # sections A to B and C
        labels = range_labels(m.group(1), m.group(2)) + [m.group(3)]
        emit_labels(labels, text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\bsections\s+(\d+(?:\.\d+)?)\s+to\s+(\d+(?:\.\d+)?)"
                  r"\s+and\s+(\d+(?:\.\d+)?)\b",
                  repl_compound1, text, flags=re.I)

    def repl_range(m):
        emit_labels(range_labels(m.group(1), m.group(2)),
                    text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\bsections\s+(\d+(?:\.\d+)?)\s+to\s+(\d+(?:\.\d+)?)\b",
                  repl_range, text, flags=re.I)

    def repl_and(m):
        emit_labels([m.group(1), m.group(2)],
                    text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\bsections\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)\b",
                  repl_and, text, flags=re.I)
    for m in re.finditer(
            r"\b(?:section|subsection|paragraph|subparagraph|clause)\s+"
            r"(\d+(?:\.\d+)*)(?:\((\d+(?:\.\d+)?)\))?(?:\(([a-z])\))?", text):
        label = m.group(1)
        tail = text[m.end():m.end() + 90]
        for _ in range(3):
            tail = re.sub(r"^(?:\s*(?:or|and|,)\s*(?:\d+(?:\.\d+)?)?"
                          r"(?:\([^)]*\))?\s*)", " ", tail)
        nm = re.match(r"\s+of the\s+([A-Z][A-Za-zÀ-ÿ'’,\-]+(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,8}?\s+(?:Act|Regulations|Regulation|Code|Rules|Order|Bylaw|Ordinance))\b", tail)
        if re.match(r"\s+of this\s+(Act|Regulations|Regulation|Code|Rules|Order)\b", tail):
            out.append(("internal", label))
        elif nm and valid_instrument_name(nm.group(1)):
            out.append(("external", nm.group(1)))
        elif re.match(r"\s+(?:\d{1,4}\s+)?of the\s+Act\b", tail):
            out.append(("external", "the Act"))
        elif re.match(r"\s+(?:\d{1,4}\s+)?of the federal Act\b", tail):
            out.append(("external", "the federal Act"))
        elif re.match(r"\s+of the\s+regulations\b", tail, re.I):
            out.append(("external", "the regulations"))
        else:
            out.append(("internal", label))
    # bare named-instrument mentions: "appointed under the Vital
    # Statistics Act", "in the Securities Act"
    for m in re.finditer(
            r"\b(?:under|in|of) the\s+([A-Z][A-Za-zÀ-ÿ'’,\-]+"
            r"(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,8}?\s+"
            r"(?:Act|Regulations|Regulation|Code|Rules|Order|Bylaw))\b", text):
        name = m.group(1)
        if name.lower().startswith(("this ", "that ")):
            continue
        if not valid_instrument_name(name):
            continue
        out.append(("external", name))
    return out


def extract_refs_fr(section: dict, parent_act: bool = False) -> list[tuple[str, str]]:
    text = _join_section_text(section)
    out = []

    def bare_parent_law(tail: str) -> bool:
        return parent_act and re.match(r"\s+(?:\d{1,4}\s+)?de la Loi\b", tail) \
            and re.match(r"\s+(?:\d{1,4}\s+)?de la Loi sur", tail) is None

    def emit_labels_fr(labels, tail):
        if bare_parent_law(tail):
            for lab in labels:
                out.append(("external", "la loi"))
            return
        nm = re.match(r"\s+d(?:e la|u)\s+((?:Loi|Règlement|Code|Règles|Décret|Arrêté|Charte)\s+[A-Za-zÀ-ÿ'’,\-]+(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,6})", tail)
        if nm and valid_instrument_name(trim_fr_name(nm.group(1))):
            out.append(("external", trim_fr_name(nm.group(1))))
            return
        for lab in labels:
            out.append(("internal", lab))

    def repl_compound2_fr(m):  # articles A et B à C
        labels = [m.group(1)] + range_labels(m.group(2), m.group(3))
        emit_labels_fr(labels, text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\barticles\s+(\d+(?:\.\d+)?)\s+et\s+(\d+(?:\.\d+)?)"
                  r"\s+à\s+(\d+(?:\.\d+)?)\b",
                  repl_compound2_fr, text, flags=re.I)

    def repl_compound1_fr(m):  # articles A à B et C
        labels = range_labels(m.group(1), m.group(2)) + [m.group(3)]
        emit_labels_fr(labels, text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\barticles\s+(\d+(?:\.\d+)?)\s+à\s+(\d+(?:\.\d+)?)"
                  r"\s+et\s+(\d+(?:\.\d+)?)\b",
                  repl_compound1_fr, text, flags=re.I)

    def repl_range(m):
        emit_labels_fr(range_labels(m.group(1), m.group(2)),
                       text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\barticles\s+(\d+(?:\.\d+)?)\s+à\s+(\d+(?:\.\d+)?)\b",
                  repl_range, text, flags=re.I)

    def repl_and(m):
        emit_labels_fr([m.group(1), m.group(2)],
                       text[m.end():m.end() + 90])
        return " "
    text = re.sub(r"\barticles\s+(\d+(?:\.\d+)?)\s+et\s+(\d+(?:\.\d+)?)\b",
                  repl_and, text, flags=re.I)
    for m in re.finditer(
            r"\b(?:article|paragraphe|alinéa)\s+"
            r"(\d+(?:\.\d+)*)(?:\((\d+(?:\.\d+)?)\))?(?:\(([a-z])\))?", text):
        label = m.group(1)
        tail = text[m.end():m.end() + 90]
        for _ in range(3):
            tail = re.sub(r"^(?:\s*(?:ou|et|,)\s*(?:\d+(?:\.\d+)?)?"
                          r"(?:\([^)]*\))?\s*)", " ", tail)
        if re.match(r"\s+d(?:e la présente loi|u présent règlement|e la présente loi|u présent|e la présente)\b", tail):
            out.append(("internal", label))
        elif re.match(r"\s+(?:\d{1,4}\s+)?de la\s+(Loi|loi)\b(?!\s+sur)", tail):
            out.append(("external", "la loi"))
        else:
            nm = re.match(r"\s+d(?:e la|u)\s+((?:Loi|Règlement|Code|Règles|Décret|Arrêté|Charte)\s+[A-Za-zÀ-ÿ'’,\-]+(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,6})", tail)
            if nm and ("sur" in nm.group(1) or "de" in nm.group(1)) \
                    and valid_instrument_name(trim_fr_name(nm.group(1))):
                out.append(("external", trim_fr_name(nm.group(1))))
            else:
                out.append(("internal", label))
    # bare named-instrument mentions: "en application de la Loi sur ..."
    for m in re.finditer(
            r"\b(?:de la|du|des)\s+((?:Loi|Règlement|Code|Charte)\s+"
            r"(?:sur|de|des|du)\s+[A-Za-zÀ-ÿ'’,\-]+"
            r"(?:\s+[A-Za-zÀ-ÿ'’,\-]+){0,5})", text):
        if valid_instrument_name(trim_fr_name(m.group(1))):
            out.append(("external", trim_fr_name(m.group(1))))
    return out


# ---------------------------------------------------------------- bilingual split

EN_WORDS = (" the ", " and ", " section ", " subsection ", " act ", " regulations ")
FR_WORDS = (" le ", " la ", " les ", " des ", " article ", " paragraphe ", " loi ", " règlement ")


def page_language(page: str) -> str:
    low = " " + re.sub(r"\s+", " ", page.lower()) + " "
    en = sum(low.count(w) for w in EN_WORDS)
    fr = sum(low.count(w) for w in FR_WORDS)
    if en >= 3 and en > 2 * fr:
        return "en"
    if fr >= 3 and fr > 2 * en:
        return "fr"
    if en >= 3 and fr >= 3:
        return "mixed"
    return "sparse"


def bilingual_texts(pdf_path: pathlib.Path, slug: str,
                    full_text: str) -> tuple[str, str]:
    """Split a bilingual PDF's text into (en_text, fr_text).

    Two layouts occur. Some PDFs print English and French on separate
    pages. Others print them in two columns on the same page. Page
    language scoring separates the first kind. The second kind falls
    back to a column split with pdftotext crop boxes.
    """
    pages = full_text.split("\f")
    langs = [page_language(p) for p in pages]
    marked = [l for l in langs if l in ("en", "fr")]
    if len(marked) >= 4 and "en" in langs and "fr" in langs:
        # Assemble page by page. A page in one language goes whole to
        # that language. A mixed page is two-column: take its halves
        # from the column split. A sparse page (a cover, a fee table)
        # carries few marker words: it belongs to the language block
        # around it, so it inherits the nearest marked page's
        # language and goes whole to that side.
        en_half, fr_half = split_texts(pdf_path, slug)
        en_hp = en_half.split("\f")
        fr_hp = fr_half.split("\f")
        aligned = len(en_hp) == len(pages) and len(fr_hp) == len(pages)

        def nearest_lang(i: int) -> str:
            for j in range(i - 1, -1, -1):
                if langs[j] in ("en", "fr"):
                    return langs[j]
            for j in range(i + 1, len(pages)):
                if langs[j] in ("en", "fr"):
                    return langs[j]
            return "en"

        en_pages, fr_pages = [], []
        for i, (p, l) in enumerate(zip(pages, langs)):
            if l == "mixed":
                en_pages.append(en_hp[i] if aligned else p)
                fr_pages.append(fr_hp[i] if aligned else "")
            elif l == "sparse":
                accents = sum(p.count(c) for c in "éèàçêîôâù")
                low = " " + re.sub(r"\s+", " ", p.lower()) + " "
                if accents >= 2:
                    guess = "fr"
                elif any(w in low for w in (" the ", " and ", " of ", " by ", " to ")):
                    guess = "en"
                else:
                    guess = nearest_lang(i)
                if guess == "fr":
                    fr_pages.append(p)
                    en_pages.append("")
                else:
                    en_pages.append(p)
                    fr_pages.append("")
            elif l == "fr":
                fr_pages.append(p)
                en_pages.append("")
            else:
                en_pages.append(p)
                fr_pages.append("")
        return "\f".join(en_pages), "\f".join(fr_pages)
    return split_texts(pdf_path, slug)


def split_texts(pdf_path: pathlib.Path, slug: str) -> tuple[str, str]:
    """Split a bilingual two-column PDF into (en_text, fr_text)."""
    outdir = SPLIT
    en_out = outdir / "en" / f"{slug}.txt"
    fr_out = outdir / "fr" / f"{slug}.txt"
    if en_out.exists() and fr_out.exists():
        return en_out.read_text(encoding="utf-8"), fr_out.read_text(encoding="utf-8")
    info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True,
                          text=True, check=True).stdout
    m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
    width = float(m.group(1)) if m else 612.0
    half = int(width / 2)
    en_out.parent.mkdir(parents=True, exist_ok=True)
    fr_out.parent.mkdir(parents=True, exist_ok=True)
    for out, x in ((en_out, 0), (fr_out, half)):
        txt = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", "-layout",
             "-x", str(x), "-y", "0", "-W", str(half), "-H", "2000",
             str(pdf_path), "-"], capture_output=True, check=True).stdout
        out.write_bytes(txt)
    return en_out.read_text(encoding="utf-8"), fr_out.read_text(encoding="utf-8")


# ---------------------------------------------------------------- main build

def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def main() -> None:
    inventory = json.loads((ROOT / "data" / "official-inventory.json")
                           .read_text(encoding="utf-8"))["instruments"]
    rows = []
    for f in sorted(MAP_DIR.glob("verified-sample-*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    row_by_slug = {r[0]: r for r in rows}
    cache = json.loads((MAP_DIR / "cache-manifest.json").read_text(encoding="utf-8"))["records"]
    raw_by_key = {(r["instrument"], r["language"]): r for r in cache}
    sha_by_slug = {}
    for r in cache:
        sha_by_slug.setdefault(r["instrument"], {})[r["language"]] = r["sha256"]

    records = []
    failures = []
    for item in inventory:
        en_slug = slug_of(item["url"])
        row = row_by_slug.get(en_slug)
        if row is None:
            failures.append({"instrument": en_slug, "stage": "pdf-map",
                             "reason": "no verified PDF map row"})
            continue
        title_en = clean_title(item["title"])
        # French title comes from the French PDF cover text if present;
        # fall back to the English title.
        for lang in ("en", "fr"):
            key = (en_slug, lang)
            crec = raw_by_key.get(key)
            if crec is None:
                failures.append({"instrument": en_slug, "language": lang,
                                 "stage": "pdf-cache",
                                 "reason": "no cached PDF record"})
                continue
            raw_path = ROOT / crec["raw_file"]
            if not raw_path.is_file():
                failures.append({"instrument": en_slug, "language": lang,
                                 "stage": "pdf-cache",
                                 "reason": f"cached PDF missing on disk: {crec['raw_file']}"})
                continue
            shas = sha_by_slug.get(en_slug, {})
            bilingual = row[2] == row[3] or (
                shas.get("en") is not None and shas.get("en") == shas.get("fr"))
            txt_path = EXTRACTED / lang / f"{en_slug}.txt"
            if bilingual:
                full_path = EXTRACTED / "en" / f"{en_slug}.txt"
                if not full_path.is_file():
                    failures.append({"instrument": en_slug, "language": lang,
                                     "stage": "extraction",
                                     "reason": "extracted text file missing"})
                    continue
                full_text = full_path.read_text(encoding="utf-8")
                en_text, fr_text = bilingual_texts(raw_path, en_slug, full_text)
                text = en_text if lang == "en" else fr_text
            else:
                if not txt_path.is_file():
                    failures.append({"instrument": en_slug, "language": lang,
                                     "stage": "extraction",
                                     "reason": "extracted text file missing"})
                    continue
                text = txt_path.read_text(encoding="utf-8")
            if len(text.strip()) < 50:
                failures.append({"instrument": en_slug, "language": lang,
                                 "stage": "extraction",
                                 "reason": "the PDF has no extractable text layer; "
                                           "no OCR was used, so no text was taken from it"})
                continue
            sections = parse_text(text, lang)
            no_numbered = False
            if not sections:
                # pointer phrases are checked on the full text as well:
                # a column split can cut a line in half
                low = text.lower()
                if bilingual:
                    low = low + "\n" + full_text.lower()
                if len(text.strip()) < 300 or "may be found at" in low \
                        or "is available on the website" in low \
                        or "est disponible sur le site" in low \
                        or "may be obtained from" in low:
                    failures.append({"instrument": en_slug, "language": lang,
                                     "stage": "source",
                                     "reason": "the source PDF holds no instrument text; "
                                               "it points to another source (for example the "
                                               "federal consolidation of a federal Act)"})
                    continue
                if text.count("\f") <= 3 and "TABLE OF CONTENTS" not in text \
                        and "CONTENU" not in text:
                    # A short order with no numbered sections: one operative
                    # text, recorded with no sections and its references
                    # scanned from the whole text under a frontmatter site.
                    no_numbered = True
                    sections = [{"context": "frontmatter", "label": "0",
                                 "subdivisions": [], "text": text,
                                 "_frontmatter_only": True}]
                else:
                    failures.append({"instrument": en_slug, "language": lang,
                                     "stage": "parse",
                                     "reason": "no sections parsed from extracted text"})
                    continue
            chapter = find_chapter(text, row[2] if lang == "en" else row[3])
            title = title_en
            if lang == "fr":
                title = fr_title_from_text(text) or title_en
            whole_text = None
            if no_numbered:
                whole_text = sections[0]["text"]
                sections = []
            records.append({
                "slug": en_slug, "language": lang,
                "title": title,
                "chapter": chapter,
                "noNumberedSections": no_numbered,
                "_whole_text": whole_text,
                "inuit": bool(item.get("inuit")),
                "bilingual_pdf": bilingual,
                "sections": sections,
            })
            print(f"parsed {en_slug}:{lang} sections={len(sections)}", flush=True)

    # Title per language: use the other language's own cover title when the
    # record is French and a French inventory title exists is not available;
    # inventory holds one title per instrument, so both languages carry it.
    # Resolve external references against the same-language index.
    by_lang = {"en": [r for r in records if r["language"] == "en"],
               "fr": [r for r in records if r["language"] == "fr"]}
    for lang, recs in by_lang.items():
        chapters = [r["chapter"] for r in recs]
        title_index = {}
        title_tokens = []
        for i, r in enumerate(recs):
            title_index.setdefault(norm_name(r["title"]), i)
            title_tokens.append(set(norm_name(r["title"]).split()))

        def stem(toks):
            return {t[:-1] if len(t) > 3 and t.endswith("s") else t for t in toks}

        def resolve_name(payload: str):
            n = norm_name(payload)
            if n in title_index:
                return title_index[n]
            ptoks = stem(set(n.split()))
            if not ptoks:
                return None
            best, best_score = None, 0.0
            for i, ttoks in enumerate(title_tokens):
                if not ttoks:
                    continue
                score = len(ptoks & stem(ttoks)) / max(len(ptoks), 1)
                if score > best_score:
                    best, best_score = i, score
            return best if best_score >= 0.85 else None

        for r in recs:
            keys = [f"{s['context']}|{s['label']}" for s in r["sections"]]
            key_pos = {}
            label_pos = {}
            for i, k in enumerate(keys):
                key_pos.setdefault(k, i)
                label_pos.setdefault(k.split("|", 1)[1], []).append(i)
            internal, external = [], []
            ref_sources = r["sections"]
            if r.get("_whole_text"):
                ref_sources = [{"context": "frontmatter", "label": "0",
                                "text": r["_whole_text"]}]
            parent_act = any(k in r["slug"] for k in
                             ("regulation", "order", "rules", "bylaw", "tariff"))
            for s in ref_sources:
                site = f"{s['context']}:{s['label']}"
                refs = extract_refs_en(s, parent_act) if lang == "en" \
                    else extract_refs_fr(s, parent_act)
                for kind, payload in refs:
                    if kind == "internal":
                        target_key = f"{s['context']}|{payload}"
                        if target_key in key_pos:
                            pos = key_pos[target_key]
                        elif payload in label_pos:
                            # A bare section citation names a label, not a
                            # context. Resolve to the first section with
                            # that label when the citing context has none.
                            pos = label_pos[payload][0]
                            target_key = keys[pos]
                        else:
                            pos = len(keys)
                        internal.append({"site": site, "target": target_key,
                                         "position": pos})
                    else:
                        idx = resolve_name(payload)
                        if idx is not None:
                            external.append({"site": site,
                                             "target": chapters[idx],
                                             "position": idx})
                        else:
                            external.append({"site": site, "target": payload,
                                             "position": len(chapters)})
            r["internalRefs"] = internal
            r["externalRefs"] = external
            r["sectionKeys"] = keys

    (ROOT / "src-data").mkdir(exist_ok=True)
    cache_out = [{k: v for k, v in r.items() if not k.startswith("_")}
                 for r in records]
    (ROOT / "src-data" / "cache.json").write_text(
        json.dumps(cache_out, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "src-data" / "generation-failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2), encoding="utf-8")

    emit(records, by_lang, failures)
    print(json.dumps({"records": len(records), "failures": len(failures)}))


def faults_of(rec, chapters):
    keys = rec["sectionKeys"]
    fi = [(r["site"], r["target"]) for r in rec["internalRefs"]
          if not (r["position"] < len(keys) and keys[r["position"]] == r["target"])]
    fe = [(r["site"], r["target"]) for r in rec["externalRefs"]
          if not (r["position"] < len(chapters) and chapters[r["position"]] == r["target"])]
    return fi, fe


def emit(records, by_lang, failures):
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    # Index.lean
    idx_lines = ["-- Generated by tools/generate.py. Do not edit by hand.",
                 "import NunavutLaw.Basic", "", "namespace NunavutLaw", ""]
    for lang, var in (("en", "chaptersEN"), ("fr", "chaptersFR")):
        ch = [r["chapter"] for r in by_lang[lang]]
        idx_lines.append(f"def {var} : List String := "
                         f"[{', '.join(lean_str(c) for c in ch)}]")
        idx_lines.append("")
    idx_lines.append("end NunavutLaw")
    (ROOT / "NunavutLaw" / "Index.lean").write_text(
        "\n".join(idx_lines) + "\n", encoding="utf-8")

    gen_dir = ROOT / "Gen"
    gen_dir.mkdir(exist_ok=True)
    for old in gen_dir.glob("*.lean"):
        old.unlink()

    total_sections = total_subs = total_int = total_ext = 0
    fault_rows = {"internal": [], "external": [], "duplicates": [],
                  "named": [], "divergences": []}
    shard_count = 0
    for lang in ("en", "fr"):
        recs = by_lang[lang]
        chapters = [r["chapter"] for r in recs]
        chunks, cur, size = [], [], 0
        for i, r in enumerate(recs):
            est = len(json.dumps(r, ensure_ascii=False))
            if cur and size + est > 300_000:
                chunks.append(cur)
                cur, size = [], 0
            cur.append((i, r))
            size += est
        if cur:
            chunks.append(cur)
        for ci, chunk in enumerate(chunks, 1):
            shard_count += 1
            name = f"{lang}-{ci:02d}.lean"
            lines = [f"-- Generated shard {name} by tools/generate.py. Do not edit by hand.",
                     "import NunavutLaw.Basic", "import NunavutLaw.Index", "",
                     "set_option maxRecDepth 8192", "set_option maxHeartbeats 0", "",
                     "namespace NunavutLaw.Gen", ""]
            for i, r in chunk:
                gid = i + 1
                secs = ", ".join(
                    "{ context := %s, label := %s, subdivisions := [%s] }"
                    % (lean_str(s["context"]), lean_str(s["label"]),
                       ", ".join(lean_str(x) for x in s["subdivisions"]))
                    for s in r["sections"])
                def refs(rs):
                    return ", ".join(
                        "{ site := %s, target := %s, position := %d }"
                        % (lean_str(x["site"]), lean_str(x["target"]), x["position"])
                        for x in rs)
                lines.append(
                    f"def instr_{lang}_{gid} : Instrument := {{ slug := {lean_str(r['slug'])}, "
                    f"title := {lean_str(r['title'])}, "
                    f"language := Language.{'english' if lang == 'en' else 'french'}, "
                    f"chapter := {lean_str(r['chapter'])}, sections := [{secs}], "
                    f"internalRefs := [{refs(r['internalRefs'])}], "
                    f"externalRefs := [{refs(r['externalRefs'])}] }}")
                fi, fe = faults_of(r, chapters)
                def pairs(ps):
                    return "[" + ", ".join(f"({lean_str(a)}, {lean_str(b)})" for a, b in ps) + "]"
                lines.append(f"theorem instr_{lang}_{gid}_internal : internalFaults instr_{lang}_{gid} = {pairs(fi)} := by decide")
                lines.append(f"theorem instr_{lang}_{gid}_external : externalFaults {'chaptersEN' if lang == 'en' else 'chaptersFR'} instr_{lang}_{gid} = {pairs(fe)} := by decide")
                lines.append("")
                total_sections += len(r["sections"])
                total_subs += sum(len(s["subdivisions"]) for s in r["sections"])
                total_int += len(r["internalRefs"])
                total_ext += len(r["externalRefs"])
                for site, target in fi:
                    fault_rows["internal"].append([r["slug"], lang, site, target])
                for site, target in fe:
                    fault_rows["external"].append([r["slug"], lang, site, target])
                    if target not in chapters:
                        fault_rows["named"].append([r["slug"], lang, site, target])
                seen = {}
                for s in r["sections"]:
                    k = f"{s['context']}|{s['label']}"
                    seen[k] = seen.get(k, 0) + 1
                for k, n in seen.items():
                    if n > 1:
                        fault_rows["duplicates"].append([r["slug"], lang, k, str(n)])
            lines.append("end NunavutLaw.Gen")
            (gen_dir / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # divergences: section keys present in one language only, per instrument.
    # The occurrence suffix (#2, #3) on a repeated context is a parser
    # device, not a language difference, so it is stripped before comparing.
    def base_key(k: str) -> str:
        ctx, _, lab = k.partition("|")
        return re.sub(r"#\d+$", "", ctx) + "|" + lab
    en_by_slug = {r["slug"]: r for r in by_lang["en"]}
    fr_by_slug = {r["slug"]: r for r in by_lang["fr"]}
    for slug in sorted(set(en_by_slug) | set(fr_by_slug)):
        e = {base_key(k) for k in en_by_slug.get(slug, {}).get("sectionKeys", [])}
        f = {base_key(k) for k in fr_by_slug.get(slug, {}).get("sectionKeys", [])}
        for k in sorted(e - f):
            fault_rows["divergences"].append([slug, k, "en_only"])
        for k in sorted(f - e):
            fault_rows["divergences"].append([slug, k, "fr_only"])

    def write_csv(name, header, rows_):
        with open(results / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows_)
    # The named list holds each distinct cited name once, with its
    # fault count. The full row list is faults-external.csv.
    named_counts = {}
    for slug_, lang_, site_, target_ in fault_rows["named"]:
        named_counts.setdefault((target_, lang_), []).append((slug_, site_))
    named_rows = [[t, l, str(len(v)), v[0][0], v[0][1]]
                  for (t, l), v in sorted(named_counts.items())]
    write_csv("faults-internal.csv", ["instrument", "language", "site", "target"], fault_rows["internal"])
    write_csv("faults-external.csv", ["instrument", "language", "site", "target"], fault_rows["external"])
    write_csv("duplicates.csv", ["instrument", "language", "section_key", "occurrences"], fault_rows["duplicates"])
    write_csv("named-not-in-index.csv", ["target", "language", "fault_rows", "first_instrument", "first_site"], named_rows)
    write_csv("divergences.csv", ["instrument", "section_key", "present_in"], fault_rows["divergences"])

    counts = {
        "instruments": {
            "inventory": 618,
            "en": len(by_lang["en"]),
            "fr": len(by_lang["fr"]),
            "inuit_listed": sum(1 for r in by_lang["en"] if r["inuit"]),
        },
        "sections": total_sections,
        "sectionsByLang": {lang: sum(len(r["sections"]) for r in by_lang[lang])
                           for lang in ("en", "fr")},
        "subdivisions": total_subs,
        "internalRefs": total_int,
        "externalRefs": total_ext,
        "faults": {
            "internal": len(fault_rows["internal"]),
            "external": len(fault_rows["external"]),
            "namedNotInIndex": len(named_counts),
            "namedFaultRows": len(fault_rows["named"]),
            "duplicates": len(fault_rows["duplicates"]),
        },
        "divergences": len(fault_rows["divergences"]),
        "generationFailures": failures,
        "shards": shard_count,
    }
    (results / "counts.json").write_text(
        json.dumps(counts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
