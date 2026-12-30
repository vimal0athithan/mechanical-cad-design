"""Five launch-vehicle fluid components (concept designs). Author: Vimal.
Builds the CAD with CadQuery, runs geometry and flow-path checks, exports STEP.
Units: mm. Axis of every assembly: X."""
import itertools, math as m, pathlib, sys
import cadquery as cq

ROOT = pathlib.Path(__file__).resolve().parent.parent
pi = m.pi

def rev(prof):
    return cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (1, 0, 0)).val()
def ring(x0, x1, ri, ro):
    return rev([(x0, ri), (x0, ro), (x1, ro), (x1, ri)])
def cylx(x0, x1, r, y=0, z=0):
    return cq.Solid.makeCylinder(r, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0))
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))
def flats(s, x0, x1, af):
    """two wrench flats, width across flats = af"""
    for sign in (1, -1):
        y0, y1 = sorted((sign * af / 2, sign * 60))
        s = s.cut(box(x0, x1, y0, y1, -60, 60))
    return s
def spring(x0, length, Dm, d, turns):
    p = (length - d) / turns
    helix = cq.Wire.makeHelix(p, p * turns, Dm / 2, center=cq.Vector(0, 0, d / 2))
    circ = cq.Wire.makeCircle(d / 2, helix.positionAt(0), helix.tangentAt(0))
    s = cq.Solid.sweep(cq.Face.makeFromWires(circ), helix, isFrenet=True)
    s = s.intersect(cq.Solid.makeCylinder(Dm, length, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))).Solids()[0]
    return s.rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, 0, 0))

class P:
    def __init__(s, pid, name, mat, solid, buy=False, color=(0.72, 0.74, 0.78)):
        s.pid, s.name, s.mat, s.solid, s.buy, s.color = pid, name, mat, solid, buy, color

BR, EL, PL, AL, PH = (0.80, 0.62, 0.22), (0.12, 0.12, 0.12), (0.93, 0.90, 0.78), (0.52, 0.64, 0.82), (0.50, 0.50, 0.56)
SS = (0.70, 0.73, 0.78)

# ---------------------------------------------------------------- 1 check valve
def check_valve():
    body = rev([(0, 6.188), (10, 6.188), (10, 4), (14, 4), (14, 9), (28, 9), (28, 11), (40, 11),
                (40, 12), (52, 12), (52, 16), (0, 16)]).fuse(ring(14, 15, 4, 5)).clean()
    body = flats(body, 2, 12, 28)
    cap = rev([(28, 6.5), (28, 10.95), (32, 10.95), (32, 9.6), (34.4, 9.6), (34.4, 10.95), (40, 10.95),
               (40, 12), (52, 12), (52, 16), (62, 16), (62, 6.188), (52, 6.188), (52, 4), (38, 4), (38, 6.5)])
    for ang in (0, 60, 120):   # flow slots in the lift stop
        cap = cap.cut(box(28, 31, -11, 11, -2, 2).rotate((0, 0, 0), (1, 0, 0), ang))
    cap = flats(cap, 53, 61, 28)
    pop = rev([(15, 0), (15, 8.9), (26, 8.9), (26, 4.5), (28.5, 4.5), (28.5, 0)])
    for k in range(3):         # flow flats on the poppet
        pop = pop.cut(box(15, 26, 6.8, 16, -10, 10).rotate((0, 0, 0), (1, 0, 0), 120 * k))
    return [P("CV-01", "Body", "SS 316L", body), P("CV-02", "Cap", "SS 316L", cap),
            P("CV-03", "Poppet", "PCTFE", pop, color=PL),
            P("CV-04", "Compression spring d1.0 Dm11", "SS 302", spring(26, 12, 11.0, 1.0, 6.0), True, BR),
            P("CV-05", "O-ring AS568-018", "FKM", ring(32.3, 34.08, 9.6, 11.0), True, EL)]

