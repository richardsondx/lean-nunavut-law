# Model audit

This audit was written by the model auditor.
The model auditor is a separate role from the generator, the verifier, and the judge.
The auditor did not change generator code, generated files, or results.
The auditor read the model rules and checked them against the raw extracted text.

## Method

The auditor read MODEL.md, CHARTER.md, tools/generate.py, and results/counts.json.
The auditor compared records in src-data/cache.json with the text in src-data/extracted and src-data/split.
The main sample had 6 instruments, in both languages where both exist.
The sample covered 12 language records and about 430 sections.
The auditor also ran counts over all 1,230 records and all 41,818 sections.
The auditor sampled rows from results/faults-internal.csv and results/faults-external.csv and checked them against the extracted text.
No lake build was run.

The 6 main sample instruments are listed below.

1. Access to Information and Protection of Privacy Act, official consolidation, C.S.Nu., c. A-20. 97 English sections and 96 French sections.
2. All-Terrain Vehicles Act, R.S.N.W.T. 1988, c. A-3, an older margin style Act. 45 sections in each language.
3. Aboriginal Custom Adoption Recognition Regulations, R-085-95, a bilingual single PDF instrument. 5 sections in each language.
4. Child and Family Services Regulations, a forms regulation. 61 English sections, with form sections under form:1.
5. Baker Lake Housing Authority Order, a short order. 7 sections. The auditor also checked the 9 records with no numbered sections.
6. Court Fees Regulations, official consolidation, a schedule heavy regulation. 80 sections, with fee items under sch:A to sch:G.

Two more bilingual instruments were checked where the first bilingual sample raised a question.
They are Mental Health Regulations and Adoption Regulations.

## Counts checked

The counts file says 618 instruments in the inventory.
It says 615 English records and 615 French records.
It says 41,818 sections, 23,296 internal references, and 10,837 external references.
It says 1,819 internal faults, 2,790 external faults, and 986 duplicate rows.
The auditor found these totals match the cache and the fault files.
The 6 generation failures are recorded with reasons.
Three instruments failed in both languages.
They are the Criminal Code, the Youth Criminal Justice Act, and the Nunavut Criminal Code Review Board establishment instrument.
A failed extraction is recorded as a failure and not as an empty instrument.
That rule holds.

## Findings by instrument

### Official consolidation Act: Access to Information and Protection of Privacy Act

The table of contents did not become sections.
The first body section is section 1, and its text is the purpose text.
The contents lines give a number with no dot after it, and the parser needs a dot.
Part and division context works in English.
Section 5 sits under part:1/division:A, and section 9 sits under the same context.
French context is weaker, and that finding is covered under French headings below.
One English subdivision list is wrong in a small way.
Section 9, subsection (1), paragraph (c) has subparagraphs (i), (ii), and (iii) in the source.
The English record lists them as (1)(i), (1)(i)(ii), and (1)(i)(iii).
The record lost the link to paragraph (c) and chained the roman numerals to each other.
The French record for the same place lists (1)(c)(i), (1)(c)(ii), and (1)(c)(iii), which is right.

### Older margin style Act: All-Terrain Vehicles Act

The margin headings were read well.
The source prints a heading in a left column and then the number, as in "Definitions 1.".
The English and French records both have 45 sections, in parts I to IV.
The definitions in section 1 and in section 9.01 were recorded as def: entries.
The main leak in this Act is in references, not in structure.
Section 3, subsection (5) says "sections 262 to 264 of Part V, sections 313 and 314 of the Motor Vehicles Act".
Those sections belong to the Motor Vehicles Act, not to this Act.
The record counts them as internal references to sections 262, 263, 264, 313, and 314 of this Act.
This Act has only 45 sections, so all five become internal faults.
Section 9.26 has the same fault at a larger size.
It lists sections of the Motor Vehicles Act that apply to this Part, from section 2 up to section 340.
The record counts the listed sections as internal references of this Act.
One site, part:III:9.26, makes more than 25 internal fault rows.

### Bilingual single PDF instrument: Aboriginal Custom Adoption Recognition Regulations

