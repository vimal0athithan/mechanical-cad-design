# In-line propellant filter

**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.

![cutaway](render_cutaway.png)

![section](assembly_section.png)

## Purpose
Removes particles from a fuel line upstream of thruster valves and orifices in a satellite or upper-stage feed system.

## Duty (assumed)
MEOP 3 MPa, 128 g/s, 40 um rating (all assumed). Fuel side only (EPDM seals).

## How it works
Fuel fills the annulus outside the mesh, passes inwards through the mesh into grooves and cross-holes, and leaves through the element bore. The element screws into the cap; its closed end and welded mesh ends prevent bypass.

Machined mass from CAD: about 722 g.

## Files
- `cad/` STEP assembly and machined parts
- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`
- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`

## Assembly instructions
1. Wrap the mesh on the core and weld or braze the seam and both ends; bubble-point test it.
2. Fit the O-ring to the element spigot and screw the element into the cap.
3. Fit the cap O-ring and screw the cap into the body.
4. Cap both ports immediately to keep it clean.

## Test procedure (draft; a test engineer must approve it)
Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.

| Test | Method | Accept | Result | Date / initials |
|---|---|---|---|---|
| Bubble point | Element immersed in IPA, raise N2 pressure | Meets mesh vendor value | | |
| Proof | Water, 4.5 MPa, 3 min | No leak | | |
| Pressure drop | Water, 0 to 150 g/s | Record curve; compare with estimate | | |
| Cleanliness | Flush and count particles in effluent | To programme cleanliness class | | |

## Inspection checklist
- [ ] Material certificates match the parts list
- [ ] Critical dimensions and GD&T on the drawings recorded
- [ ] Seal surfaces: finish measured, no scratches or burrs
- [ ] Threads gauged
- [ ] Parts cleaned and bagged to the required cleanliness
- [ ] Seals: correct size, material, batch and shelf life
- [ ] Any nonconformance raised as an NCR before assembly

## Open items and risks
- Mesh collapse rating is not calculated: take it from the vendor and set a maximum clogged pressure drop.
- Pressure-drop estimate ignores viscous mesh losses.
- Mesh joining process is not qualified.
