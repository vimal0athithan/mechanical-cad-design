# Fuel flow-orifice union

**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.

![cutaway](render_cutaway.png)

![section](assembly_section.png)

## Purpose
Sets the flow of a storable fuel (MMH-like) to a small thruster or orbital-module branch with a replaceable calibrated disc.

## Duty (assumed)
MEOP 3 MPa, design pressure drop 0.5 MPa, about 128 g/s (all assumed). Fuel side only: EPDM seals must not be used with nitrogen tetroxide.

## How it works
The disc is clamped between two face-seal O-rings. A sharp 3.00 mm edge on the upstream face sets the flow.

Machined mass from CAD: about 240 g.

## Files
- `cad/` STEP assembly and machined parts
- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`
- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`

## Assembly instructions
1. Fit one O-ring into each face groove.
2. Place the disc in Body A with the marked sharp edge facing Body A (upstream).
3. Screw Body B into Body A. The 0.2 mm gap at the flange must remain: it shows the disc is clamped.
4. Record the disc serial number.

## Test procedure (draft; a test engineer must approve it)
Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.

| Test | Method | Accept | Result | Date / initials |
|---|---|---|---|---|
| Proof | Water, 4.5 MPa, 3 min | No leak | | |
| External leak | N2 at 3 MPa | No bubbles in 1 min | | |
| Flow calibration | Water at 0.5 MPa drop, weigh over 30 s, 3 runs | About 137 g/s; record Cd | | |
| Repeatability | Disassemble, reassemble, repeat flow | Within 1 percent | | |

## Inspection checklist
- [ ] Material certificates match the parts list
- [ ] Critical dimensions and GD&T on the drawings recorded
- [ ] Seal surfaces: finish measured, no scratches or burrs
- [ ] Threads gauged
- [ ] Parts cleaned and bagged to the required cleanliness
- [ ] Seals: correct size, material, batch and shelf life
- [ ] Any nonconformance raised as an NCR before assembly

## Open items and risks
- Cd 0.61 is assumed until calibrated.
- The disc can physically be fitted reversed: add a locating feature in the next revision.
- Check for cavitation against the real downstream pressure.