The column split worked for the main body text.
The English record and the French record each have the same 5 sections.
The English text of section 1 and the French text of section 1 are each in one language only.
The split failed on the schedule form at the end.
The form is printed full width, and the half page crop cuts it in the middle.
The French section 5 text ends with broken pieces such as "at)" and loose page numbers.
The English section 5 text ends with a French line, "FAIT à le", and the words "(lieu de signature du certificat)".
The French section 5 in the cache is in fact the certificate form, not the coming into force section.
So the last section of each record mixes body text and form text from both languages.

### Bilingual single PDF, second check: Mental Health Regulations and Adoption Regulations

The split on disk for Mental Health Regulations is clean on the first page.
The cache record is not clean.
The English section 1 text in the cache runs the two columns together line by line.
It reads "In these regulations," on the left and "1. Les définitions qui suivent s'appliquent au présent règlement." on the right, in one section text.
The reason is in the generator code.
The bilingual code first tries to sort pages by language.
If enough pages score as one language, it uses that page sort and never uses the column split.
A two column page can score as one language when one column has more marker words.
Adoption Regulations section 4 and section 36 show the same mixing.
Section 36 in the English record holds English and French text side by side, and no section 37 was recorded in English.
Across the whole cache, 25 English records have at least one section with clear French sentences inside it.
In bilingual records, 125 English sections contain a French sentence marker such as "La présente" or "Les définitions qui suivent".
This is a floor count, not a full count.

### Forms regulation: Child and Family Services Regulations

Form context works in the main case.
Sections after the heading FORM 1 sit under form:1, with their own labels 1 to 7.
Those labels do not clash with body sections 1 to 7, because the context differs.
That is the model rule working as stated.
One fault in this record is a parser artifact, and it is covered under fault lists below.
The French record has 60 sections and the English record has 61 sections.
The auditor did not find which section differs, so the size of that gap is one section in one instrument.

### Short order: Baker Lake Housing Authority Order

The order has 7 numbered sections, and all 7 were recorded.
Its one named reference, to the Interpretation Act, was recorded as an external reference with no matching index entry.
That is a true statement about the index, since the index holds Nunavut instruments only in this build.
Nine records in the build have no numbered sections.
They are short orders and rules, such as the Victim Surcharge Order.
The generator records their text once, under a frontmatter site, and scans that text for references.
The Victim Surcharge Order record has 4 external references and no sections.
That handling matches the rule in the code and does not invent sections.

### Schedule heavy regulation: Court Fees Regulations

Schedule context works.
Fee items sit under sch:A, sch:B, sch:C, sch:D, sch:E, sch:F, and sch:G.
Each schedule restarts at item 1, and the items stay distinct because the context differs.
Schedule F has items 1, 2, 4, and 5 in the record.
The extracted text shows the same gap.
The source itself jumps from item 2 to item 4 in Schedule F.
That gap is in the source, not a parser miss.

## Verdicts by risk class

### Table of contents excluded from structure

Verdict: NO ISSUE in the sampled Acts and regulations.
Contents lines have no dot after the number, and the parser needs a dot.
Context headings are only read after the first body section starts.
In the Access to Information Act and the All-Terrain Vehicles Act, no contents entry became a section.
One nearby risk was found outside the contents.
Tables with numbered rows can become sections.
The Basic School Calendar Order for 2025-2026 records its calendar table rows as sections 1, 2, and 3, three times over, in one body context.
That is a table problem, not a contents problem, and it is counted under duplicates below.

### Amendment history citations not counted as body references

Verdict: NO ISSUE in the samples, with a weak guard.
The amendment lists sit before the first section, and no section is open yet, so they make no references.
A line that is only a citation is dropped before references are read.
Section 41 of the Child and Family Services Regulations reads "Repealed, S.Nu. 2011, c.15, s.17(2)." and makes no reference.
Section 4 of the Access to Information Act reads "(1) Repealed, S.N.W.T. 1994, c.20, s.4(3)." and makes no reference from that line.
The guard is weak in one way.
The generator has no code that names an amendment history block.
The protection comes from position and from the citation line filter only.
A history block printed after a section has started would leak, and no sample showed that case.

### Part and schedule context restarts kept distinct

