"""CLI entrypoint for zero-download asset metadata cataloging, OpenAssetIO manifests, and TagStudio sidecars."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional, Sequence

from .exporters import (
    build_openassetio_manifest,
    build_tagstudio_sidecar_bundle,
    export_catalog_jsonl,
    write_tagstudio_sidecars,
)
from .indexer import build_catalog, load_grid, scan_rclone_lsjson


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-download asset metadata cataloger and DCC exporter.")
    parser.add_argument("--input-json", help="Path to rclone lsjson array.")
    parser.add_argument("--remote-uri", help="Optional rclone remote URI to list read-only.")
    parser.add_argument("--source-label", default="default_remote")
    parser.add_argument("--grid", help="Optional path to catalog_grid.json.")
    parser.add_argument("--indexed-list", help="Optional newline-delimited list of already indexed paths.")
    parser.add_argument(
        "--format",
        choices=("catalog", "openassetio", "tagstudio", "jsonl"),
        default="catalog",
        help="Export format (default: catalog).",
    )
    parser.add_argument("--base-uri-prefix", default="", help="Optional URI prefix for OpenAssetIO locatableContent.")
    parser.add_argument("--tag", dest="extra_tags", action="append", default=None, help="Repeatable TagStudio tag.")
    parser.add_argument("--write-sidecars-dir", help="Optional directory to emit non-destructive .tagstudio.json files.")
    parser.add_argument("--output", help="Optional output path.")
    args = parser.parse_args(argv)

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

    if args.write_sidecars_dir:
        write_tagstudio_sidecars(catalog, args.write_sidecars_dir, extra_tags=args.extra_tags, grid=grid)

    indent = int(grid["parameters"]["json_indent_spaces"]["active"])
    if args.format == "openassetio":
        payload = build_openassetio_manifest(catalog, base_uri_prefix=args.base_uri_prefix, grid=grid)
        rendered = json.dumps(payload, indent=indent, sort_keys=True)
    elif args.format == "tagstudio":
        payload = build_tagstudio_sidecar_bundle(catalog, extra_tags=args.extra_tags, grid=grid)
        rendered = json.dumps(payload, indent=indent, sort_keys=True)
    elif args.format == "jsonl":
        rendered = export_catalog_jsonl(catalog)
    else:
        rendered = json.dumps(catalog, indent=indent)

    if args.output:
        Path(args.output).write_text(rendered + ("\n" if rendered else ""), encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
