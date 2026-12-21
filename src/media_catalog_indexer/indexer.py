"""Grid-governed zero-download asset cataloging and duplicate detection."""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


def load_grid(grid_path: Optional[str | Path] = None) -> Dict[str, Any]:
    path = Path(grid_path) if grid_path else Path(__file__).parent / "data" / "catalog_grid.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _axis(grid: Dict[str, Any], key: str) -> Any:
    return grid["parameters"][key]["active"]


def classify_extension(name: str, grid: Dict[str, Any]) -> str:
    ext = Path(name).suffix.lower()
    if ext in set(_axis(grid, "video_extensions")):
        return "video"
    if ext in set(_axis(grid, "audio_extensions")):
        return "audio"
    if ext in set(_axis(grid, "image_extensions")):
        return "image"
    if "spatial_extensions" in grid.get("parameters", {}) and ext in set(_axis(grid, "spatial_extensions")):
        return "spatial"
    return "other"


def build_catalog(
    entries: Sequence[Dict[str, Any]],
    existing_indexed_keys: Optional[Sequence[str]] = None,
    grid: Optional[Dict[str, Any]] = None,
    source_label: str = "unspecified",
) -> Dict[str, Any]:
    cfg = grid or load_grid()
    min_bytes = int(_axis(cfg, "min_reusable_bytes"))
    large_bytes = int(_axis(cfg, "large_asset_threshold_bytes"))
    digest_chars = int(_axis(cfg, "duplicate_key_prefix_chars"))
    indexed_set = {str(k).strip().lower() for k in (existing_indexed_keys or []) if str(k).strip()}

    records: List[Dict[str, Any]] = []
    by_kind: Counter[str] = Counter()
    by_digest: Dict[str, List[str]] = defaultdict(list)
    total_bytes = 0
    unindexed_count = 0

    for item in entries:
        if item.get("IsDir"):
            continue
        rel_path = str(item.get("Path") or item.get("Name") or "")
        name = Path(rel_path).name
        kind = classify_extension(name, cfg)
        if kind == "other":
            continue
        size = int(item.get("Size") or 0)
        hashes = item.get("Hashes") or {}
        digest = str(hashes.get("md5") or hashes.get("MD5") or "").strip().lower()
        asset_id = hashlib.sha256(f"{source_label}:{rel_path}".encode("utf-8")).hexdigest()[:digest_chars]
        already_indexed = (rel_path.lower() in indexed_set) or (name.lower() in indexed_set)
        if not already_indexed:
            unindexed_count += 1
        size_tier = "large" if size >= large_bytes else ("empty_or_stub" if size < min_bytes else "standard")
        record = {
            "asset_id": asset_id,
            "source_label": source_label,
            "relative_path": rel_path,
            "name": name,
            "kind": kind,
            "size_bytes": size,
            "size_tier": size_tier,
            "md5": digest,
            "modified_at": str(item.get("ModTime") or ""),
            "already_indexed": already_indexed,
        }
        records.append(record)
        by_kind[kind] += 1
        total_bytes += size
        if digest:
            by_digest[digest].append(rel_path)

    duplicate_groups = [
        {"md5": dig, "paths": paths}
        for dig, paths in sorted(by_digest.items())
        if len(paths) > 1
    ]
    return {
        "schema_id": "universal.asset_catalog_output.v1",
        "source_label": source_label,
        "total_assets": len(records),
        "total_bytes": total_bytes,
        "by_kind": dict(by_kind),
        "unindexed_assets": unindexed_count,
        "duplicate_md5_groups": duplicate_groups,
        "assets": records,
    }


def scan_rclone_lsjson(
    remote_uri: str,
    grid: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    cfg = grid or load_grid()
    timeout_s = int(_axis(cfg, "command_timeout_seconds"))
    proc = subprocess.run(
        ["rclone", "lsjson", remote_uri, "--recursive", "--files-only", "--hash"],
        capture_output=True,
        text=True,
        timeout=timeout_s,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"rclone_lsjson_failed:{proc.returncode}")
    return list(json.loads(proc.stdout or "[]"))
