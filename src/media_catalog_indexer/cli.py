"""CLI entrypoint for zero-download asset metadata cataloging."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

from .indexer import build_catalog, load_grid, scan_rclone_lsjson


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-download asset metadata cataloger.")
    parser.add_argument("--input-json", help="Path to rclone lsjson array.")
    parser.add_argument("--remote-uri", help="Optional rclone remote URI to list read-only.")
    parser.add_argument("--source-label", default="default_remote")
    parser.add_argument("--grid", help="Optional path to catalog_grid.json.")
    parser.add_argument("--indexed-list", help="Optional newline-delimited list of already indexed paths.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    grid = load_grid(args.grid)
    if args.input_json:
        entries = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    elif args.remote_uri:
        entries = scan_rclone_lsjson(args.remote_uri, grid=grid)
    else:
        parser.error("Provide --input-json or --remote-uri")
        return 1

    existing: List[str] = []
    if args.indexed_list:
        existing = Path(args.indexed_list).read_text(encoding="utf-8").splitlines()

    catalog = build_catalog(entries, existing_indexed_keys=existing, grid=grid, source_label=args.source_label)
    indent = int(grid["parameters"]["json_indent_spaces"]["active"])
    rendered = json.dumps(catalog, indent=indent)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
