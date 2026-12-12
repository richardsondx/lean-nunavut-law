# Contributing

This repository is a generated artifact. The Lean data under `Gen/`
and the results under `results/` are produced by `tools/generate.py`
from the cached source under `src-data/`. Do not edit them by hand.
Fixes belong in the generator, the model register (MODEL.md), or the
PDF map and cache tools. A fix is followed by a regeneration.

Ground rules:

- Every modeling decision is declared in MODEL.md before it is
  relied on. A generator change that changes a rule updates the
  register in the same change.
- `tools/check-golden.py` must pass after every generator change.
  The golden corpus in `verification/golden/` is written by hand
  from the raw source PDFs. It is never edited to match the
  generator. A disagreement is reported with the raw-text evidence.
  It is not resolved by editing the corpus.
- No `sorry`, no `native_decide`, core Lean only.
- Numbers in the README come only from generated files.
- Builds run sequentially (`sh tools/build-all.sh`). Never run two
  builds at once.
- Raw PDFs and extracted text under `src-data/` are not committed.
  The manifests under `data/pdf-map/` record their hashes.

A fault report is most useful with the instrument, the language,
the section, and the sentence the reference sits in.
