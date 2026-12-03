# Data Dictionary & Verification Scope

Extracting `data/HighBot_logs.zip` via `python tools/prepare_data.py` populates `data/raw/` with the following structure:

```text
data/raw/
  capture/
    frames.jsonl
    events.jsonl
    manifest.json
  run/
    observations.jsonl
    verification.json
  flow/
    summary.json
    flow_continuous_003.jsonl, flow_continuous_003_observation.json
    flow_continuous_004.jsonl, flow_continuous_004_observation.json
    flow_continuous_005.jsonl, flow_continuous_005_observation.json
```

## 1. Vision Capture & Coordinator Logs (`capture/` and `run/`)

- `capture/frames.jsonl` (`12,648` lines): Each record stores the per-frame colorimetric metrics and online decision variables for a saved frame, including `record_index`, `coordinator_state`, valid colored pixel count `P`, colorimetric area fraction `f = P/N_R`, positive-grid ratio `q`, mean-color boolean `C`, round baseline (`baseline_P0`, `baseline_f0`), persistence counters, and relative paths + SHA-256 digests of the saved PNGs. `source_stamp_ns` records the ROS message timestamp; frames tagged `purpose="preview_only"` are recorded for visual continuity and are excluded from endpoint qualification.
- `capture/events.jsonl` (`164` lines): Timestamped coordinator state observations, pump actuation state feedback, and endpoint trigger publications (`164` logged observation events across the batch run).
- `run/observations.jsonl` & `run/verification.json`: Complete device-level runtime telemetry, per-vial active pumping intervals, `120 s` post-dosing stir-hold intervals, and communication latency measurements across Vials 1–4.

## 2. Raw Image Archive (`HighBot_raw_images.zip`, Release Asset)

- Contains `50,600` lossless PNG files: `4 × 12,648 = 50,592` per-record diagnostic images (`R`: cropped `181 × 121` reaction ROI; `M`: binary HSV iodine color mask; `K`: outlier-filtered `6 × 6` valid observation domain; `U`: intersection `M ∩ K`) plus `8` full-frame reference captures. Every PNG is cryptographically bound to `frames.jsonl` by SHA-256 (`python tools/verify_images.py`).

## 3. Volumetric Flow-Rate Calibration (`flow/`)

- Records three timed volumetric collections (`flow_continuous_003`, `004`, `005`) using the working `0.1 mol/L` iodine solution in acetonitrile at `19%` PWM duty cycle (`100 Hz`), yielding a mean flow rate of `0.206670 ± 0.011547 mL/min` (`0.207 ± 0.012 mL/min`, sample standard deviation, `n = 3`; Supporting Information **Table S6**). Dispensed iodine volumes in **Table S7** are calculated from this calibrated flow rate multiplied by the logged active pump-on durations.

## 4. Supporting Videos (`Release` Assets & `data/video/`)

- `iodine_full_001.mp4` (**Supporting Video 1**): Real-time oblique-camera preview recording captured during the continuous four-vial automated run, with frame-timestamp mapping in `data/video/iodine_full_001.frames.jsonl`.
- `iodine_full_001_ROI.mp4` (**Supporting Video 2**): Offline synchronized `R / M / K / U` visual replay reconstructed from all `12,648` saved image records and `7` persistent endpoint events (`data/video/iodine_full_001_ROI.json`). Supporting Video 2 is a visual representation of the same four-vial run rather than a separate experimental trial.
