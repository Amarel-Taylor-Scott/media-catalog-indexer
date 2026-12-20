import ast
from pathlib import Path
from media_catalog_indexer import build_catalog, load_grid

ALLOWED_NUMBERS = {0, 1, -1, 0.0, 1.0}


def test_catalog_and_duplicate_detection():
    grid = load_grid()
    entries = [
        {"Path": "clip_a.mp4", "Size": 2048, "Hashes": {"md5": "abc123"}, "ModTime": "2026-12-19T00:00:00Z"},
        {"Path": "clip_b.mp4", "Size": 2048, "Hashes": {"md5": "abc123"}, "ModTime": "2026-12-19T00:00:01Z"},
        {"Path": "track.mp3", "Size": 512, "Hashes": {"md5": "def456"}, "ModTime": "2026-12-19T00:00:02Z"},
        {"Path": "notes.txt", "Size": 100, "Hashes": {"md5": "zzz"}, "ModTime": "2026-12-19T00:00:03Z"},
    ]
    cat = build_catalog(entries, existing_indexed_keys=["clip_a.mp4"], grid=grid, source_label="unit_test")
    assert cat["total_assets"] == 3
    assert cat["unindexed_assets"] == 2
    assert cat["by_kind"] == {"video": 2, "audio": 1}
    assert len(cat["duplicate_md5_groups"]) == 1


def test_zero_hardcoded_numeric_literals_ast_gate():
    src_dir = Path(__file__).parent.parent / "src" / "media_catalog_indexer"
    offenders = []
    for py_file in src_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if node.value not in ALLOWED_NUMBERS:
                    offenders.append(f"{py_file.name}:{node.lineno}:{node.value}")
    assert not offenders, f"Hardcoded numeric literals found: {offenders}"
