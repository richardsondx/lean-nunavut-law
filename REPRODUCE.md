# Reproduce the build

The required source authority is the Government of Nunavut's Territorial Printer, Legislation Division, Department of Justice. Start from the current consolidated-law listing at <https://www.nunavutlegislation.ca/en/consolidated-law/current> and use the English and French PDF files linked from each instrument page. Preserve each downloaded PDF unchanged under `src-data/raw/{en,fr}/` and record its page URL, direct file URL, date, and SHA-256 in the source manifest.

The listing inventory is recorded in `data/official-inventory.json`. Download records are added to the source manifest as PDFs are obtained. Check the source notice before redistribution; see `LICENSE-NOTE.md`.

For each cached PDF, extract layout-preserving UTF-8 text before running any structure or reference generator:

```sh
python3 tools/pdf_extract.py src-data/raw/en/INSTRUMENT.pdf \
  --language en --instrument SLUG \
  --source-url 'OFFICIAL_PDF_URL' \
  --output src-data/extracted/en/SLUG.txt
```

The corresponding French command uses `--language fr` and the French PDF. `pdftotext -layout` preserves page form feeds; its version and the raw/text hashes are recorded beside the extraction. Structure generation is not ready yet. Build steps and per-shard verification will be documented when the generator and Lean kernel are complete.
