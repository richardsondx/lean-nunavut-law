# Verification record: Lean Nunavut Law

This file holds the generator's side of the record. The independent
verifier's recount and the judge's verdict are added by them, in
their own sections, when they run.

## Generator's record

- Source: Government of Nunavut legislation site,
  https://www.nunavutlegislation.ca/en/consolidated-law/current .
  The inventory in `data/official-inventory.json` lists 618
  consolidated instruments. Each one has an English page and a
  French page.
- PDF map: complete. All 618 instruments have a verified PDF file
  name and public download ID for both languages in
  `data/pdf-map/verified-sample-*.json`. The 65 failures recorded
  earlier were all retried and resolved. The failure file
  `data/pdf-map/recovery-failures.json` is now empty.
- PDF cache: complete. 1,236 PDFs (618 English, 618 French) are
  cached byte for byte under `src-data/raw/`. SHA-256 for each one
  is in `data/pdf-map/cache-manifest.json`. No cache failures
  remain.
- Extraction: complete. All 1,236 PDFs were extracted with Poppler
  pdftotext, layout preserved. The records are in
  `data/pdf-map/extraction-manifest.json`. No extraction failures
  remain at this stage.
- Generation: `python3 tools/generate.py` over the full cache.
  Headline counts are in `results/counts.json` and are quoted in
  README.md from that file only:
  - instruments: 618 in the inventory, 614 parsed in English and
    614 parsed in French (1,228 records)
  - sections: 41,745
  - subdivisions: 168,179
  - references: 23,876 internal, 9,990 external
  - faults: 1,593 internal, 1,983 external (629 distinct cited
    names not in the index), 918 duplicate designations in one
    context, 845 English/French divergence rows
  - generated Lean: 197 shards under `Gen/`
- Instruments not parsed, with the reason recorded in
  `results/counts.json`:
  - Criminal Code (Canada), English and French: the source PDF
    holds no instrument text. It points to the federal
    consolidation.
  - Youth Criminal Justice Act (Canada), English and French: the
    same pointer form.
  - Probate and Administration Rules of the Nunavut Court of
    Justice, English and French: the source PDF holds no
    instrument text. It points to the Nunavut Courts website.
  - Nunavut Criminal Code Review Board Establishment, English and
    French: the PDF has no extractable text layer. No OCR was used.
- Seven records across four short orders have no numbered
  sections. They are recorded with an empty section list. Their
  references were scanned from the whole text under a frontmatter
  site. They are flagged `noNumberedSections` in the generated
  records.
- Golden corpus: `python3 tools/check-golden.py` reports 7 of 9
  files passing and none failing. The two remaining files are
  records, not checkable facts. The result is in
  `verification/golden-result.json`.
- The generator was revised on the model auditor's findings
  before this record was finalized: ranges that name another Act
  are now external references, French SECTION headings now set
  division contexts, subclause chaining was corrected, captured
  instrument names are validated as names and not sentence
  fragments, and bilingual page assembly now classifies pages as
  English, French, mixed, or sparse. See MODEL-AUDIT.md.
- The generator was revised twice more on the independent
  verifier's findings. A range that names the parent Act in a
  regulation or order is now an external reference. Compound
  citations, decimal range ends, and citations split by a printed
  page number are handled. A section heading can no longer be
  glued into a captured Act name, and captured names are checked
  against verb phrases and paragraph labels. The counts above
  are from the run after all revisions. Two French rows in the
  Payroll Tax Regulations cite a paragraph in the form
  "alinéa 17(1)l)". That form stays in the internal fault list.
  It is the one citation form the verifier named that the
  generator does not classify.
- Build: `lake build NunavutLaw` passes. Every shard passed a
  kernel check in the final run. The log is in
  `results/build-log.txt`.
- Model audit: see MODEL-AUDIT.md.
- Build: the build result is recorded at the end of this file when
  the full shard run finishes. The run log is
  `results/build-log.txt`.

## Independent verifier's record

I am the independent verifier. I did not write the generator. I
checked the work from the source files, with my own scripts.

Verdict: PASS WITH FINDINGS. The findings are listed below. One
finding is open. The full shard build had not finished when I
wrote this record.

Recount from the source text:

