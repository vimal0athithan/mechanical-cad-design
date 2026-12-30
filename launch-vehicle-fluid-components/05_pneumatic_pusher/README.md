# Pneumatic pusher actuator

**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.

![cutaway](render_cutaway.png)

![section](assembly_section.png)

## Purpose
Gas-driven pusher of the kind used to separate stages or release mechanisms without pyrotechnic shock.

## Duty (assumed)
4 MPa GN2, 44 mm stroke, 50 kg moving load for the simulation (all assumed).

## How it works
Gas enters the port, reaches the whole piston face through a cross slot, and drives the rod out. The rod side vents through four holes. A polyurethane ring cushions the end.

Machined mass from CAD: about 439 g.

## Files
- `cad/` STEP assembly and machined parts
- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`
- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`

## Assembly instructions
1. Fit the piston O-ring and cushion ring to the rod.
2. Using a thread sleeve, insert the piston into the cylinder.
3. Fit the rod O-ring into the gland; protect the rod thread and slide the gland over the rod.
4. Screw the gland in with a pin spanner until the flange seats, then lock by a method approved for the programme.

## Test procedure (draft; a test engineer must approve it)
Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.

| Test | Method | Accept | Result | Date / initials |
|---|---|---|---|---|
| Proof | Water, 6 MPa, rod restrained in a rated fixture | No leak or deformation | | |
| Leak | N2 at 4 MPa, extended rod restrained | Vent holes: below 5 sccm (assumed) | | |
| Low-pressure stroke | 0.3 MPa with a guided load | Smooth full stroke | | |
| Performance | Guided load, pressure transducer and high-speed camera | Compare with simulation | | |

## Inspection checklist
- [ ] Material certificates match the parts list
- [ ] Critical dimensions and GD&T on the drawings recorded
- [ ] Seal surfaces: finish measured, no scratches or burrs
- [ ] Threads gauged
- [ ] Parts cleaned and bagged to the required cleanliness
- [ ] Seals: correct size, material, batch and shelf life
- [ ] Any nonconformance raised as an NCR before assembly

## Open items and risks
- NEVER fire unloaded: the stroke work (about 118 J) is far above the cushion capacity (about 3 J). The load or an external stop must absorb it.
- No locking or position sensing; no flight latching.
- Fatigue and impact loads on the gland thread are not analysed.
