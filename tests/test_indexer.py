import ast
import json
from pathlib import Path

import pytest

from media_catalog_indexer import (
    build_catalog,
    build_openassetio_manifest,
    build_tagstudio_sidecar_bundle,
    export_catalog_jsonl,
    load_grid,
    resolve_openassetio_reference,
    write_tagstudio_sidecars,
)
from media_catalog_indexer.cli import main as cli_main

ALLOWED_NUMBERS = {0, 1, -1, 0.0, 1.0}


def _sample_entries():
    return [
        {"Path": "clip_a.mp4", "Size": 2048, "Hashes": {"md5": "abc123"}, "ModTime": "2026-12-19T00:00:00Z"},
        {"Path": "clip_b.mp4", "Size": 2048, "Hashes": {"md5": "abc123"}, "ModTime": "2026-12-19T00:00:01Z"},
        {"Path": "track.mp3", "Size": 512, "Hashes": {"md5": "def456"}, "ModTime": "2026-12-19T00:00:02Z"},
        {"Path": "meshes/turret.glb", "Size": 65536, "Hashes": {"md5": "mesh789"}, "ModTime": "2026-12-19T00:00:03Z"},
        {"Path": "textures/albedo.ktx2", "Size": 16384, "Hashes": {"md5": "tex999"}, "ModTime": "2026-12-19T00:00:04Z"},
        {"Path": "notes.txt", "Size": 100, "Hashes": {"md5": "zzz"}, "ModTime": "2026-12-19T00:00:05Z"},
    ]


def test_catalog_spatial_ktx2_and_duplicate_detection():
    grid = load_grid()
    cat = build_catalog(_sample_entries(), existing_indexed_keys=["clip_a.mp4"], grid=grid, source_label="unit_test")
    assert cat["total_assets"] == 5
    assert cat["unindexed_assets"] == 4
    assert cat["by_kind"] == {"video": 2, "audio": 1, "spatial": 1, "image": 1}
    assert len(cat["duplicate_md5_groups"]) == 1


def test_openassetio_manifest_and_fail_closed_resolution():
    grid = load_grid()
    cat = build_catalog(_sample_entries(), existing_indexed_keys=["clip_a.mp4"], grid=grid, source_label="studio_vault")
    manifest = build_openassetio_manifest(cat, base_uri_prefix="r2://bucket-alpha", grid=grid)
    assert manifest["schema_id"] == "universal.openassetio_resolver_manifest.v1"
    assert manifest["entity_count"] == 5
    assert len(manifest["manifest_sha256"]) == 64

    glb_asset = next(a for a in cat["assets"] if a["kind"] == "spatial")
    ref = f"openassetio-mediacatalog://studio_vault/{glb_asset['asset_id']}"
    resolved = resolve_openassetio_reference(manifest, ref)
    assert resolved["traits_data"]["openassetio-mediacreation:locatableContent"]["location"] == "r2://bucket-alpha/meshes/turret.glb"
    assert "openassetio-mediacreation:threeDimensionalGeometry" in resolved["trait_set"]

    with pytest.raises(KeyError):
        resolve_openassetio_reference(manifest, "openassetio-mediacatalog://studio_vault/nonexistent")


def test_tagstudio_sidecars_and_jsonl_cli_export(tmp_path: Path):
    listing_path = tmp_path / "listing.json"
    listing_path.write_text(json.dumps(_sample_entries()), encoding="utf-8")

    sidecars_dir = tmp_path / "sidecars"
    ts_out = tmp_path / "tagstudio.json"
    rc = cli_main(
        [
            "--input-json",
            str(listing_path),
            "--source-label",
            "pack_v1",
            "--format",
            "tagstudio",
            "--tag",
            "release:v1",
            "--write-sidecars-dir",
            str(sidecars_dir),
            "--output",
            str(ts_out),
        ]
    )
    assert rc == 0
    bundle = json.loads(ts_out.read_text(encoding="utf-8"))
    assert bundle["schema_id"] == "universal.tagstudio_sidecar_bundle.v1"
    assert bundle["entry_count"] == 5
    assert "duplicate:md5" in bundle["tags"]
    assert "release:v1" in bundle["tags"]
    assert len(list(sidecars_dir.glob("*.tagstudio.json"))) == 5
    assert (sidecars_dir / "_tagstudio_bundle.json").is_file()

    jsonl_out = tmp_path / "catalog.jsonl"
    assert cli_main(["--input-json", str(listing_path), "--format", "jsonl", "--output", str(jsonl_out)]) == 0
    rows = [json.loads(line) for line in jsonl_out.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 5
    assert sum(1 for r in rows if r["is_duplicate_digest"]) == 2


def test_zero_hardcoded_numeric_literals_and_no_em_dash_gate():
    pkg_root = Path(__file__).parent.parent
    src_dir = pkg_root / "src" / "media_catalog_indexer"
    offenders = []
    for py_file in src_dir.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"Em-dash found in {py_file}"
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if node.value not in ALLOWED_NUMBERS:
                    offenders.append(f"{py_file.name}:{node.lineno}:{node.value}")
    assert not offenders, f"Hardcoded numeric literals found: {offenders}"