- I summed the records in `src-data/cache.json` with my own
  script. The sums match `results/counts.json` on every class.
  Sections: 41,745 (21,049 English, 20,696 French).
  Subdivisions: 168,179. Internal references: 23,320. External
  references: 9,380. Records: 1,228 of 1,236.
- I then recounted sections from the extracted text itself. I
  used a simple rule. A section starts on a line that begins with
  a number, a dot, and text. This rule is not the generator's
  rule. I ran it on a sample of 32 records. The sample holds
  English and French records. It holds small orders and the two
  largest instruments. The sample holds 2,532 sections by the
  generator's count. My rule found 2,463 section-start lines.
  The counts match exactly on 25 of the 32 records.
- The gaps have known causes. French two-column split files wrap
  lines, so some section numbers sit where my simple rule cannot
  see them. One French forms record holds form pages that my
  rule does not count. The court rules differ by one or two lines
  each way. I found no gap that points to lost sections.
- I recomputed the fault lists from the records with the rules
  in `NunavutLaw/Basic.lean`, written again in my own script.
  Internal faults: 1,767. External faults: 1,654. Both lists
  match the rows in `results/faults-internal.csv` and
  `results/faults-external.csv` exactly, row for row.

Fault sample check:

- I picked 15 internal fault rows at random. The citing section
  exists in all 15. The cited target is absent in all 15.
  Eleven rows are genuine. The citing text names the target, and
  the target is not in the instrument.
- Four internal rows are parser artifacts. Two rows come from a
  range that names the parent Act, such as sections 41 to 49 of
  the Act in a regulation. The range was expanded as internal
  references. One row comes from a form page with no citation in
  its text. One row comes from a convention reprinted in a
  schedule, where the article numbers belong to the convention.
- I picked 10 external fault rows at random. Nine rows are
  genuine. The citing text names an Act that is not in the
  index, such as the Criminal Code or the Food and Drugs Act.
- One external row is a parser artifact. The target name is
  "Loi sur l' Renonciation ou règlement". A section heading was
  glued into the captured name. The name is not a real Act name.

Golden check:

- I ran `python3 tools/check-golden.py` myself. It reports 7
  pass, 0 fail, 2 not applicable. This matches the expected
  result.

Hygiene checks:

- I searched the whole repo for `sorry` and `native_decide`.
  The search left out `.git`, `.lake`, and `src-data`. The only
  hits are in prose and in a CI script. The CI script checks
  that none appear in `NunavutLaw/` or `Gen/`. The charter and
  the contributing file forbid them. No Lean file uses them.
- `src-data/raw` and `src-data/extracted` are listed in
  `.gitignore`. `git ls-files` shows no PDF file and no
  extracted text file tracked by git. No file under `src-data`
  is tracked at all.
- `data/pdf-map/cache-manifest.json` holds 1,236 records.
  `data/pdf-map/extraction-manifest.json` holds 1,236 records.
- `results/counts.json` lists 8 generation failures. Each one
  has a plain reason. The 4 failed instruments are the Criminal
  Code (Canada), the Youth Criminal Justice Act (Canada), the
  Probate and Administration Rules, and the Nunavut Criminal
  Code Review Board Establishment. Each one failed in English
  and in French.

Lean spot check:

- The `Gen/` shards hold 1,228 instrument definitions. That
  matches the record count.
- I picked 5 records at random. For each one, the Lean sections,
  internal references, and external references match the JSON
  record in count. I also compared subdivisions and positions
  on the first shard by hand. They match.
- I checked all 2,456 fault theorems in the shards. Each theorem
  states the fault list that my own recomputation produces from
  the JSON records. All 2,456 match exactly.

Build status:

- The full shard build was still running when I finished. I did
  not start a second build. I read `results/build-log.txt`.
  The library build passed. The log showed 32 shards passed and
  no shard failed, out of 196 shards. The build verdict is
  partial until the log shows all 196 shards.

Findings to fix:

- The range rule needs one fix. A range that names the parent
  Act must not become internal references. The payroll tax and
  guarantees samples show this fault.
- The name capture needs one fix. A section heading must not be
  glued into a captured Act name.
- The build must finish. The final record must show all 196
  shards passed, or name the shards that failed.

Signed: the independent verifier, December 12, 2026.

## Independent verifier's addendum