Verdict: ISSUE, small, in tables. The rule holds for parts, schedules, and forms.
Court Fees schedule items and Child and Family Services form sections stay distinct, as shown above.
The leak is a numbered table inside one context.
The Basic School Calendar Order gives 9 sections with labels 1, 2, and 3 repeated in the single body context.
Across the build, results/duplicates.csv has 986 rows.
Many of those rows come from schedule and form instruments, such as Mental Health Regulations with 173 rows.
The auditor could not split the 986 rows into true restarts and table artifacts with the time given.
The confirmed artifact size is 9 sections in one order, and the open size is the rest of the 986 rows.

### Related provisions and historical note attribution

Verdict: ISSUE, unmeasured, by absence.
The generator has no code for related provisions blocks and no code for historical notes.
A word search of tools/generate.py for "related" and "historical" finds no handling.
A word search of all English extracted texts for "RELATED PROVISIONS" found no file.
A word search for "HISTORICAL NOTE" also found no file in the English texts checked.
So no sample could prove the rule, and no sample could break it.
MODEL.md says these blocks must stay distinct before references are attributed.
The build does not do that work.
If such a block exists in a French text or in a text the search missed, its references would be attributed to the host section.
The size is unknown, and the claim in MODEL.md is not met by code.

### Bilingual handling, column split layout

Verdict: ISSUE, medium.
The column split works when it is used, as in the main body of the Aboriginal Custom Adoption Regulations.
It fails in two ways.
First, the page language sort can run instead of the split, and then two column pages go whole into one language record.
Mental Health Regulations section 1 and Adoption Regulations sections 4 and 36 show this.
At least 25 English records have a section with clear French text inside it.
Second, the half page crop cuts full width pages in the middle.
The certificate form at the end of the Aboriginal Custom Adoption Regulations shows this in both languages.
French section 5 of that record is form text, not the coming into force section.

### Bilingual handling, separate page layout

Verdict: NO ISSUE found in the samples.
Where pages are in one language each, the page sort keeps unmarked pages with the English side only.
The auditor did not find a sample where a French page landed in an English record by this route.
The risk stays open for instruments with many unmarked pages, such as cover and form pages.
No count of that case was made.

### French margin and paragraph styles

Verdict: ISSUE, medium, for headings. Paragraph style is fine.
French paragraph letters are read with the rule that the line must be indented at least 4 spaces.
The French Access to Information Act section 9 gives the right chain, (1)(c)(i) to (1)(c)(iii).
The heading leak is the French word for a division.
The French Access to Information Act prints "SECTION A", "SECTION B", and so on, for what English prints as "DIVISION A".
The generator only matches the word DIVISION.
So the French record has no division context at all.
Its contexts are part:1, part:2, part:3, and part:4 only, while the English record has 15 contexts with divisions.
This also makes English and French section keys differ for the same law, which feeds the divergences list.
The build has 948 divergence rows, and this heading gap is one cause.
French margin headings with a number and a dot were read in the All-Terrain Vehicles Act, and both languages gave 45 sections.

### Deleted ranges and not in force annotations

Verdict: ISSUE, small, by absence of handling.
The generator has no code for deleted provisions and no code for NIF.
A word search of tools/generate.py for "deleted" and "NIF" finds no handling.
Mental Health Regulations prints on its first page "The following provision has been deleted for the purposes of this consolidation: s.60 (Commencement)".
That note sits before the first section, so it made no reference and no section.
The Fire Safety Act prints "ss.3, 4(f), 5, 9(1)(a), (2), 14 NIF" in its front matter.
The Hamlets Act prints "s.37(4) NIF - repealed" in its front matter.
Both notes sit in front matter, so the build records nothing about them.
Across the cache, 29 sections mention NIF or "not in force" in their body text.
Those sections are recorded as normal sections, with no mark that part of them is not in force.
Repealed sections are also recorded as normal sections.
The auditor counted 997 sections whose text starts with or contains a "Repealed" or "Abrogé" line.
Some of those are true repealed sections, such as Access to Information Act section 4, subsection (1).
The model gives them no distinct mark, so a reader cannot tell a live section from a repealed one by the record alone.

## Fault list plausibility

