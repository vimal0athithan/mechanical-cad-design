# GN2 pressurant check valve

**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.

![cutaway](render_cutaway.png)

![section](assembly_section.png)

## Purpose
Lets gaseous nitrogen pressurant flow towards a propellant tank and blocks it from flowing back. Relevant to the pressurisation of a liquid upper stage.

## Duty (assumed)
MEOP 5 MPa, flow case 50 g/s at 3 MPa and 293 K, cracking pressure about 30 kPa (all assumed).

## How it works
Flow pushes the PCTFE poppet off the seat land against a light spring; it stops on the cap face after 2 mm and gas passes the three poppet flats and the slots in the stop. Without flow the spring and any back-pressure hold it shut.

Machined mass from CAD: about 328 g.

## Files
- `cad/` STEP assembly and machined parts
- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`
- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`

## Assembly instructions
1. Inspect the seat land and poppet face at 10x for scratches and burrs.
2. Fit the O-ring to the cap groove with a compatible lubricant, or dry for oxygen-clean builds.
3. Place the spring in the cap, then the poppet (flat seal face towards the body) on the spring.
4. Screw the cap into the body by hand until the faces meet, then torque (value to be set by thread test).
5. Check free movement with a clean plastic probe through the inlet: 2 mm travel, no sticking.

## Test procedure (draft; a test engineer must approve it)
Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.

| Test | Method | Accept | Result | Date / initials |
|---|---|---|---|---|
| Proof | Water or N2 behind a barrier, 7.5 MPa at inlet and outlet joined, 3 min | No leak, no permanent deformation | | |
| External leak | N2 at 5 MPa, leak-check fluid on joints | No bubbles in 1 min | | |
| Reverse leak | N2 at 5 MPa on outlet, inlet to water displacement | Target below 1 sccm (assumed) | | |
| Cracking pressure | Raise inlet slowly, note first flow | 20 to 40 kPa | | |
| Pressure drop | Flow 10 to 60 g/s, record inlet and outlet | Compare with calculation sheet | | |

## Inspection checklist
- [ ] Material certificates match the parts list
- [ ] Critical dimensions and GD&T on the drawings recorded
- [ ] Seal surfaces: finish measured, no scratches or burrs
- [ ] Threads gauged
- [ ] Parts cleaned and bagged to the required cleanliness
- [ ] Seals: correct size, material, batch and shelf life
- [ ] Any nonconformance raised as an NCR before assembly

## Open items and risks
- Poppet guidance is short (11 long, 17.8 dia): check for tilting or chatter in flow test.
- Port threads and seal chamfers per ISO 6149-1 still to be modelled.
- Cracking and seat leakage depend on finish; only test can show them.
