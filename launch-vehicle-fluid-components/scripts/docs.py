"""BOM workbook, per-assembly documents and top-level README. Author: Vimal."""
import openpyxl
from openpyxl.styles import Font
import build, calcs

ROOT = build.ROOT
DENSITY = {"SS 316L": 8.0, "SS 304L": 7.9, "PCTFE": 2.13, "17-4PH H1025": 7.8, "Al 6061-T6, hard anodised": 2.70}

def bom():
    wb = openpyxl.Workbook(); wb.remove(wb.active); totals = {}
    for key, (title, fn) in build.ASSEMBLIES.items():
        ws = wb.create_sheet(key[:31])
        ws.append(["Part no.", "Description", "Material / spec", "Qty", "Make / buy", "CAD mass each (g)", "Total (g)", "Drawing"])
        for c in ws[1]: c.font = Font(bold=True)
        groups = {}
        for p in fn():
            groups.setdefault(p.pid, []).append(p)
        total = 0
        for pid, ps in sorted(groups.items()):
            p = ps[0]
            mass = round(p.solid.Volume() / 1000 * DENSITY[p.mat], 1) if (not p.buy and p.mat in DENSITY) else None
            r = ws.max_row + 1
            ws.append([pid, p.name.split(" #")[0], p.mat, len(ps), "Buy" if p.buy else "Make", mass,
                       "=F%d*D%d" % (r, r) if mass else None, key + "_drawings.pdf" if not p.buy else "vendor"])
            total += (mass or 0) * len(ps)
        ws.append(["", "Machined parts total", "", None, "", None, "=SUM(G2:G%d)" % ws.max_row])
        for col, w in zip("ABCDEFGH", (10, 42, 28, 6, 11, 17, 10, 44)): ws.column_dimensions[col].width = w
        totals[key] = total
    wb.save(ROOT / "BOM.xlsx")
    return totals

