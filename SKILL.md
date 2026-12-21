---
name: media-catalog-indexer
description: Zero-download, read-only metadata cataloger, duplicate-digest detector, OpenAssetIO resolver manifest builder, and non-destructive TagStudio sidecar exporter for cloud rclone lsjson listings and local asset trees.
---

# media-catalog-indexer

Build deterministic JSON asset catalogs, OpenAssetIO entity reference manifests, TagStudio non-destructive sidecars, and DuckDB-ready JSONL streams from `rclone lsjson` arrays or read-only remote URI listings without downloading media files, using a grid-governed Python package with zero hardcoded runtime literals.

## Guardrails
- Operate strictly read-only and zero-download; never transfer or mutate remote assets while cataloging or writing isolated TagStudio sidecars.
- Pass an explicit `--input-json` file or `--remote-uri`; the CLI rejects invocations missing both sources.
- Treat `--indexed-list` entries strictly as already-indexed path keys to classify readiness cleanly.
- Keep tuning parameters and file extension sets in `catalog_grid.json` (override optionally with `--grid`) rather than modifying runtime constants.

## Workflow
1. Install editable (optional): `pip install -e .`.
2. Catalog an existing `rclone lsjson` dump (`video`, `audio`, `image`, `spatial`): `media-catalog-indexer --input-json listing.json --source-label vault_a --output catalog.json`.
3. Export an OpenAssetIO resolver manifest for Blender/Godot/DCC pipelines: `media-catalog-indexer --input-json listing.json --source-label vault_a --format openassetio --base-uri-prefix r2://vault --output manifest.json`.
4. Emit non-destructive TagStudio sidecar metadata or DuckDB-ready JSONL: `media-catalog-indexer --input-json listing.json --format tagstudio --write-sidecars-dir ./sidecars` or `--format jsonl --output catalog.jsonl`.
5. Run unit and AST conformance tests: `pytest -q` (`tests/test_indexer.py`).
