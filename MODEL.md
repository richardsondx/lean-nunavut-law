# Extraction and model assumptions

## Source and extraction

The source of law is the official consolidated-law current listing and its individual English and French PDF files. The public instrument inventory in `data/official-inventory.json` was collected from the Government's alphabetized current-consolidations listing on 2026-12-11. An entry is a listed consolidation page, not proof that its text is current: the source itself warns that not all legislation is up to date and marks some consolidations as unofficial or stale.

Raw PDFs are cached byte-for-byte under `src-data/raw/` and ignored by Git. `tools/pdf_extract.py` checks the PDF signature and SHA-256, then uses Poppler `pdftotext -layout -enc UTF-8`, retaining form-feed page boundaries. Extracted text is UTF-8 and layout-preserving. No OCR, line reflow, or manual correction is applied. A failed UTF-8 decode or absent text layer is an extraction failure, not an empty instrument. Reproduction requires the exact source PDF and recorded Poppler version/options.

Inuit Language presence is recorded from the official listing's language link. Inuktitut text is not extracted or formalized. Syllabics encoding correctness has not been demonstrated on a golden corpus. A missing language link means “not listed on the checked source page,” not that no translation exists elsewhere.

## Planned identity and reference model

A section identity is the pair `(part/schedule context, label)` because numbering may restart inside parts and schedules. Subdivisions remain attached to their section. Number ranges and combined labels must be expanded into individual designations before comparing English and French; this includes `114 to 118` and `114 à 118`. Class-table references are recorded separately from ordinary instrument references.

References in related-provisions blocks belong to the instrument named by that block. References in amendments-not-in-force blocks belong to the instrument being amended, not the host instrument. Historical-note citations belong to the amending or historical instrument named by the note. The extracted PDF layout must keep these blocks distinguishable before references are attributed. Amendment citations appended to operative provisions are history metadata, not ordinary cross-references.

The table of contents is not enacted structure and must be excluded from section generation. It may repeat all section labels and can use multiple visual columns. Section titles may appear on a preceding line or be absent. Page continuations carry the active section across page breaks; running headers, page numbers and chapter footers must not become provisions. The sample audit in `verification/audit/initial-sample-audit.md` identified these as observed risks in the Access to Information and Protection of Privacy Act PDF.

## Current evidence and limits

The PDF extraction step has been exercised on one English/French instrument. The independent hand-authored sample and independent raw-PDF audit are in `verification/`. They do not yet cover every block type, an Inuit-version instrument, or a part/schedule restart. No structure or reference corpus has been generated. Therefore no headline coverage totals or verification verdicts are claimed. The website explicitly warns that not all listed legislation is up to date and that consolidations not specifically marked official are unofficial convenience consolidations; each source item's status and currency notice must be retained.

## Test status

The full corpus run was generated on December 12, 2026. The counts are in
`results/counts.json`. The golden corpus in `verification/golden/` holds
nine files. Seven carry checkable facts and all seven pass
`tools/check-golden.py`. Two files are records, not checkable facts: the
historical Driver's Licence class sample (its PDF is not the current
consolidation) and the source plan for the sample hunt.

Three limits of this run are stated plainly:

- Subdivision labels are taken from line starts in the layout text.
  A subdivision that begins mid-line after wrapped text can be missed.
- External references are resolved by instrument name. A name that is
  spelled in a variant form, or a French name whose cover title was not
  extracted cleanly, lands in the named-not-in-index list even when the
  instrument is in the index under another form of its name.
- Instruments that reprint other instruments, such as conventions in
  schedules, carry the reprinted numbering in the schedule context.
  Repeated designations inside one context are published in
  `results/duplicates.csv`, not silently merged.