# ---------------------------------------------------------------- 2 orifice union
def orifice_union():
    a = rev([(0, 6.188), (10, 6.188), (10, 4.5), (18, 4.5), (18, 4.9), (16.65, 4.9), (16.65, 7.3),
             (18, 7.3), (18, 9.05), (19.5, 9.05), (19.5, 12), (34, 12), (34, 16), (0, 16)])
    b = rev([(19.5, 4.5), (19.5, 4.9), (20.85, 4.9), (20.85, 7.3), (19.5, 7.3), (19.5, 9), (21.5, 9),
             (21.5, 12), (34.2, 12), (34.2, 16), (44, 16), (44, 6.188), (34, 6.188), (34, 4.5)])
    disc = rev([(18, 1.5), (18, 9), (19.5, 9), (19.5, 2.5), (18.5, 1.5)])
    return [P("OU-01", "Body A", "SS 316L", flats(a, 2, 14, 28)),
            P("OU-02", "Body B", "SS 316L", flats(b, 35, 43, 28)),
            P("OU-03", "Orifice disc dia 3.00", "SS 316L", disc, color=BR),
            P("OU-04", "O-ring AS568-013 (upstream)", "EPDM", ring(16.65, 18, 5.52, 7.3), True, EL),
            P("OU-05", "O-ring AS568-013 (downstream)", "EPDM", ring(19.5, 20.85, 5.52, 7.3), True, EL)]

# ---------------------------------------------------------------- 3 filter
def filter_unit():
    body = rev([(0, 6.188), (10, 6.188), (10, 4.5), (16, 4.5), (16, 12), (66, 12), (66, 13.5),
                (76, 13.5), (76, 15), (88, 15), (88, 19), (0, 19)])
    cap = rev([(66, 8.5), (66, 13.45), (69, 13.45), (69, 12.1), (71.4, 12.1), (71.4, 13.45), (76, 13.45),
               (76, 15), (88, 15), (88, 19), (102, 19), (102, 6.188), (92, 6.188), (92, 4.5), (78, 4.5),
               (78, 7), (71, 7), (71, 8.5)])
    el = rev([(28, 0), (28, 9), (31, 9), (31, 8.5), (62, 8.5), (62, 10), (66, 10), (66, 8.45),
              (67.5, 8.45), (67.5, 7.1), (69.9, 7.1), (69.9, 8.45), (71, 8.45), (71, 7), (78, 7),
              (78, 4), (62, 4), (62, 7), (31, 7), (31, 0)])
    for i, x in enumerate((36, 43, 50, 57)):
        el = el.cut(ring(x - 2.5, x + 2.5, 7.9, 8.5))            # collection groove under mesh
        for ang in range(0, 180, 45):
            el = el.cut(cq.Solid.makeCylinder(2, 20, cq.Vector(x, 0, -10), cq.Vector(0, 0, 1))
                        .rotate((0, 0, 0), (1, 0, 0), ang + (22.5 if i % 2 else 0)))
    el = flats(el, 28, 31, 14)                                   # drive flats on the closed end
    return [P("FL-01", "Body", "SS 316L", flats(body, 2, 14, 34)), P("FL-02", "Cap", "SS 316L", flats(cap, 90, 100, 34)),
            P("FL-03", "Element core", "SS 316L", el.clean(), color=AL),
            P("FL-04", "Filter mesh sleeve 40 um", "SS 316L woven mesh", ring(31, 62, 8.5, 9), True, BR),
            P("FL-05", "O-ring AS568-021 (cap)", "EPDM", ring(69.3, 71.08, 12.1, 13.5), True, EL),
            P("FL-06", "O-ring AS568-015 (element)", "EPDM", ring(67.8, 69.58, 7.1, 8.5), True, EL)]

# ---------------------------------------------------------------- 4 cryogenic flange joint
def bolt_holes(s, x0, x1):
    for k in range(8):
        a = 2 * pi * k / 8 + pi / 8
        s = s.cut(cylx(x0, x1, 3.3, 35 * m.cos(a), 35 * m.sin(a)))
    return s
