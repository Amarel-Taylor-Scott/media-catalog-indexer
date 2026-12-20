---
name: media-catalog-indexer
description: Zero-download, read-only metadata cataloger, duplicate-digest detector, and readiness classifier for cloud rclone lsjson listings and local asset trees.
---

# media-catalog-indexer

Build deterministic JSON asset catalogs from `rclone lsjson` arrays or read-only remote URI listings without downloading media files, using a grid-governed Python package with zero hardcoded runtime literals.

## Guardrails
- Operate strictly read-only and zero-download; never transfer or mutate remote assets while cataloging.
- Pass an explicit `--input-json` file or `--remote-uri`; the CLI rejects invocations missing both sources.
- Treat `--indexed-list` entries strictly as already-indexed path keys to classify readiness cleanly.
- Keep tuning parameters in the JSON grid (override optionally with `--grid`) rather than modifying runtime constants.

## Workflow
1. Install editable (optional): `pip install -e .`.
2. Catalog an existing `rclone lsjson` dump: `media-catalog-indexer --input-json listing.json --source-label vault_a --output catalog.json`.
3. Alternatively list a remote read-only: `media-catalog-indexer --remote-uri remote:path --source-label vault_a --indexed-list seen.txt --output catalog.json`.
4. Omit `--output` to stream JSON directly to stdout for downstream pipeline steps.
5. Run unit tests: `pytest -q` (tests `tests/test_indexer.py`).
