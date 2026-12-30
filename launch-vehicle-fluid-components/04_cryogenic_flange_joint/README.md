# Cryogenic line flange joint

**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.

![cutaway](render_cutaway.png)

![section](assembly_section.png)

## Purpose
Bolted, sealed joint for a liquid-oxygen line, as needed between stage and ground-fill or feed plumbing of a cryogenic upper stage.

## Duty (assumed)
MEOP 1 MPa, 90 K, 40 mm bore, 4.17 kg/s fill-line case (all assumed).

## How it works
A spring-energised PTFE seal sits in a groove on the spigot. The spring keeps sealing force while the polymer shrinks in the cold. Flanges meet metal to metal; bolts and flanges are both austenitic stainless so they contract together.

Machined mass from CAD: about 835 g.

## Files
- `cad/` STEP assembly and machined parts
- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`
- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`

## Assembly instructions
1. Clean all parts to oxygen-service level; inspect seal faces for radial scratches.
2. Fit the seal into the groove with the spring side facing the bore.
3. Bring Flange B on squarely; fit 8 screws, washers and nuts finger tight.
4. Torque in a star pattern in three steps to 5.4 N m (verify K factor with the chosen oxygen-compatible lubricant), then one circular pass.

## Test procedure (draft; a test engineer must approve it)
Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.

| Test | Method | Accept | Result | Date / initials |
|---|---|---|---|---|
| Proof | N2 or water (dry after), 1.5 MPa behind a barrier | No leak | | |
| Ambient leak | Helium at 1 MPa, sniffer | Below programme limit | | |
| Cold shock | Three LN2 chill cycles, then leak test while cold | No leak growth | | |
| Torque retention | Check marks after cold cycles | No rotation | | |

## Inspection checklist
- [ ] Material certificates match the parts list
- [ ] Critical dimensions and GD&T on the drawings recorded
- [ ] Seal surfaces: finish measured, no scratches or burrs
- [ ] Threads gauged
- [ ] Parts cleaned and bagged to the required cleanliness
- [ ] Seals: correct size, material, batch and shelf life
- [ ] Any nonconformance raised as an NCR before assembly

## Open items and risks
- Seal size and gland depth must be matched to a real vendor seal before release.
- The line shrinks about 2.7 mm per metre: it needs a bellows or bend.
- Welds, external loads and vibration are not analysed.
