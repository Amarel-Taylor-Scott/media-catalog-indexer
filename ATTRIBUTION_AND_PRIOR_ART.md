# Attribution, Prior Art, and Originality Notice

This repository contains **original, clean-room Python standard library implementations** released under the MIT License (`LICENSE`). No third-party source code is copied or vendored.

| Concept Used | Foundational Reference / Standard | Our Implementation |
| :--- | :--- | :--- |
| Cloud Listing Metadata Convention | `rclone lsjson` output schema (read-only metadata; binary not bundled) | Zero-download indexing, duplicate-digest grouping, and readiness classification. |
| Content Digest Grouping | NIST FIPS 180-4 / public hash-grouping conventions | Metadata-only duplicate detection without copying or deleting source assets. |
| Externalized Grid Parameters | Internal `NodeGrid` zero-magic-literal discipline | All thresholds and limits declared outside operational logic. |

Please report any missing attribution or license notice issue via the repository tracker.
