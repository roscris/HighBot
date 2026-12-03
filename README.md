# HighBot

**HighBot** is a vision-guided automated platform that integrates programmable liquid dispensing, magnetic stirring, spatiotemporal colorimetric endpoint detection, and post-dosing optical rechecks for peptide disulfide cyclization.

This repository provides the complete ROS 2 (**Humble**) closed-loop control package, browser-based operator interface, offline numerical verification and rule-replay scripts, 3D structural CAD/STL models, LC–MS characterization reports, and raw experimental/calibration logs accompanying our manuscript:

> **HighBot: a vision-guided automated platform for peptide disulfide cyclization**  
> Jianbo Sun, Wentong Wang, Chengyun Zhang, Kangnan Cao, Jinlin Wang, Jisong Mo, Manjun Zhang, Yaling Wu, and Hongliang Duan*

---

## Repository Structure

| Path | Contents |
|---|---|
| `software/ivts_core/` | ROS 2 Humble Python package (`camera_node`, `image_processor`, `pump_driver`, `conveyor_driver`, `coordinator`), browser UI source & standalone bundle, configuration templates, and unit tests |
| `analysis/` | Offline persistence-rule replay, volumetric dosing stoichiometry, LC–MS mass-accuracy computation (`analyze_highbot.py`), and ROI video reconstruction (`render_capture_replay.py`) |
| `hardware/` | OpenSCAD 3D structural source files, 3D-printable STL archives, hardware layout (`Fig. 2`), electrical schematic (`Fig. 4`), and ROS 2 architecture diagram (`Fig. 5`) |
| `data/HighBot_logs.zip` | Complete frame-level metrics (`12,648` records), coordinator/driver event logs (`164` events), four-vial run journal, and triplicate iodine volumetric flow calibration logs |
| `data/expected_results/` | Reference CSV and JSON outputs aligned with Main Text `Tables 1–2`, `Fig. 8`, and Supporting Information `Tables S6–S12` |
| `data/lcms/` | Six-sample LC–MS characterization report (`.docx`), lossless extracted TIC/MS spectra (`.emf`), and analytical metadata |
| `data/video/` | Frame-timestamp indices and verification metadata for Supporting Videos 1 and 2 |
| `docs/` | Installation guide, data dictionary, architecture provenance, verification summary, and release asset manifest |
| `tools/` | Archive extraction, SHA-256 checksum verification, byte-level result comparison, and unit-test runner |

Large binary media (`HighBot_raw_images.zip` containing all `50,600` raw ROI/mask PNGs, `iodine_full_001.mp4`, and `iodine_full_001_ROI.mp4`) are distributed as **[GitHub Release `v0.1.0` assets](https://github.com/roscris/HighBot/releases/tag/v0.1.0)** (sizes and SHA-256 digests listed in [`data/assets.json`](data/assets.json)).

---

## Quick Reproduction of Manuscript Tables & Metrics

All quantitative metrics in the manuscript and Supporting Information can be recomputed on any standard workstation using **only the Python 3.10+ standard library** (no ROS 2 installation, Raspberry Pi hardware, or large Release media required):

```bash
python tools/prepare_data.py
python analysis/analyze_highbot.py
python tools/compare_results.py
```

- `prepare_data.py` verifies the SHA-256 digest of `data/HighBot_logs.zip` and extracts the raw logs into `data/raw/`.
- `analyze_highbot.py` replays the spatiotemporal persistence endpoint criteria and two-branch post-dosing optical recheck rules across all `12,648` recorded frames (`7` dosing/recheck rounds, `3` automated redosing triggers), computes dispensed iodine volumes from triplicate flow calibrations, and evaluates high-resolution LC–MS mass assignments across all six cyclic peptides (`results/`).
- `compare_results.py` verifies byte-for-byte identity against `data/expected_results/`.

To additionally verify all `50,600` saved PNG images against their per-frame SHA-256 records after downloading `HighBot_raw_images.zip` from the GitHub Release:

```bash
python tools/verify_images.py --archive /path/to/HighBot_raw_images.zip
```

To verify the integrity of all repository files against `provenance/SHA256SUMS.csv`:

```bash
python tools/verify_files.py
```

---

## Hardware Deployment (Raspberry Pi 4B + ROS 2 Humble)

Full setup, GPIO wiring, four-slot stage calibration, fluidic priming, and safety interlock instructions are documented in [`docs/INSTALL.md`](docs/INSTALL.md). The internal ROS 2 package name (`ivts_core`) and topic namespaces are retained for compatibility with the experimental logs.

---

## License & Citation

This project is licensed under the **MIT License** — see [`LICENSE`](LICENSE) for details. Bundled third-party web assets retain their respective licenses as documented in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Citation metadata is provided in [`CITATION.cff`](CITATION.cff).