DOCS = {
"01_gn2_check_valve": dict(
 use="Lets gaseous nitrogen pressurant flow towards a propellant tank and blocks it from flowing back. Relevant to the pressurisation of a liquid upper stage.",
 duty="MEOP 5 MPa, flow case 50 g/s at 3 MPa and 293 K, cracking pressure about 30 kPa (all assumed).",
 works="Flow pushes the PCTFE poppet off the seat land against a light spring; it stops on the cap face after 2 mm and gas passes the three poppet flats and the slots in the stop. Without flow the spring and any back-pressure hold it shut.",
 asm=["Inspect the seat land and poppet face at 10x for scratches and burrs.", "Fit the O-ring to the cap groove with a compatible lubricant, or dry for oxygen-clean builds.",
      "Place the spring in the cap, then the poppet (flat seal face towards the body) on the spring.", "Screw the cap into the body by hand until the faces meet, then torque (value to be set by thread test).", "Check free movement with a clean plastic probe through the inlet: 2 mm travel, no sticking."],
 test=[("Proof", "Water or N2 behind a barrier, 7.5 MPa at inlet and outlet joined, 3 min", "No leak, no permanent deformation"), ("External leak", "N2 at 5 MPa, leak-check fluid on joints", "No bubbles in 1 min"),
       ("Reverse leak", "N2 at 5 MPa on outlet, inlet to water displacement", "Target below 1 sccm (assumed)"), ("Cracking pressure", "Raise inlet slowly, note first flow", "20 to 40 kPa"), ("Pressure drop", "Flow 10 to 60 g/s, record inlet and outlet", "Compare with calculation sheet")],
 risk=["Poppet guidance is short (11 long, 17.8 dia): check for tilting or chatter in flow test.", "Port threads and seal chamfers per ISO 6149-1 still to be modelled.", "Cracking and seat leakage depend on finish; only test can show them."]),
"02_fuel_orifice_union": dict(
 use="Sets the flow of a storable fuel (MMH-like) to a small thruster or orbital-module branch with a replaceable calibrated disc.",
 duty="MEOP 3 MPa, design pressure drop 0.5 MPa, about 128 g/s (all assumed). Fuel side only: EPDM seals must not be used with nitrogen tetroxide.",
 works="The disc is clamped between two face-seal O-rings. A sharp 3.00 mm edge on the upstream face sets the flow.",
 asm=["Fit one O-ring into each face groove.", "Place the disc in Body A with the marked sharp edge facing Body A (upstream).", "Screw Body B into Body A. The 0.2 mm gap at the flange must remain: it shows the disc is clamped.", "Record the disc serial number."],
 test=[("Proof", "Water, 4.5 MPa, 3 min", "No leak"), ("External leak", "N2 at 3 MPa", "No bubbles in 1 min"), ("Flow calibration", "Water at 0.5 MPa drop, weigh over 30 s, 3 runs", "About 137 g/s; record Cd"), ("Repeatability", "Disassemble, reassemble, repeat flow", "Within 1 percent")],
 risk=["Cd 0.61 is assumed until calibrated.", "The disc can physically be fitted reversed: add a locating feature in the next revision.", "Check for cavitation against the real downstream pressure."]),
"03_propellant_filter": dict(
 use="Removes particles from a fuel line upstream of thruster valves and orifices in a satellite or upper-stage feed system.",
 duty="MEOP 3 MPa, 128 g/s, 40 um rating (all assumed). Fuel side only (EPDM seals).",
 works="Fuel fills the annulus outside the mesh, passes inwards through the mesh into grooves and cross-holes, and leaves through the element bore. The element screws into the cap; its closed end and welded mesh ends prevent bypass.",
 asm=["Wrap the mesh on the core and weld or braze the seam and both ends; bubble-point test it.", "Fit the O-ring to the element spigot and screw the element into the cap.", "Fit the cap O-ring and screw the cap into the body.", "Cap both ports immediately to keep it clean."],
 test=[("Bubble point", "Element immersed in IPA, raise N2 pressure", "Meets mesh vendor value"), ("Proof", "Water, 4.5 MPa, 3 min", "No leak"), ("Pressure drop", "Water, 0 to 150 g/s", "Record curve; compare with estimate"), ("Cleanliness", "Flush and count particles in effluent", "To programme cleanliness class")],
 risk=["Mesh collapse rating is not calculated: take it from the vendor and set a maximum clogged pressure drop.", "Pressure-drop estimate ignores viscous mesh losses.", "Mesh joining process is not qualified."]),
"04_cryogenic_flange_joint": dict(
 use="Bolted, sealed joint for a liquid-oxygen line, as needed between stage and ground-fill or feed plumbing of a cryogenic upper stage.",
 duty="MEOP 1 MPa, 90 K, 40 mm bore, 4.17 kg/s fill-line case (all assumed).",
 works="A spring-energised PTFE seal sits in a groove on the spigot. The spring keeps sealing force while the polymer shrinks in the cold. Flanges meet metal to metal; bolts and flanges are both austenitic stainless so they contract together.",
 asm=["Clean all parts to oxygen-service level; inspect seal faces for radial scratches.", "Fit the seal into the groove with the spring side facing the bore.", "Bring Flange B on squarely; fit 8 screws, washers and nuts finger tight.", "Torque in a star pattern in three steps to 5.4 N m (verify K factor with the chosen oxygen-compatible lubricant), then one circular pass."],
 test=[("Proof", "N2 or water (dry after), 1.5 MPa behind a barrier", "No leak"), ("Ambient leak", "Helium at 1 MPa, sniffer", "Below programme limit"), ("Cold shock", "Three LN2 chill cycles, then leak test while cold", "No leak growth"), ("Torque retention", "Check marks after cold cycles", "No rotation")],
 risk=["Seal size and gland depth must be matched to a real vendor seal before release.", "The line shrinks about 2.7 mm per metre: it needs a bellows or bend.", "Welds, external loads and vibration are not analysed."]),
"05_pneumatic_pusher": dict(
 use="Gas-driven pusher of the kind used to separate stages or release mechanisms without pyrotechnic shock.",
 duty="4 MPa GN2, 44 mm stroke, 50 kg moving load for the simulation (all assumed).",
 works="Gas enters the port, reaches the whole piston face through a cross slot, and drives the rod out. The rod side vents through four holes. A polyurethane ring cushions the end.",
 asm=["Fit the piston O-ring and cushion ring to the rod.", "Using a thread sleeve, insert the piston into the cylinder.", "Fit the rod O-ring into the gland; protect the rod thread and slide the gland over the rod.", "Screw the gland in with a pin spanner until the flange seats, then lock by a method approved for the programme."],
 test=[("Proof", "Water, 6 MPa, rod restrained in a rated fixture", "No leak or deformation"), ("Leak", "N2 at 4 MPa, extended rod restrained", "Vent holes: below 5 sccm (assumed)"), ("Low-pressure stroke", "0.3 MPa with a guided load", "Smooth full stroke"), ("Performance", "Guided load, pressure transducer and high-speed camera", "Compare with simulation")],
 risk=["NEVER fire unloaded: the stroke work (about 118 J) is far above the cushion capacity (about 3 J). The load or an external stop must absorb it.", "No locking or position sensing; no flight latching.", "Fatigue and impact loads on the gland thread are not analysed."]),
}