def flange_joint():
    fa = rev([(-30, 20), (-30, 22), (-10, 22), (-10, 45), (0, 45), (0, 31), (1.9, 31), (1.9, 26.2),
              (-0.4, 26.2), (-0.4, 22.4), (1.9, 22.4), (1.9, 20)])
    fb = rev([(2, 20), (2, 31.05), (0, 31.05), (0, 45), (10, 45), (10, 22), (30, 22), (30, 20)])
    parts = [P("FJ-01", "Flange A (spigot, seal groove)", "SS 304L", bolt_holes(fa, -12, 3)),
             P("FJ-02", "Flange B (recess)", "SS 304L", bolt_holes(fb, -1, 12)),
             P("FJ-03", "Spring-energised seal (select from vendor)", "PTFE + SS spring", ring(-0.4, 2, 22.9, 26.1), True, PL)]
    for k in range(8):
        a = 2 * pi * k / 8 + pi / 8
        y, z = 35 * m.cos(a), 35 * m.sin(a)
        screw = cylx(-17.6, -11.6, 5, y, z).fuse(cylx(-11.6, 18.4, 3, y, z)).cut(cylx(-17.6, -14.6, 2.9, y, z)).clean()
        nut = cq.Workplane("YZ", origin=(11.6, 0, 0)).center(y, z).polygon(6, 11.55).extrude(5).val().cut(cylx(11.6, 16.6, 3, y, z))
        parts += [P("FJ-04", "Screw M6x30 ISO 4762 #%d" % (k + 1), "A2-70", screw, True, PH),
                  P("FJ-05", "Washer M6 (head) #%d" % (k + 1), "A2", cylx(-11.6, -10, 6, y, z).cut(cylx(-11.6, -10, 3.2, y, z)), True, BR),
                  P("FJ-06", "Washer M6 (nut) #%d" % (k + 1), "A2", cylx(10, 11.6, 6, y, z).cut(cylx(10, 11.6, 3.2, y, z)), True, BR),
                  P("FJ-07", "Nut M6 #%d" % (k + 1), "A2-70", nut, True, PH)]
    return parts

# ---------------------------------------------------------------- 5 pneumatic pusher
def pusher():
    cyl = rev([(0, 4.46), (8, 4.46), (8, 2), (10, 2), (10, 15), (78, 15), (78, 17), (90, 17), (90, 20),
               (10, 20), (10, 32), (0, 32)])
    for k in range(4):         # M5 clearance holes on PCD 52: room for a dia 8.5 screw head beside the dia 40 wall
        a = pi / 4 + k * pi / 2
        cyl = cyl.cut(cylx(-1, 11, 2.75, 26 * m.cos(a), 26 * m.sin(a)))
    gland = rev([(70, 8), (70, 14.95), (78, 14.95), (78, 17), (90, 17), (90, 20), (96, 20), (96, 8),
                 (86.6, 8), (86.6, 10.2), (83, 10.2), (83, 8)])
    for k in range(4):         # vent holes on PCD 25: about 1 mm of wall to the rod seal groove
        a = k * pi / 2
        gland = gland.cut(cylx(69, 97, 1.25, 12.5 * m.cos(a), 12.5 * m.sin(a)))
    for a in (pi / 4, 5 * pi / 4):
        gland = gland.cut(cylx(92, 97, 2.0, 14 * m.cos(a), 14 * m.sin(a)))     # spanner drive holes
    piston = rev([(10, 0), (10, 6), (12, 6), (12, 14.95), (15, 14.95), (15, 12.8), (18.6, 12.8),
                  (18.6, 14.95), (22, 14.95), (22, 8), (110, 8), (110, 5), (122, 5), (122, 0)])
    piston = piston.cut(box(9, 11.5, -7, 7, -1, 1)).clean()     # pressure slot across the end boss
    return [P("PP-01", "Cylinder", "Al 6061-T6, hard anodised", cyl, color=AL),
            P("PP-02", "Gland", "Al 6061-T6, hard anodised", gland, color=AL),
            P("PP-03", "Piston rod", "17-4PH H1025", piston),
            P("PP-04", "Cushion ring", "Polyurethane 90 Shore A", ring(22, 26, 8, 14), True, BR),
            P("PP-05", "O-ring AS568-120 (piston)", "FKM", ring(15.4, 17.86, 12.8, 15.0), True, EL),
            P("PP-06", "O-ring AS568-114 (rod)", "FKM", ring(83.5, 85.96, 8.0, 10.2), True, EL)]

