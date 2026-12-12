# Reproduce

## Fetch the source

The source is the Government of Nunavut legislation site,
https://www.nunavutlegislation.ca/en/consolidated-law/current .
`data/official-inventory.json` lists the 618 consolidated
instruments on that page, with the English, French and, where
listed, Inuit language page for each one.

The PDF map names the official PDF file and the public download ID
for both languages of every instrument. It is built in batches of
ten by `tools/recover_pdf_map.py`:

```
python3 tools/recover_pdf_map.py --start 500
python3 tools/recover_pdf_map.py --start 500 --retry-failures
```

The batches land in `data/pdf-map/verified-sample-*.json`. A failed
page fetch is recorded in `data/pdf-map/recovery-failures.json` with
the error and any cooldown the source imposed.

## Cache the PDFs

```
python3 tools/cache_verified_pdfs.py --batch data/pdf-map/verified-sample-000-009.json
```

Run it once per batch file. It downloads each PDF unchanged into
`src-data/raw/<lang>/` and records the byte count and SHA-256 in
`data/pdf-map/cache-manifest.json`. Downloads that fail are
recorded in `data/pdf-map/pdf-cache-failures.json`.

If batch runs were done in parallel, manifest records can be lost
even though the files landed on disk. Repair the manifest from the
files on disk:

```
python3 tools/rebuild_manifests.py
```

## Extract the text

```
python3 tools/extract_all.py
```

This runs `tools/pdf_extract.py` (Poppler `pdftotext -layout -enc
UTF-8`) over every cached PDF and writes `src-data/extracted/`.
It rebuilds `data/pdf-map/extraction-manifest.json` from the
extraction sidecar files. Failures are recorded in
`data/pdf-map/extraction-failures.json`. A failed extraction is
never treated as an empty instrument.

## Generate

```
python3 tools/generate.py
```

This parses the extracted text into `src-data/cache.json` (one
record per instrument per language), emits `NunavutLaw/Index.lean`
and the `Gen/` shards, and writes `results/` (counts.json,
faults-internal.csv, faults-external.csv, duplicates.csv,
named-not-in-index.csv, divergences.csv).

Instruments whose English and French PDFs are the same bilingual
file are split before parsing. Instruments that print the two
languages on separate pages are split by page. Instruments that
print them in two columns on one page are split with pdftotext
crop boxes into `src-data/split/`.

After any generator change, the golden corpus must still pass:

```
python3 tools/check-golden.py
```

## Build

```
lake build NunavutLaw
sh tools/build-all.sh
```

`build-all.sh` builds the library first, then kernel-checks every
shard in `Gen/` one at a time. A shard that is killed by memory can
be re-run on its own:

```
lake env lean Gen/<shard>.lean
```

The full local run is recorded in `results/build-log.txt`.