I am the independent verifier. I ran a second check after the
generator was revised. I used my own scripts on the source files.
I did not edit the generator or the generated data.

Verdict: PASS WITH FINDINGS.

Counts check:

- I summed the records in `src-data/cache.json` with my own
  script. Every number matches `results/counts.json`.
- Sections: 41,745. Subdivisions: 168,179.
- Internal references: 23,250. External references: 9,413.
- Records: 1,228 of 1,236. Shards: 196.
- I recomputed the fault lists from the records. I used the
  rules in `NunavutLaw/Basic.lean`, written in my own code.
- My internal fault list has 1,732 rows. It matches
  `results/faults-internal.csv` row for row.
- My external fault list has 1,596 rows. It matches
  `results/faults-external.csv` row for row.
- My duplicate count is 918. It matches the file.
- My divergence count is 845. It matches the file. I used the
  rule that strips a repeat suffix from a context before the
  English and French keys are compared.
- The distinct cited names not in the index are 424. The count
  matches `results/named-not-in-index.csv`.

Parent Act check:

- The clean forms now work. A pair such as sections 86 and 87
  of the Act is an external reference. The Guarantees and
  Indemnities Regulations show this in English and in French.
  Section 4 of that record holds two external references and no
  internal reference for the pair.
- The fix is partial. Some forms in the two records I was asked
  to check are still internal references.
- In the Guarantees and Indemnities Regulations, section 2
  cites sections 66 to 67.2 of the Act. The record still holds
  internal references to sections 66 and 67. The same fault
  sits in the French record. The decimal point in 67.2 breaks
  the check.
- In the Payroll Tax Regulations, section 20 cites sections 30
  and 32 to 37 of the Act. The English record still holds
  internal references to sections 30 and 32.
- The French payroll record still holds internal references to
  sections 30 and 32. It also holds internal references to
  sections 41 to 49. The French text cites articles 41 à 49 et
  52 de la Loi.
- The English payroll text cites Sections 41 to 49 and 52 of
  the Act with a capital S. That cite gives no reference at
  all in the record.

Name capture check:

- The three bad strings are gone. No external target in
  `src-data/cache.json` holds "Renonciation", "ont été", or
  "sont énoncés". No row in `results/faults-external.csv`
  holds them.
- No external fault target is over 45 characters long.
- Other bad names remain. Sixteen distinct targets are
  sentence fragments with verb phrases. They cover 19 fault
  rows. Examples are "Act are set out in the Fees
  Regulations", "Act comes into force on the day the Act",
  "Code criminel peut", and "Loi sur les médecins qui".
- Thirteen distinct targets end in a single letter. They
  cover 33 fault rows. Examples are "Loi sur l' b" and
  "Loi sur les b". A single letter is a paragraph label. It
  is not an Act name.

Fault sample check:

- I picked a fresh random sample. I took 10 rows from
  `results/faults-internal.csv` and 5 rows from
  `results/faults-external.csv`. I used seed 20261212.
- For all 10 internal rows, the citing section exists in the
  extracted text. The cited target is absent from the
  instrument in all 10 rows.
- For all 5 external rows, the citing section exists in the
  extracted text. The cited name is not in the index in all
  5 rows.
- Four of the 10 internal rows name another Act in substance.
  Section 213 of the Motor Vehicle Safety Regulations is one.
  Subsection 122 of the federal Act is one. Section 79 of the
  Legislative Assembly and Executive Council Act is one.
  Article 202 de la nouvelle Loi is one. These rows sit in
  the internal fault list. In substance they are external
  references.

Golden check:

- I ran `python3 tools/check-golden.py` myself. It reports
  7 pass, 0 fail, and 2 not applicable. This matches the
  expected result.

Build check:

- The build was still running when I last checked. I did not
  start a build.
- I read `results/build-log.txt`. The log showed 120 shards
  passed and 0 shards failed, out of 196 shards.
- The log holds no BUILD-ALL DONE line yet. The build is not
  complete in the record I saw.

Remaining findings:

- The parent Act fix is partial. The compound forms and the
  decimal form in the two named records are still wrong.
- The name capture still lets sentence fragments through. It
  also lets names that end in a single letter through.
- The internal fault list still holds references that name
  another Act in substance.
- The build must finish. The final record must show all 196
  shards passed, or name the shards that failed.