ASSEMBLIES = {
    "01_gn2_check_valve": ("GN2 pressurant check valve", check_valve),
    "02_fuel_orifice_union": ("Fuel flow-orifice union", orifice_union),
    "03_propellant_filter": ("In-line propellant filter", filter_unit),
    "04_cryogenic_flange_joint": ("Cryogenic line flange joint", flange_joint),
    "05_pneumatic_pusher": ("Pneumatic pusher actuator", pusher),
}

# ---------------------------------------------------------------- checks
def overlap_and_contact(parts):
    over, adj = [], {i: set() for i in range(len(parts))}
    for i, j in itertools.combinations(range(len(parts)), 2):
        a, b = parts[i].solid, parts[j].solid
        d = a.distance(b)
        if d < 0.11:
            adj[i].add(j); adj[j].add(i)
        if d < 1e-6:
            v = sum(s.Volume() for s in a.intersect(b).Solids())
            if v > 0.05:
                over.append((parts[i].name, parts[j].name, round(v, 2)))
    seen, st = {0}, [0]
    while st:
        for j in adj[st.pop()]:
            if j not in seen:
                seen.add(j); st.append(j)
    return over, [parts[i].name for i in adj if i not in seen]

def joined(solids, x0, x1, p, q, R=60):
    """True if points p and q lie in the same empty region around the given solids."""
    fluid = cylx(x0, x1, R).cut(*solids)
    for reg in fluid.Solids():
        if reg.isInside(cq.Vector(*p)):
            return reg.isInside(cq.Vector(*q))
    raise ValueError("start point %s is not in empty space" % (p,))

def gap(solid, x0, x1, ri, ro):
    """Remove a 0.02 mm sliver so that a metal-to-metal joint counts as a leak path."""
    return solid.cut(ring(x0, x1, ri, ro))

def flow_tests():
    """Each row: (assembly, test, expected, got). Metal joints are opened by 0.02 mm; only seals may hold."""
    rows = []
    def t(a, name, exp, got): rows.append((a, name, exp, got))
    # check valve
    s = [p.solid for p in check_valve()]
    s[1] = gap(gap(gap(s[1], 40, 52, 11.98, 12), 52, 52.02, 11.9, 16), 40, 40.02, 10.9, 12)
    inlet, outlet, outside = (0.5, 0, 0), (61.5, 0, 0), (30, 40, 0)
    t("check valve", "closed on seat: inlet separated from outlet", False, joined(s, 0, 62, inlet, outlet))
    opened = [s[0], s[1], s[2].translate((2, 0, 0)), s[4]]   # spring omitted: it is porous
    t("check valve", "poppet lifted 2 mm: inlet reaches outlet", True, joined(opened, 0, 62, inlet, outlet))
    t("check valve", "O-ring fitted: no external leak", False, joined(s, 0, 62, outlet, outside))
    t("check valve", "O-ring removed: external leak appears", True, joined(s[:4], 0, 62, outlet, outside))
    # orifice union
    s = [p.solid for p in orifice_union()]
    s[1] = gap(gap(s[1], 21.5, 34.2, 11.98, 12), 19.5, 19.52, 4.4, 9.0)
    s[0] = gap(s[0], 17.98, 18, 4.4, 9.05)
    inlet, outlet = (0.5, 0, 0), (43.5, 0, 0)
    t("orifice union", "inlet reaches outlet", True, joined(s, 0, 44, inlet, outlet))
    t("orifice union", "orifice plugged: no bypass", False, joined(s + [cylx(18, 19.5, 2.6)], 0, 44, inlet, outlet))
    t("orifice union", "O-rings fitted: no external leak", False, joined(s, 0, 44, inlet, outside))
    t("orifice union", "O-rings removed: external leak appears", True, joined(s[:3], 0, 44, inlet, outside))
    # filter
    s = [p.solid for p in filter_unit()]
    s[1] = gap(gap(gap(gap(s[1], 76, 88, 14.98, 15), 88, 88.02, 14.9, 19), 76, 76.02, 13.4, 15), 66, 66.02, 11, 13.45)
    inlet, outlet = (0.5, 0, 0), (101.5, 0, 0)
    t("filter", "flow path open (mesh treated as porous)", True, joined(s[:3] + s[4:], 0, 102, inlet, outlet))
    t("filter", "mesh blocked: no bypass around element", False, joined(s, 0, 102, inlet, outlet))
    t("filter", "O-rings fitted: no external leak", False, joined(s, 0, 102, inlet, outside))
    t("filter", "cap O-ring removed: external leak appears", True, joined(s[:4] + s[5:], 0, 102, inlet, outside))
    # flange joint
    s = [p.solid for p in flange_joint()][:3]
    s[1] = gap(s[1], 0, 0.02, 31, 46)
    bore, out = (-29.5, 0, 0), (-20, 55, 0)
    t("flange joint", "seal fitted: no external leak", False, joined(s, -30, 30, bore, out))
    t("flange joint", "seal removed: external leak appears", True, joined(s[:2], -30, 30, bore, out))
    # pusher
    pp = pusher(); s = [p.solid for p in pp]
    press, vent = (0.5, 0, 0), (96.5, 12.5, 0)
    t("pusher", "piston seal fitted: pressure side separated from vent", False, joined(s, 0, 123, press, vent))
    t("pusher", "piston seal removed: leak to vent appears", True, joined(s[:4] + s[5:], 0, 123, press, vent))
    for x in (0, 22, 44):
        moved = [s[0], s[1], s[2].translate((x, 0, 0)), s[3].translate((x, 0, 0)), s[4].translate((x, 0, 0)), s[5]]
        over, _ = overlap_and_contact([P("", n.name, "", m_) for n, m_ in zip(pp, moved)])
        t("pusher", "stroke %d mm: no interference" % x, [], over)
    return rows