def readme_for(key, title, mass_g):
    d = DOCS[key]
    out = ["# %s" % title, "", "**Designed by Vimal.** Concept design, not yet built or tested. Not released for hardware use.", "",
           "![cutaway](render_cutaway.png)", "", "![section](assembly_section.png)", "",
           "## Purpose", d["use"], "", "## Duty (assumed)", d["duty"], "", "## How it works", d["works"], "",
           "Machined mass from CAD: about %.0f g." % mass_g, "", "## Files", "- `cad/` STEP assembly and machined parts", "- `drawings/` detailed A3 drawings (PDF): sections, detail views, fits, GD&T and parts list; the same sheets as DXF in `drawings/dxf/`",
           "- calculations: `../design_calculations.xlsx`; parts list: `../BOM.xlsx`", "", "## Assembly instructions"]
    out += ["%d. %s" % (i + 1, s) for i, s in enumerate(d["asm"])]
    out += ["", "## Test procedure (draft; a test engineer must approve it)",
            "Pressure testing stores energy: use a rated, shielded test area, relief protection and calibrated gauges.", "",
            "| Test | Method | Accept | Result | Date / initials |", "|---|---|---|---|---|"]
    out += ["| %s | %s | %s | | |" % t for t in d["test"]]
    out += ["", "## Inspection checklist", "- [ ] Material certificates match the parts list", "- [ ] Critical dimensions and GD&T on the drawings recorded", "- [ ] Seal surfaces: finish measured, no scratches or burrs",
            "- [ ] Threads gauged", "- [ ] Parts cleaned and bagged to the required cleanliness", "- [ ] Seals: correct size, material, batch and shelf life", "- [ ] Any nonconformance raised as an NCR before assembly",
            "", "## Open items and risks"] + ["- %s" % r for r in d["risk"]]
    (ROOT / key / "README.md").write_text("\n".join(out) + "\n")

def main():
    totals = bom()
    for key, (title, _) in build.ASSEMBLIES.items():
        readme_for(key, title, totals[key])
    rows = "\n".join("| [%s](%s/) | %s |" % (t, k, DOCS[k]["use"]) for k, (t, _) in build.ASSEMBLIES.items())
    (ROOT / "README.md").write_text("""# Launch-vehicle fluid components

Five fluid-control components designed by **Vimal**: CAD, manufacturing drawings, calculations, parts list and test drafts.

| Component | What it is for |
|---|---|
%s

## What was checked
- [CHECKS.md](CHECKS.md): valid solids, no overlaps, flow paths, seal leak paths and pusher stroke positions.
- `design_calculations.xlsx`: live formulas; yellow cells are assumptions.
- Two lumped-parameter simulations: check-valve lift and pressure drop, pusher stroke. **No CFD or FEA was run.**

## Limits
Nothing here has been built or tested. Pressures, flows and factors are assumed. Threads are cosmetic, port details follow the
standard by note only, and seal glands must be confirmed with a seal vendor. A qualified engineer must review before anything is made or pressurised.

## Rebuild
    pip install cadquery matplotlib openpyxl ezdxf shapely pymupdf
    python scripts/build.py && python scripts/calcs.py && python scripts/drawings.py && python scripts/docs.py
(`calcs.py` uses LibreOffice to recalculate the workbook.)
""" % rows)
    print("BOM and documents written", {k: round(v) for k, v in totals.items()})

    stamp_author()

def stamp_author(name="Vimal"):
    """put the author's name into STEP headers, the BOM"""
    for f in ROOT.rglob("*.step"):
        t = f.read_text()
        f.write_text(t.replace("('Author')", "('%s')" % name, 1))
    for f in [ROOT / "BOM.xlsx"]:
        wb = openpyxl.load_workbook(f)
        wb.properties.creator = wb.properties.lastModifiedBy = name
        wb.save(f)


if __name__ == "__main__":
    main()
