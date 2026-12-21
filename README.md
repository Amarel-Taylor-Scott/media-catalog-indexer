# `media-catalog-indexer`

Zero-download, read-only metadata cataloger, duplicate-digest detector, readiness classifier, OpenAssetIO entity reference resolver manifest builder, non-destructive TagStudio JSON sidecar exporter, and DuckDB-ready JSONL serializer for cloud (`rclone lsjson`) and local 2D/3D/audio/video asset trees. Grid-governed (zero hardcoded literals in runtime logic) and MIT-licensed.

## Features

- **Zero-download read-only cataloging**: Classify `video`, `audio`, `image` (including `.ktx2`, `.exr`, `.hdr`), and `spatial` (`.glb`, `.gltf`, `.obj`, `.fbx`, `.usd`, `.blend`, `.tscn`, `.tres`) assets from `rclone lsjson` dumps or remote URIs without transferring media payloads.
- **OpenAssetIO entity resolution manifest (`--format openassetio`)**: Emit deterministic `openassetio-mediacatalog://<source>/<asset_id>` entity references mapped to `openassetio-mediacreation:locatableContent` locations and media trait sets for Blender, Godot, and DCC toolchains.
- **Non-destructive TagStudio sidecars (`--format tagstudio`, `--write-sidecars-dir`)**: Generate structured TagStudio sidecar metadata (`kind:*`, `tier:*`, `source:*`, `status:*`, `duplicate:md5`) in an isolated directory without mutating source files.
- **Streaming JSONL (`--format jsonl`)**: Emit sorted single-line JSON records ready for `duckdb` (`read_json_auto`), Parquet conversion, or SQLite FTS5 indexing.

## Quickstart

```bash
pip install -e .
media-catalog-indexer --input-json listing.json --source-label vault_a --output catalog.json
media-catalog-indexer --input-json listing.json --source-label vault_a --format openassetio --base-uri-prefix r2://studio-vault --output openassetio_manifest.json
media-catalog-indexer --input-json listing.json --source-label vault_a --format tagstudio --tag project:titan --write-sidecars-dir ./sidecars --output tagstudio_bundle.json
media-catalog-indexer --input-json listing.json --source-label vault_a --format jsonl --output catalog.jsonl
pytest -q
```
