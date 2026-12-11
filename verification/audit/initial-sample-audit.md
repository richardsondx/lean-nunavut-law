# Independent model audit: initial PDF sample

## Scope and source

This is an initial sample audit, not a corpus-wide audit. I started from the raw official source PDF, not a generated instrument model:

- Instrument: *Access to Information and Protection of Privacy Act*, C.S.Nu., c. A-20, Official Consolidation
- Consolidation date: May 31, 2024
- Official PDF source: <https://www.nunavutlegislation.ca/sites/default/files/consolidated-law-current/CSNucA20_4.pdf>
- Download endpoint used: <https://www.nunavutlegislation.ca/en/file-download/download/public/8036>
- Local raw sample: `/tmp/test-nuv.pdf`
- SHA-256: `0921fae4c71433cba011bf8d23d70b17d9448f03622c7b8337edbaeabad6d1aa`
- Size/pages: 400,306 bytes; 54 PDF pages

I inspected rendered pages 8–9 (contents) and layout-preserving extraction from pages 10–13 and 49–51, with the PDF render used to check the visual column structure.

## Observed in this PDF

1. **The table of contents duplicates operative section labels.** Printed pages v–vii (PDF pages 8–10) list Parts, Divisions, section numbers and subsection labels. The actual enactment text begins on PDF page 11. For example, the contents list sections 49.7–49.14 and the body later prints those same designations. Any section scanner that treats every matching numbered line as enacted structure will double-count many sections. The contents are laid out in columns: description, section label and subsection labels are horizontally aligned, not a simple one-section-per-line list.
2. **Structural hierarchy is visible and must be retained.** This sample has Parts 1–4 and Divisions. It has section labels with decimal components, including 6.1, 12.1, 49.7, 63.1 and 64.1, plus subdivisions such as `(1)`, `(2.1)` and `(a)`. A parser must distinguish a decimal in a section designation from a subdivision label, and preserve the part/division context. This sample has no schedule, so it does not test schedule restarts.
3. **A section title can be separate from the numbered provision.** On PDF page 11, “Purposes of this Act” precedes `1.` on the next line; the provision text then continues over several lines. In contrast, section 64 on PDF page 49 has no separate title. Section title presence is not a safe section-boundary rule.
4. **Provisions continue across page breaks.** PDF pages 49–51 include continuation text and subdivisions before later numbered sections. A new page may begin with a subsection such as `(6)` or a paragraph rather than a section label. The parser must carry its current section/subdivision state across pages and ignore running headers and printed page/chapter footers.
5. **Amendment-history material is present in two forms.** The front matter has “AS AMENDED BY …” lists. The body has amendment citations after provisions, e.g. `S.Nu. 2018,c.13,s.7(a)(b); S.Nu. 2024,c.12,s.3.` near section 63. Those are amendment-history citations, not ordinary references in the operative text. If treated as host cross-references, they will generate spurious unresolved-reference rows. Keep their block and association explicit.
6. **Layout extraction is readable here, with known ordering pressure.** `pdftotext -layout` preserved the table-of-contents columns and provision indentation well enough to inspect. It still serializes side-by-side columns into one text stream, wraps long paragraphs, and carries running headers/footers into the stream. Line position and page number therefore need to survive extraction; plain concatenated text is not sufficient provenance.
7. **No obvious character corruption appeared in this sample.** UTF-8 extraction had 0 replacement characters, 0 NULs and 0 private-use code points. The small set of non-ASCII characters observed included `é`, `à`, an en dash and `©`, each readable in context. This says nothing about other PDFs, especially scanned copies or Inuktitut syllabics.
8. **The sample itself carries an important legal-source limit.** The cover identifies it as an official consolidation current to May 31, 2024; the notice says the original or revised enactment as amended prevails on inconsistency. The site-wide current-consolidations listing warns that not all legislation is up to date and that consolidations not specifically marked official are unofficial convenience consolidations. The instrument inventory must preserve the official/unofficial and currency notice per item rather than generalize this sample’s status.

## Classes not covered by this sample

This PDF has no schedule, no visible “Related Provisions” block, no “Amendments Not in Force” block, no class table, no French version, and no Inuktitut text. It cannot validate handling for those classes, bilingual range splitting, section-number restarts across schedules, named chapter-index checks, syllabics extraction, or the correspondence between languages. Those require targeted PDFs and separate golden examples.

## Checks required before scaling

- Exclude the contents pages from the enacted structure, while retaining their labels for an independent comparison if useful.
- Track each extracted item’s PDF filename, SHA-256, PDF page, text span, and page/layout coordinates; report whether extraction used a text layer or OCR.
- Keep amendment-history/front-matter and operative-body references in distinct classes. Do not count historical citations as body cross-references by default.
- Preserve printed labels verbatim before normalization. Test decimal section numbers, multi-label/ranged labels, wrapped labels, and `(2.1)` subdivisions against a hand-built corpus.
- Test page continuations, multi-column tables, headers/footers, ligatures, accented French, and scans against raw rendered pages.
- For any PDF containing Inuktitut, inspect the extracted syllabics glyphs against rendered pages before recording text as covered. Instrument-level Inuit-language-version presence can be reported independently from successful text extraction.

## Verdict

**Sample audit only: usable text-layer PDF with no observed encoding corruption, but extraction is not yet validated as a corpus-wide model.** The table of contents, page continuation, and amendment-history blocks are concrete false-positive risks that must be represented in the model and tested before headline counts are published.
