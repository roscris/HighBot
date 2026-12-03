# Offline Analysis & Replay Scripts

## 1. Numerical Verification & Rule Replay (`analyze_highbot.py`)

`analyze_highbot.py` uses only the Python 3.10+ standard library to recompute all dosing, optical recheck, persistence-replay, and LC–MS mass-accuracy tables directly from the archived logs (`data/raw/`) after running `python tools/prepare_data.py`.

### Output Files Mapping to Manuscript & Supporting Information

| Output File | Corresponding Manuscript / SI Item |
|---|---|
| `table1_s8_dosing_rounds_summary.csv` | Main Text **Table 1** & SI **Table S8** (7 dosing and stir-hold rounds) |
| `table2_s12_lcms_mass_assignments.csv` | Main Text **Table 2** & SI **Table S12** (LC–MS mass assignments for Samples 1–6) |
| `table_s6_iodine_flow_calibration.csv` | SI **Table S6** (triplicate volumetric flow calibrations at 19% PWM duty cycle) |
| `table_s7_dosing_stoichiometry.csv` | SI **Table S7** (peptide loading and dispensed iodine equivalents across Vials 1–4) |
| `table_s9_recheck_branches.csv` | SI **Table S9** (post-dosing optical recheck branches and decision frame indices) |
| `table_s9_recheck_frame_audit.csv` | Frame-by-frame live inspection audit underlying SI **Table S9** |
| `table_s10_offline_persistence_replay.csv` | SI **Table S10** (comparison between full persistence rule and single-frame thresholding) |
| `table_s11_transient_color_spikes.csv` | SI **Table S11** (6 transient 1–4 frame coloration spikes rejected by persistence) |
| `fig8_colorimetric_trajectory_frames.csv` | Main Text **Fig. 8** (`12,648` frame-level colorimetric area fraction `f` records) |
| `summary_metrics.json` / `tables.json` | Consolidated summary statistics and structured JSON tables |

---

## 2. ROI Replay Video Reconstruction (`render_capture_replay.py`)

Supporting Video 2 (`iodine_full_001_ROI.mp4`) is already provided in the GitHub Release assets without re-encoding. To rebuild an equivalent four-panel (`R` / `M` / `K` / `U`) visual replay locally from the raw PNG archive (`HighBot_raw_images.zip`), install `numpy`, `opencv-python`, and `ffmpeg`, extract the images via `python tools/prepare_data.py --images /path/to/HighBot_raw_images.zip`, and run:

```bash
python analysis/render_capture_replay.py \
  --capture data/raw/capture \
  --run-journal data/raw/run/observations.jsonl \
  --conditions data/run_conditions.json \
  --output results/replay.mp4 \
  --work-dir results/replay_frames \
  --ffmpeg /usr/bin/ffmpeg
```

`--ffmpeg` should point to the local `ffmpeg` binary; `--work-dir` must be empty and `--output` must not pre-exist. Because video container encoding depends on encoder version and threading, pixel-level archival integrity is established by the per-frame PNG SHA-256 digests verified via `tools/verify_images.py`.
