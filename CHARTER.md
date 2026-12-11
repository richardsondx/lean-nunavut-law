# Charter

This repository builds a reproducible Lean 4 structural and cross-reference model of current Nunavut Acts and regulations from official consolidated PDF sources.

## Scope

- Structure for English and French instruments: sections, subdivisions, part and schedule context.
- Cross-references represented with source positions and checked in Lean, sharded under `Gen/`.
- Published fault data: dangling references, duplicate designations within a part/schedule context, and named chapters absent from the index.
- Per-instrument metadata records whether an Inuit Language version appears in the official source. Inuktitut text is out of scope unless syllabics extraction is proven against the golden corpus.
- No rules layer.

## Method

Raw official PDFs are preserved unchanged. PDF extraction with layout precedes Lean generation. The generator, hand-built golden corpus, independent verifier, model auditor, and judge are separate artifacts/roles. Lean 4.23.0 and Lake 5.0.0; core Lean only; no Mathlib, `sorry`, or `native_decide`.

## Source and status

Sources are Nunavut legislation published by the Territorial Printer, Legislation Division, Department of Justice, Government of Nunavut. This project is an independent non-commercial research artifact, not an official consolidation or Government of Nunavut product. See `LICENSE-NOTE.md` for the source terms and notices.
