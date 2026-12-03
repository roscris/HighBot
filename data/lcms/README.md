# LC–MS Characterization Data

This directory contains the liquid chromatography–mass spectrometry (LC–MS) analytical report, extracted lossless vector spectra, and acquisition metadata for all six cyclic peptide samples (Main Text **Table 2**, **Figs. 9–10**, and Supporting Information **Sections S1.3, S6**, **Tables S1–S2, S12**, and **Figs. S1–S4**).

## Sample & Vial Mapping

| Manuscript Sample | Analytical Report ID | Four-Vial Run Correspondence |
|---|---|---|
| Sample 1 | `K24HD` (`HT-1`) | Vial 1 (single-round redosing) |
| Sample 2 | `K4HD` | Vial 2 (single-round completion) |
| Sample 3 | `K5HD` | Vial 3 (single-round completion) |
| Sample 4 | `K6HD` | Vial 4 (two-round redosing) |
| Sample 5 | `K17HD` | Independent run outside the four-vial batch |
| Sample 6 | `K23HD` | Independent run outside the four-vial batch |

---

## Contents

- `HighBot_six_sample_LCMS.docx`: Archived analytical report containing total ion current (TIC) chromatograms, extracted positive-ion mass spectra, and instrument acquisition parameters for all six samples.
- `spectra/*.emf`: Lossless Enhanced Metafile (EMF) vector chromatograms (`*_TIC.emf`) and mass spectra (`*_MS.emf`) extracted directly from the analytical report without resampling.
- `method.json`: Structured summary of chromatographic, mass spectrometric, and pre-injection handling conditions.

### English Translation of Instrument Parameter Labels in `HighBot_six_sample_LCMS.docx`

The last page of the archived instrument report records acquisition parameters exported with Chinese field labels; their exact English equivalents (matching Main Text Section 2.2.4 and SI Section S1.3) are:

| Report Label | English Parameter | Recorded Value |
|---|---|---|
| `仪器型号` | Instrument model | SCIEX ExionLC 30A UPLC – X500R QTOF MS |
| `电离源` / `电离方式` | Ion source / Polarity | Electrospray ionization (ESI), positive (`+`) |
| `电喷雾电压` | IonSpray voltage | `+5500 V` |
| `雾化气` / `辅助加热气` | Nebulizer gas (Gas 1) / Heater gas (Gas 2) | `50 psi` / `50 psi` |
| `气帘气` | Curtain gas | `30 psi` |
| `离子源温度` | Source temperature | `450 °C` |
| `CAD gas` | Collision gas (CAD) | `8` |
| `MS质量扫描范围` | MS1 scan range | `m/z 300–2000` (Samples 2–6); `m/z 200–1200` (Sample 1) |
| `液相色谱柱` | Analytical column | Waters ACQUITY Premier HSS T3 (`2.1 × 100 mm`, `1.8 µm`) |

> **Scope Note:** The files provided here are the exported analytical reports and vector spectra rather than proprietary raw vendor files (`.wiff` / `.wiff2`). Molecular mass verification confirms target single-disulfide cyclic peptide formation within `-4.13` to `-0.03 ppm` mass error, and does not by itself establish isolated gravimetric yield.
