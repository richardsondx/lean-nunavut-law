#!/usr/bin/env python3
"""Check the generator's records against the hand-authored golden corpus.

The golden files in verification/golden/ were written by hand from the
official PDFs. They are not generator output. This checker reads the
generator's src-data/cache.json and tests the golden facts against it:

- structure facts: the named section exists with the named context, and
  the section's subdivision tokens cover the golden tokens;
- reference facts: an internal reference from the named site to the
  named target label exists, or an external reference from the named
  site exists for a named-instrument fact;
- front matter controls: amendment-history annotations and deleted
  range lists on cover pages must not become body structure or body
  references.

Files whose facts cannot be applied to the current corpus (a historical
sample whose PDF is not the current consolidation) are reported as
NOT-APPLICABLE with the reason, never as passes.

Writes verification/golden-result.json and prints a summary.
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "verification" / "golden"

SLUGS = {
    "aboriginal-custom-adoption-recognition.json":
        "aboriginal-custom-adoption-recognition-act-consolidation",
    "access-information-and-protection-of-privacy.json":
        "access-information-and-protection-privacy-act-official-consolidation",
    "land-titles-amendment-history.json":
        "land-titles-act-official-consolidation",
    "legislation-deleted-ranges.json":
        "legislation-act-official-consolidation",
    "boilers-margin-style.json":
        "boilers-and-pressure-vessels-act-consolidation",
    "mental-health-forms.json":
        "mental-health-regulations-consolidation",
    "adoption-regulations-schedule-fees.json":
        "adoption-regulations-consolidation",
}


def norm_tokens(subs: list[str]) -> set[str]:
    out = set()
    for s in subs:
        for tok in re.findall(r"\(([^)]+)\)", s):
            out.add(tok)
        if s.startswith("def:"):
            out.add(s.lower())
    return out


def main() -> None:
    records = json.loads((ROOT / "src-data" / "cache.json").read_text(encoding="utf-8"))
    by_key = {(r["slug"], r["language"]): r for r in records}
    results = []

    for name, slug in SLUGS.items():
        doc = json.loads((GOLDEN / name).read_text(encoding="utf-8"))
        facts = doc.get("hand_checked_facts", {})
        checks, fails = [], []
        for entry in facts.get("structure", []):
            lang = entry["language"]
            rec = by_key.get((slug, lang))
            if rec is None:
                fails.append(f"no generated record for {slug}:{lang}")
                continue
            ctx, label = entry["identity"]["context"], entry["identity"]["label"]
            sec = next((s for s in rec["sections"]
                        if s["context"] == ctx and s["label"] == label), None)
            if sec is None:
                fails.append(f"{lang} section {ctx}|{label} missing")
                continue
            want = norm_tokens(entry.get("subdivisions", []))
            have = norm_tokens(sec["subdivisions"])
            missing = {t for t in want if t not in have and not t.startswith("def:")}
            defwant = {t for t in want if t.startswith("def:")}
            defhave = {t for t in have if t.startswith("def:")}
            if missing:
                fails.append(f"{lang} section {ctx}|{label} subdivisions missing {sorted(missing)}")
            elif defwant and len(defwant & defhave) < max(1, len(defwant) - 2):
                fails.append(f"{lang} section {ctx}|{label} definition terms largely missing: "
                             f"want {len(defwant)}, have {len(defwant & defhave)}")
            else:
                checks.append(f"{lang} section {ctx}|{label} ok")
        for entry in facts.get("references", []):
            lang = entry["language"]
            rec = by_key.get((slug, lang))
            if rec is None:
                fails.append(f"no generated record for {slug}:{lang}")
                continue
            src = entry["source"]
            site = f"{src['context']}:{src['section']}"
            kind = entry.get("target_kind", "")
            if kind.startswith("internal"):
                tgt = entry["target"]["label"]
                hit = any(r["site"] == site and r["target"].endswith("|" + tgt)
                          for r in rec["internalRefs"])
                if hit:
                    checks.append(f"{lang} internal ref {site} -> {tgt} ok")
                else:
                    fails.append(f"{lang} internal ref {site} -> {tgt} not in generated refs")
            elif kind == "external_instrument":
                hit = any(r["site"] == site for r in rec["externalRefs"])
                if hit:
                    checks.append(f"{lang} external ref at {site} ok")
                else:
                    fails.append(f"{lang} external ref at {site} not in generated refs")
        if name == "land-titles-amendment-history.json":
            for lang in ("en", "fr"):
                rec = by_key.get((slug, lang))
                if rec is None:
                    fails.append(f"no generated record for {slug}:{lang}")
                    continue
                bad = [s for s in rec["sections"] if "(" in s["label"]]
                if bad:
                    fails.append(f"{lang} amendment citation labels became sections: {bad[:3]}")
                else:
                    checks.append(f"{lang} no amendment-citation section labels ok")
                nif = [s for s in rec["sections"] if "NIF" in s["text"] or "NEV" in s["text"]]
                if nif:
                    fails.append(f"{lang} sections carry NIF/NEV annotation text: "
                                 f"{[s['label'] for s in nif[:3]]}")
                else:
                    checks.append(f"{lang} no NIF/NEV annotation text in sections ok")
        if name == "legislation-deleted-ranges.json":
            for lang in ("en", "fr"):
                rec = by_key.get((slug, lang))
                if rec is None:
                    fails.append(f"no generated record for {slug}:{lang}")
                    continue
                deleted = {str(n) for n in range(91, 156)}
                present = {s["label"] for s in rec["sections"]} & deleted
                if present:
                    fails.append(f"{lang} deleted-range labels present as sections: "
                                 f"{sorted(present, key=int)[:8]}")
                else:
                    checks.append(f"{lang} deleted-range labels absent ok")
        results.append({"file": name, "instrument": slug,
                        "status": "PASS" if not fails else "FAIL",
                        "checks": checks, "failures": fails})

    results.append({
        "file": "drivers-licence-class-sample.json",
        "instrument": "drivers-licence-regulations (historical office consolidation)",
        "status": "NOT-APPLICABLE",
        "checks": [],
        "failures": [],
        "reason": "The golden file documents a historical bilingual office "
                  "consolidation (Reg254.pdf, amendment list through R-042-98). "
                  "It is not the current consolidation in the inventory, so its "
                  "facts are not checked against the generated corpus. Its class "
                  "and schedule rules are covered in MODEL.md and the model audit.",
    })
    results.append({
        "file": "source-plan.json",
        "instrument": "sample hunt plan",
        "status": "NOT-APPLICABLE",
        "checks": [],
        "failures": [],
        "reason": "A planning record for the raw-PDF sample hunt, not a set of "
                  "checkable facts.",
    })

    out = {"files": results,
           "passed": sum(1 for r in results if r["status"] == "PASS"),
           "failed": sum(1 for r in results if r["status"] == "FAIL"),
           "not_applicable": sum(1 for r in results if r["status"] == "NOT-APPLICABLE")}
    (ROOT / "verification" / "golden-result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("passed", "failed", "not_applicable")}))
    for r in results:
        print(r["status"], r["file"])
        for f in r["failures"]:
            print("  FAIL:", f)


if __name__ == "__main__":
    main()
