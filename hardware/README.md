# HighBot Hardware & CAD Documentation

This directory provides the OpenSCAD parametric 3D source files, 3D-printable STL archives, and system schematics corresponding to Section 2.1 of the manuscript and Section S2 of the Supporting Information.

## Hardware Summary

| Subsystem | Experimental Specification |
|---|---|
| Controller | Raspberry Pi 4B running ROS 2 Humble |
| Liquid dispensing pump | CJLP19-CA05D miniature liquid pump driven via L9110S H-bridge (`BCM 23`, `100 Hz` PWM, `19%` duty cycle) |
| Linear sample stage | Four-position rack-and-pinion stage (`64 mm` center-to-center pitch, `0–240 mm` physical travel, `24–216 mm` automated working bounds) driven by a 28BYJ-48 stepper motor via ULN2003 (`BCM 17 / 27 / 22 / 10`) |
| Fixed reaction station | Stationary dispensing needle, oblique-view UVC USB camera (`1280 × 720` MJPG stream, `400 × 400` crop, `181 × 121` ROI), and `85-1` magnetic stirrer |
| Light-shielded reservoir | 3D-printed enclosure housing the `0.1 mol/L` iodine stock solution in acetonitrile |

---

## Directory Layout

- `CAD/HighBot_v7.6f.scad`, `HighBot_v7.6f.stl`, `HighBot_v7.6f.png`: Full platform assembly model and preview render.
- `CAD/ivts_beaker_shield_station.scad`: Light-shielded reagent reservoir enclosure.
- `CAD/fixed_station/`: Parametric OpenSCAD parts and print-bed layouts for the gantry pillars, top platform, camera mount, needle holder, and pump bracket.
- `CAD/linear_sample_stage/`: Parametric OpenSCAD parts (`v14`), assembly preview (`11_StageAssemblyPreview.scad`), and 310 × 310 mm print-bed layouts for the four-position rack-and-pinion linear sample stage (see [`CAD/linear_sample_stage/README.md`](CAD/linear_sample_stage/README.md)).
- `CAD/printable_stl/`: Archived 3D-printable STL meshes.
- `diagrams/`:
  - `figure2_hardware_layout.svg` — Hardware layout diagram (Main Text **Fig. 2**)
  - `figure4_electrical_schematic.svg` — Electrical wiring schematic (Main Text **Fig. 4**)
  - `figure5_software_architecture.svg` — ROS 2 node and message-flow diagram (Main Text **Fig. 5**)

> **Calibration Note:** All `.scad` files are self-contained so they open directly in OpenSCAD without external path dependencies. After 3D printing and mechanical assembly, operators must perform four-holder position teaching, backlash direction verification, ROI alignment, and volumetric flow calibration in the web interface prior to automated runs.
