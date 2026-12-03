# Checksum Manifest (`SHA256SUMS.csv`)

- `SHA256SUMS.csv` records the SHA-256 digest of every tracked file in this repository (excluding `SHA256SUMS.csv` itself and transient build/extracted caches ignored by `.gitignore`). Run `python tools/verify_files.py` from the repository root to verify all files offline.
- Per-frame SHA-256 digests for all `50,600` raw PNG images (`HighBot_raw_images.zip`) are stored in `capture/frames.jsonl` inside `data/HighBot_logs.zip` and verified via `python tools/verify_images.py`.
- Top-level archive and video SHA-256 digests are listed in `data/assets.json`.
- `.gitattributes` disables automatic line-ending conversion (`-text`) so binary and text digests remain identical across Linux, macOS, and Windows checkouts.
