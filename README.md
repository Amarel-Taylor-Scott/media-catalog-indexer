# `media-catalog-indexer`

Zero-download, read-only metadata cataloger, duplicate-digest detector, and readiness classifier for cloud (`rclone lsjson`) and local asset trees. Grid-governed (zero hardcoded literals in runtime logic) and MIT-licensed.

```bash
pip install -e .
media-catalog-indexer --input-json listing.json --source-label vault_a --output catalog.json
pytest -q
```