The auditor sampled the first rows of each fault file and rows tied to the sample instruments.
Each sampled row is judged below.

### Internal faults

Row: All-Terrain Vehicles Act, site part:I:3, targets 262 to 264 and 313 to 314.
Judgment: parser artifact.
The source text names sections of the Motor Vehicles Act.
The range rule and the "sections X and Y" rule add internal references first and never check the named Act after them.
The same artifact makes more than 25 rows from site part:III:9.26 in the same Act.
Across the file, 183 internal fault rows have a target label above 200.
Not all of those are artifacts, since some instruments have more than 200 sections.
The pattern to look for is a small Act with a target far above its own last section.

Row: Adoption Regulations, site body:36, target body|37.
Judgment: parser artifact.
The English section 36 text holds both languages side by side, and section 37 was not recorded in English.
The French record has 111 sections and the English record has 109 sections.

Row: Child and Family Services Regulations, site body:7, targets 71, 72, and 73.
Judgment: parser artifact, most likely.
Section 7 text refers to sections of the parent Act, and this regulation has only 61 sections.
The targets repeat twice, which points to the bilingual or Act reference route, not to a lost section in this regulation.

Rows in large instruments with targets just above the recorded count were not all checked.
Some of them may be genuine dangling references in the source.
The internal fault list mixes both kinds, and the list itself does not say which is which.

### External faults

Row: Aboriginal Custom Adoption Recognition Act, site body:5, target "Adoption Registry appointed under the Adoption Act".
Judgment: parser artifact.
The target is a sentence fragment, not an instrument name.
The bare mention rule takes words before the word Act and keeps too many of them.

Row: Access to Information Act, site part:3:56, target "Information and Privacy Commissioner under this Act".
Judgment: parser artifact.
The text is about an officer under this Act, not about another instrument.
The same fragment appears at sites 57, 58, 59, 66, and 68.

Row: Access to Information Act, site body:4, target "Act or a regulation or order made under the Act".
Judgment: parser artifact.
The phrase is generic and names no instrument.

Row: Adoption Regulations, site body:4, target "Divorce Act".
Judgment: genuine as a named reference, and a true index gap.
The Divorce Act is a federal Act and is not in the Nunavut index.
The row is a correct report that the named chapter is absent from the index.
The same is true for "Child Welfare Act" in the Adoption Act.

Row: Aboriginal Custom Adoption Regulations, site body:2, target "Schedule to the Vital Statistics Fees Regulations".
Judgment: mixed.
A real regulation is named, but the target text keeps the words "Schedule to the" in front of the name.
The name match fails in part because of those extra words.

Across the file, 1,082 of 2,790 external fault rows have a target longer than 45 characters.
A target that long is almost always a sentence fragment, not an instrument name.
So about two in five external fault rows look like name capture artifacts.
The rest are mostly short names of federal or older Acts that are not in the index.
Those rows are genuine reports about the index, not errors in the source law.
The auditor also notes that results/named-not-in-index.csv has the same 2,790 rows as the external fault list.
Every external fault in this build is a name absent from the index, so the two files carry the same rows.

## Summary of verdicts

Table of contents: NO ISSUE.
Amendment history citations: NO ISSUE in the samples, with a weak guard.
Part and schedule restarts: ISSUE, small and partly unmeasured. Confirmed 9 phantom sections in one order, with 986 duplicate rows not split by cause.
Related provisions and historical notes: ISSUE, unmeasured. No code does this work, and no sample could test it.
Bilingual column split: ISSUE, medium. At least 25 English records hold French text in a section, and full width form pages are cut in half.
Bilingual separate pages: NO ISSUE found.
French headings and paragraphs: ISSUE, medium. French division headings named SECTION are missed, and the French Access to Information Act loses all 15 division contexts.
Deleted ranges and NIF: ISSUE, small. No code marks them. 29 sections mention NIF or not in force, and 997 sections carry a repealed line, all recorded as normal sections.
Fault lists: ISSUE, medium. The internal list mixes genuine dangling references with external Act sections counted as internal. About two in five external rows carry a sentence fragment as the target name.

Signed: the model auditor, a role separate from the generator, the verifier, and the judge.
Date: 2026-12-12.
