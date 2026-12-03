# Reproducibility & Verification Summary

## 1. Experimental Runtime Environment

The continuous four-vial peptide disulfide cyclization experiment (`iodine_full_001`) and triplicate volumetric flow calibrations were executed on a **Raspberry Pi 4B** running **ROS 2 Humble** (`OpenCV 4.5.4`, `NumPy 1.21.5`), as recorded in `capture/manifest.json` inside `data/HighBot_logs.zip`.

## 2. Automated Package & Data Integrity Checks

All repository components and archival datasets pass the following automated offline checks:

| Verification Check | Command / Scope | Result |
|---|---|---|
| Repository file checksums | `python tools/verify_files.py` (`provenance/SHA256SUMS.csv`) | All tracked repository files verified byte-identical |
| Numerical & rule-replay reproduction | `python tools/prepare_data.py && python analysis/analyze_highbot.py && python tools/compare_results.py` | All `9` CSV tables + `tables.json` + `summary_metrics.json` match `data/expected_results/` byte-for-byte |
| Per-frame raw PNG integrity | `python tools/verify_images.py --archive /path/to/HighBot_raw_images.zip` | All `50,600` PNG files across `12,648` frame records match their logged SHA-256 digests in `frames.jsonl` |
| Supporting video checksums | SHA-256 verification against `data/assets.json` & `data/video/*.json` | Both `iodine_full_001.mp4` and `iodine_full_001_ROI.mp4` match logged container hashes |
| Python software unit tests | `python tools/run_unit_tests.py` | `55` unit tests passing (synthetic frames & mock ROS interfaces) |
| Web UI build & layout tests | `npm ci && npm run bundle && npm run build && npm test` in `software/ivts_core/web_source` | Standalone bundle, React build, and responsive UI tests passing |

> **Verification Boundary:** Offline software unit tests and replay scripts validate algorithmic logic, message contracts, and exact numerical reproducibility from the experimental logs without actuating physical hardware. Deploying HighBot on a new physical setup requires completing the hardware polarity checks, four-slot position teaching, ROI alignment, and volumetric flow calibration described in [`docs/INSTALL.md`](INSTALL.md).
