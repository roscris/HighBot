# GitHub Repository & Release Assets Layout

To respect GitHub's `100 MB` per-file limit on standard Git history while preserving lossless full-resolution experimental media, HighBot separates text/code/vector assets (tracked directly in Git) from large binary archives (attached to the GitHub Release):

## Release Assets (`v0.1.0`)

| Asset Filename | Size (Bytes) | Description |
|---|---:|---|
| `HighBot_raw_images.zip` | `184,597,974` | All `50,600` saved lossless PNG images (`12,648 × 4` per-frame `R / M / K / U` diagnostic images + `8` full-frame captures) |
| `iodine_full_001.mp4` | `162,176,177` | **Supporting Video 1**: Real-time oblique-camera preview recording of the continuous four-vial run |
| `iodine_full_001_ROI.mp4` | `54,263,324` | **Supporting Video 2**: Synchronized offline `R / M / K / U` visual replay across all `12,648` recorded frames |

Exact SHA-256 checksums for `data/HighBot_logs.zip` and all three Release assets are recorded in [`data/assets.json`](../data/assets.json) and verified automatically by `tools/prepare_data.py` and `tools/verify_images.py`.
