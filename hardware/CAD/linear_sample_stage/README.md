# Four-Position Rack-and-Pinion Linear Sample Stage (`v14`)

This directory contains the parametric OpenSCAD models and 3D-printing bed layouts (`310 × 310 mm`) for HighBot's four-position linear sample stage (Main Text Section 2.1.1 and Supporting Information Section S2 / Table S4).

## Key Geometric Datums

- **Fixed reaction station center (dispensing needle, vial center, magnetic stirrer center):** `X = 226 mm, Y = 0 mm`
- **Oblique-view camera mount center:** `X = 276 mm, Y = 0 mm`
- **Drive pinion shaft axis:** `X = 226 mm, Z ≈ 33.6 mm`
- **Four-vial sample tray (`02_SampleTray_4slot.scad`):** `4` vial holders at `64 mm` center-to-center pitch (`232 mm` tray body length)
- **Integrated rack (`v14`):** Extended symmetrically by `14 mm` at each end (`260 mm` total active rack length, local `X = -14..246 mm`) so 3–4 full teeth remain engaged with the drive pinion even at the left and right mechanical endstops
- **Travel bounds:** Physical limits `0–240 mm` in software coordinates; automated working range `24–216 mm` (`Vial 1` to `Vial 4`)

---

## Component Files

| File | Description |
|---|---|
| `01_BaseRailPlate.scad` | Three-segment base rail plate centered at `X = 226 mm` |
| `02_SampleTray_4slot.scad` | Four-holder sample tray (`64 mm` pitch) with integrated `260 mm` rack |
| `03_Rack.scad` | Standalone linear rack profile module |
| `04_PinionGear_28BYJ.scad` | `4 mm` circular-pitch pinion profile for the 28BYJ-48 stepper motor |
| `05_MotorMount_28BYJ.scad` | Stepper motor bracket (`local Z = 25.6 mm` output axis) |
| `06_MechanicalEndstopMount.scad` | Left/right mechanical endstop blocks |
| `07_StirrerLocator.scad` | Locator frame for the `85-1` magnetic stirrer |
| `08_CenterCalibrationGauge.scad` | Alignment gauge for `X = 226 mm` needle center and `X = 276 mm` camera mount |
| `09_RailEndBlock.scad` | `Ø8 mm` linear shaft end blocks with `1.6 × 10 mm` rack-clearance channels |
| `10_SingleBottleCarriage.scad` | Single-vial test carriage module |
| `11_StageAssemblyPreview.scad` | Complete `v14` linear-stage assembly preview |
| `12_MidRailSupport.scad` | Intermediate shaft support block |
| `13_SupportLeg.scad` | Base support legs |
| `14_LongShaftSupport_Legacy.scad` | Legacy sliding shaft support (superseded by reinforced shaft `16`) |
| `15_SideDrivePlate.scad` | Side mounting plate coupling the motor bracket to the base plate |
| `16_ReinforcedPinionShaft.scad` | Reinforced integrated pinion and tapered extension shaft (`Ø25.46 mm` pitch circle) |
| `PrintLayout_A_LinearStage_310x310.scad` | Print plate A (`310 × 310 mm`): three-part base plate and splice plates |
| `PrintLayout_B_LinearStage_310x310.scad` | Print plate B (`310 × 310 mm`): four-slot tray, end blocks, motor mount, reinforced pinion, endstops, side plate, and support legs |

## Printing & Assembly Notes

- Print `16_ReinforcedPinionShaft.scad` in PETG or tough PLA with at least 5 perimeters and 50% infill.
- Lightly deburr the D-shaft bore to match the physical 28BYJ-48 motor shaft rather than force-pressing.
- Verify smooth rack-and-pinion meshing at low speed and complete four-holder coordinate teaching in the web interface after assembly.
