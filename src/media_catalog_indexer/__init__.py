"""Zero-download asset metadata indexer, duplicate classifier, OpenAssetIO resolver, and TagStudio sidecar exporter."""

from .exporters import (
    build_openassetio_manifest,
    build_tagstudio_sidecar_bundle,
    export_catalog_jsonl,
    resolve_openassetio_reference,
    write_tagstudio_sidecars,
)
from .indexer import build_catalog, classify_extension, load_grid, scan_rclone_lsjson

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "build_catalog",
    "build_openassetio_manifest",
    "build_tagstudio_sidecar_bundle",
    "classify_extension",
    "export_catalog_jsonl",
    "load_grid",
    "resolve_openassetio_reference",
    "scan_rclone_lsjson",
    "write_tagstudio_sidecars",
]