def export(key, title, parts):
    out = ROOT / key / "cad"
    (out / "parts").mkdir(parents=True, exist_ok=True)
    asm = cq.Assembly(name=key)
    for p in parts:
        asm.add(cq.Workplane(obj=p.solid), name=p.name.replace(" ", "_").replace("#", "n"), color=cq.Color(*p.color))
        if not p.buy:
            cq.exporters.export(p.solid, str(out / "parts" / ("%s.step" % p.pid)))
    asm.export(str(out / ("%s_assembly.step" % key)))

def main():
    ok = True
    lines = ["# Geometry and flow-path checks", "", "Run `python scripts/build.py` to reproduce.", "",
             "| Assembly | Bodies | Valid solids | Overlaps | Unconnected |", "|---|---|---|---|---|"]
    for key, (title, fn) in ASSEMBLIES.items():
        parts = fn()
        bad = [p.name for p in parts if len(p.solid.Solids()) != 1 or not p.solid.isValid()]
        over, loose = overlap_and_contact(parts)
        ok &= not (bad or over or loose)
        lines.append("| %s | %d | %s | %s | %s |" % (title, len(parts), "yes" if not bad else bad, over or "none", loose or "none"))
        export(key, title, parts)
        re = cq.importers.importStep(str(ROOT / key / "cad" / ("%s_assembly.step" % key))).solids().size()
        ok &= re == len(parts)
        print(key, "bodies", len(parts), "reimported", re, "bad", bad, "overlaps", over, "loose", loose)
    lines += ["", "| Assembly | Flow / leak test | Result |", "|---|---|---|"]
    for a, name, exp, got in flow_tests():
        good = exp == got
        ok &= good
        lines.append("| %s | %s | %s |" % (a, name, "pass" if good else "**FAIL**"))
        print(("pass " if good else "FAIL ") + a + " | " + name)
    lines += ["", "These are geometric checks. They do not replace proof, leak or flow testing of hardware."]
    (ROOT / "CHECKS.md").write_text("\n".join(lines) + "\n")
    print("ALL PASS" if ok else "PROBLEMS FOUND")

if __name__ == "__main__":
    main()