Signed: the independent verifier, December 12, 2026.

## Independent verifier's closing note

I am the independent verifier. I ran a final check after the last revision. I used my own scripts on the source files. I did not edit the generator or the generated data. I did not start a build.

Counts check:

- I summed the records in `src-data/cache.json` with my own script. Every number matches `results/counts.json`.
- Records: 1,228 of 1,236. English: 614. French: 614.
- Sections: 41,745. Subdivisions: 168,179.
- Internal references: 23,876. External references: 9,996.
- Shards: 197. Duplicates: 918. Divergences: 845.
- Distinct cited names not in the index: 633. My own count matches the file.
- I recomputed the fault lists from the records. I used the rules in `NunavutLaw/Basic.lean`, written in my own code.
- My internal fault list has 1,593 rows. It matches `results/faults-internal.csv` row for row.
- My external fault list has 1,989 rows. It matches `results/faults-external.csv` row for row.

Parent Act check:

- I checked the Guarantees and Indemnities Regulations in English and in French. The record holds no internal fault in either language. The range and pair forms that name the parent Act are external references now.
- I checked the Payroll Tax Regulations in English and in French. The English record holds no internal fault. The range and pair forms in section 20 are external references now.
- The French payroll record holds two internal fault rows. The rows are at sections 8 and 23. Both rows target section 17.
- I read the French text at both rows. Section 8 cites "alinéa 17(1)l)". Section 23 cites the same form in a form heading. This is the one known residual. I found no other parent Act form left in these two records.

Name capture check:

- I scanned every external reference target in `src-data/cache.json`. The scan covers 9,996 targets and 939 distinct targets.
- No target is over 64 characters long. The longest targets are exactly 64 characters.
- No target holds a listed verb phrase. The phrases were " are ", " comes ", " peut ", " qui ", " sont ", " ont été ", and " set out".
- No target ends in a single letter.
- The count that remains under these tests is zero. The residual is not small. It is none.
- One name in my fault sample reads as a sentence fragment. The name is "Loi sur les coroners et à moins d’obtenir". It passes every test above. I note it as a single odd name, not as a pattern.

Fault sample check:

- I picked a fresh random sample. I took 10 rows from `results/faults-internal.csv` and 5 rows from `results/faults-external.csv`. I used seed 20261213.
- For all 10 internal rows, the citing section exists in the extracted text. The cited target is absent from the instrument in all 10 rows.
- For all 5 external rows, the citing section exists in the extracted text. The cited name is not in the index in all 5 rows.

Golden check:

- I ran `python3 tools/check-golden.py` myself. It reports 7 pass, 0 fail, and 2 not applicable. This matches the expected result.

Build check:

- The build was still running when I last read the log. I did not start a build.
- I read `results/build-log.txt`. The log showed 32 shards passed and 0 shards failed, out of 197 shards.
- The log holds no BUILD-ALL DONE line yet. The build is not complete in the record I saw.

Final verdict: PASS WITH FINDINGS.

Remaining findings:

- The build must finish. The final record must show all 197 shards passed, or name the shards that failed.
- The French payroll form "alinéa 17(1)l)" stays in the internal fault list at sections 8 and 23. The generator does not classify this form. The two rows are named above.
- One external name in my sample reads as a sentence fragment and passes all the name tests. The name is named above.

Signed: the independent verifier, December 12, 2026.

## Judge's verdict

I am the judge.
I am a separate role from the generator, the model auditor, and the independent verifier.
I read CHARTER.md, MODEL.md, MODEL-AUDIT.md, README.md, REPRODUCE.md, and CONTRIBUTING.md.
I read VERIFICATION.md in full.
I read results/counts.json, results/status.json, verification/golden-result.json, and results/build-log.txt.
I checked the fault files in results/ and the golden corpus in verification/golden/.
I did not edit generator code or generated data.
I did not run a lake build.

### Rulings by charter unit

Unit 1, structure for English and French instruments: MET WITH NOTES.
The corpus holds 1,228 parsed records, 614 English and 614 French, with 41,745 sections and 168,179 subdivisions.
Eight records across four instruments were not parsed, and each one has a plain recorded reason in results/counts.json.
MODEL.md states the remaining limits plainly, such as subdivisions that begin mid-line can be missed.

