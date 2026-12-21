"""OpenAssetIO resolver manifest, non-destructive TagStudio sidecars, and DuckDB-ready JSONL exporter."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .indexer import load_grid


def _axis(grid: Mapping[str, Any], key: str) -> Any:
    return grid["parameters"][key]["active"]


def _duplicate_path_set(catalog: Mapping[str, Any]) -> set[str]:
    dup_paths: set[str] = set()
    groups = catalog.get("duplicate_md5_groups", [])
    if isinstance(groups, list):
        for grp in groups:
            if isinstance(grp, Mapping) and isinstance(grp.get("paths"), list):
                for p in grp["paths"]:
                    dup_paths.add(str(p))
    return dup_paths


def build_openassetio_manifest(
    catalog: Mapping[str, Any],
    *,
    base_uri_prefix: str = "",
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build an OpenAssetIO-compatible entity reference resolver manifest from a catalog."""
    cfg = grid or load_grid()
    scheme = str(_axis(cfg, "openassetio_entity_scheme")).strip()
    trait_map = dict(_axis(cfg, "openassetio_trait_set_by_kind"))
    max_entries = int(_axis(cfg, "max_export_entries"))

    source_label = str(catalog.get("source_label") or "default_remote").strip()
    assets = catalog.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("Catalog 'assets' field must be a list")
    if len(assets) > max_entries:
        raise ValueError(f"Asset count {len(assets)} exceeds max_export_entries ({max_entries})")

    dup_paths = _duplicate_path_set(catalog)
    clean_prefix = base_uri_prefix.rstrip("/")
    entities: Dict[str, Dict[str, Any]] = {}

    for rec in assets:
        if not isinstance(rec, Mapping):
            continue
        asset_id = str(rec.get("asset_id") or "").strip()
        rel_path = str(rec.get("relative_path") or "").strip()
        kind = str(rec.get("kind") or "other").strip()
        if not asset_id or not rel_path:
            continue

        entity_ref = f"{scheme}://{source_label}/{asset_id}"
        location_uri = f"{clean_prefix}/{rel_path.lstrip('/')}" if clean_prefix else rel_path
        traits = list(trait_map.get(kind, ["openassetio-mediacreation:locatableContent"]))

        entities[entity_ref] = {
            "entity_reference": entity_ref,
            "trait_set": traits,
            "traits_data": {
                "openassetio-mediacreation:locatableContent": {
                    "location": location_uri,
                    "isTemplated": False,
                },
                "universal:catalogMetadata": {
                    "asset_id": asset_id,
                    "name": str(rec.get("name") or ""),
                    "kind": kind,
                    "size_bytes": int(rec.get("size_bytes") or 0),
                    "size_tier": str(rec.get("size_tier") or "standard"),
                    "md5": str(rec.get("md5") or ""),
                    "modified_at": str(rec.get("modified_at") or ""),
                    "already_indexed": bool(rec.get("already_indexed", False)),
                    "is_duplicate_digest": rel_path in dup_paths,
                },
            },
        }

    ordered_entities = {k: entities[k] for k in sorted(entities.keys())}
    manifest_sha256 = hashlib.sha256(
        json.dumps(ordered_entities, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "schema_id": "universal.openassetio_resolver_manifest.v1",
        "entity_scheme": scheme,
        "source_label": source_label,
        "entity_count": len(ordered_entities),
        "manifest_sha256": manifest_sha256,
        "entities": ordered_entities,
    }


def resolve_openassetio_reference(manifest: Mapping[str, Any], entity_reference: str) -> Dict[str, Any]:
    """Resolve an OpenAssetIO entity reference URI from an exported manifest fail-closed."""
    entities = manifest.get("entities")
    if not isinstance(entities, Mapping):
        raise ValueError("Invalid OpenAssetIO manifest: missing entities mapping")
    ref = str(entity_reference).strip()
    if ref not in entities:
        raise KeyError(f"Unregistered OpenAssetIO entity reference: {ref}")
    return dict(entities[ref])


def build_tagstudio_sidecar_bundle(
    catalog: Mapping[str, Any],
    *,
    extra_tags: Optional[Sequence[str]] = None,
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build non-destructive TagStudio-compatible sidecar metadata records without touching media files."""
    cfg = grid or load_grid()
    max_entries = int(_axis(cfg, "max_export_entries"))
    source_label = str(catalog.get("source_label") or "default_remote").strip()
    assets = catalog.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("Catalog 'assets' field must be a list")
    if len(assets) > max_entries:
        raise ValueError(f"Asset count {len(assets)} exceeds max_export_entries ({max_entries})")

    dup_paths = _duplicate_path_set(catalog)
    clean_extra = sorted({str(t).strip() for t in (extra_tags or []) if str(t).strip()})

    tag_registry: set[str] = set()
    entries_out: List[Dict[str, Any]] = []

    for rec in assets:
        if not isinstance(rec, Mapping):
            continue
        asset_id = str(rec.get("asset_id") or "").strip()
        rel_path = str(rec.get("relative_path") or "").strip()
        if not asset_id or not rel_path:
            continue
        kind = str(rec.get("kind") or "other").strip()
        size_tier = str(rec.get("size_tier") or "standard").strip()
        already_indexed = bool(rec.get("already_indexed", False))
        is_dup = rel_path in dup_paths

        entry_tags = [
            f"kind:{kind}",
            f"tier:{size_tier}",
            f"source:{source_label}",
            "status:indexed" if already_indexed else "status:unindexed",
        ]
        if is_dup:
            entry_tags.append("duplicate:md5")
        entry_tags.extend(clean_extra)
        dedup_tags = sorted(set(entry_tags))
        tag_registry.update(dedup_tags)

        entries_out.append(
            {
                "entry_id": asset_id,
                "filename": str(rec.get("name") or ""),
                "path": rel_path,
                "tags": dedup_tags,
                "fields": {
                    "source_label": source_label,
                    "kind": kind,
                    "size_bytes": int(rec.get("size_bytes") or 0),
                    "md5": str(rec.get("md5") or ""),
                    "modified_at": str(rec.get("modified_at") or ""),
                    "is_duplicate_digest": is_dup,
                },
            }
        )

    entries_out.sort(key=lambda item: (str(item["path"]), str(item["entry_id"])))
    return {
        "schema_id": "universal.tagstudio_sidecar_bundle.v1",
        "source_label": source_label,
        "entry_count": len(entries_out),
        "tags": sorted(tag_registry),
        "entries": entries_out,
    }


def write_tagstudio_sidecars(
    catalog: Mapping[str, Any],
    output_dir: str | Path,
    *,
    extra_tags: Optional[Sequence[str]] = None,
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Write non-destructive per-asset .tagstudio.json sidecars into an isolated directory."""
    cfg = grid or load_grid()
    indent = int(_axis(cfg, "json_indent_spaces"))
    bundle = build_tagstudio_sidecar_bundle(catalog, extra_tags=extra_tags, grid=cfg)
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)

    written_files: List[str] = []
    for entry in bundle["entries"]:
        sidecar_name = f"{entry['entry_id']}.tagstudio.json"
        sidecar_path = target / sidecar_name
        sidecar_path.write_text(json.dumps(entry, indent=indent, sort_keys=True) + "\n", encoding="utf-8")
        written_files.append(str(sidecar_path))

    bundle_path = target / "_tagstudio_bundle.json"
    bundle_path.write_text(json.dumps(bundle, indent=indent, sort_keys=True) + "\n", encoding="utf-8")
    return {
        "bundle_path": str(bundle_path),
        "sidecars_written": len(written_files),
        "entry_count": bundle["entry_count"],
    }


def export_catalog_jsonl(catalog: Mapping[str, Any]) -> str:
    """Serialize catalog asset records as deterministic JSONL for DuckDB / Parquet / SQLite ingestion."""
    assets = catalog.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("Catalog 'assets' field must be a list")
    dup_paths = _duplicate_path_set(catalog)
    lines: List[str] = []
    for rec in assets:
        if not isinstance(rec, Mapping):
            continue
        enriched = dict(rec)
        enriched["is_duplicate_digest"] = str(rec.get("relative_path") or "") in dup_paths
        lines.append(json.dumps(enriched, sort_keys=True, separators=(",", ":")))
    return "\n".join(lines)