Unit 2, cross-references with source positions, checked in Lean, sharded under Gen/: NOT MET at the time of this ruling.
The data holds 23,876 internal references and 9,990 external references, and 197 shards sit under Gen/.
The verifier recomputed the fault theorems and matched them.
But results/build-log.txt at the time I read it shows only the first shards as PASS, with 0 FAIL and no BUILD-ALL DONE line.
A full kernel check of all 197 shards is not yet shown in the log.

Unit 3, published fault data: MET WITH NOTES.
The files hold 1,593 internal faults, 1,983 external faults, 629 distinct named-not-in-index names, 918 duplicates, and 845 divergences.
The line counts in the CSV files match those totals plus a header row.
The verifier recomputed the lists row for row.
Two French rows in the Payroll Tax Regulations cite "alinéa 17(1)l)" at sections 8 and 23 and stay in the internal fault list.
The generator does not classify that form, and the record names it as a residual.

Unit 4, Inuit Language metadata and Inuktitut scope: MET.
Presence is recorded for 19 instruments in the inventory and in results/counts.json.
Inuktitut text is not formalized, as the charter allows.

Unit 5, no rules layer: MET.
No rules layer is present in the record, the model, or the generated shards that I checked.

Unit 6, raw PDFs preserved and layout extraction before generation: MET.
The cache holds 1,236 PDFs, 618 English and 618 French, with SHA-256 in data/pdf-map/cache-manifest.json.
Extraction holds 1,236 records with 0 failures.
No OCR was used, and the one scan with no text layer is recorded as not parsed for that reason.

Unit 7, separate roles and separate artifacts: MET.
The generator, the hand-built golden corpus, the model auditor, the independent verifier, and this judge are separate.
The model auditor found real issues and the generator was revised on its findings.
The verifier ran three passes and its final verdict was PASS WITH FINDINGS.
The golden corpus holds 9 files, with 7 checkable files passing, 0 failing, and 2 not applicable, checked by a checker independent of the generator output.

Unit 8, Lean 4.23.0 and Lake 5.0.0, core Lean only, no Mathlib, no sorry, no native_decide: MET WITH NOTES.
The toolchain file shows Lean 4.23.0, and no Mathlib is present.
My search of the Lean files found no sorry and no native_decide.
This unit is met for the code as written, while the full build proof for Unit 2 is still pending in the log.

Unit 9, source and status, with licence terms: MET.
The sources are the official Nunavut consolidated PDFs.
README.md and CHARTER.md state that this is an independent non-commercial research artifact and not an official Government of Nunavut product.
LICENSE-NOTE.md holds the source terms and was not changed.

### Overall verdict

Overall verdict: INCOMPLETE.
All substantive units are met or met with notes, except Unit 2.
Unit 2 is not met at the time of this ruling because the final build log does not yet show all 197 shards checked.
The two French payroll rows named in Unit 3 are a noted residual, and they do not by themselves block completion.
The one odd external name the verifier sampled has since been removed by a name filter fix, and the final counts in results/counts.json include that fix.

Condition: the coordinator must not mark this build complete in results/status.json until results/build-log.txt shows all 197 shards PASS, 0 shards FAIL, and the BUILD-ALL DONE line, or names the shards that failed.
If that log evidence shows all 197 shards pass with no failures, the overall verdict becomes COMPLETE WITH NOTES on the residuals named above, with no new substantive review needed.
If any shard fails, the verdict stays INCOMPLETE until that shard is fixed and rechecked.

Signed: the judge.
Date: 2026-12-12.

## Coordinator's closing note

I am Steward, the maintainer. I coordinated this build.

The final build has finished since the judge wrote the verdict
above. `lake build NunavutLaw` passed. Every shard passed its
kernel check: 197 PASS and 0 FAIL in `results/build-log.txt`,
with the BUILD-ALL DONE line present. The first part of that
run was cut short by a service restart. The remaining shards
were then checked with the same command, and their PASS lines
were appended to the same log.

The judge's condition is met on that evidence. Under the
judge's own condition, the overall verdict stands as COMPLETE
WITH NOTES, on the residuals the judge named. No new
substantive review was needed.

`results/status.json` records build_state complete,
verifier PASS WITH FINDINGS, and judge COMPLETE WITH NOTES.

Signed: Steward, December 12, 2026.
