"""Detailed A3 drawings of all five components, measured from the CAD models. Author: Vimal.
Writes one PDF per component and one DXF per sheet (DXF opens in SolidWorks, AutoCAD and others).
Sheet geometry is in paper mm; dimensions carry the view scale, so they read true model size."""
import math as m, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cadquery as cq
import build, docs
from sheetlib import *

ROOT = build.ROOT
FITS = {  # ISO 286 limits in mm for the nominal sizes used here
 "22 H8": ("+0.033", "0"), "18 H8": ("+0.027", "0"), "17 H8": ("+0.027", "0"), "16 H8": ("+0.027", "0"), "27 H8": ("+0.033", "0"),
 "30 H8": ("+0.033", "0"), "62.1 H8": ("+0.046", "0"), "18.1 H9": ("+0.052", "0"), "18 h9": ("0", "-0.043"), "62 h7": ("0", "-0.030"),
 "21.9 f7": ("-0.020", "-0.041"), "26.9 f7": ("-0.020", "-0.041"), "29.9 f7": ("-0.020", "-0.041"), "16.9 f7": ("-0.016", "-0.034"), "16 f7": ("-0.016", "-0.034")}

REV = {"PP-01": ("C", "Flange dia 64 and PCD 52: clearance for M5 screw heads"), "PP-02": ("C", "4 vents dia 2.5 on PCD 25: thicker wall at seal groove"),
       "05-ASSY": ("C", "PP-01 and PP-02 changed to Rev C")}

# Part data. All x values are model stations.  I inner diameters, L/R outer diameters dimensioned at the left/right end,
# B/T lengths below/above, G geometric tolerances, D datum, F finish, N leaders, det detail views, end views with their callouts.
D8 = 2.75
S = {
"CV-01": dict(k=2.5, I=[(12.376, 5, "M14x1.5-6H"), (8, 12, "%%c<> +0.1/0"), (18, 20.5, "%%c<> H8"), (22, 36, "%%c<> H8"), (24, 47, "M24x1.5-6H")],
  L=[(32, 0, 1, "%%c<>")], B=[(0, 10, 1), (10, 14, 1), (14, 28, 1), (28, 40, 1), (0, 52, 2)],
  G=[((31, 11), (2, 24), "RUN", "0.05", "A"), ((52, 14), (12, -2), "PERP", "0.03", "A")], D=((25, -9), 8), F=[((30, -11), "0.8", 1)],
  det=[dict(c=(14.6, 5.2), r=D8, k=8, H=[(14, 15, 1)], N=[((14.5, 5), (-10, 16), "%%c10 SEAT LAND", -1), ((13, 4), (-8, -8), "%%c8 +0.1/0", -1)],
            G=[((15, 4.5), (6, -6), "FLAT", "0.01", None)], F=[], note="Seat: lap, Ra 0.4"),
       dict(c=(40, 11.5), r=D8, k=8, N=[((40, 11.3), (10, -8), "LEAD-IN 20%%d x 1|TO %%c22 H8", 1), ((38.6, 11), (-8, -10), "%%c22 H8", -1)], note="Chamfer at machining, not in model")],
  ends=[("L", 28, "2 FLATS, 2 TO 12 FROM LEFT FACE")], fits=["18 H8", "22 H8"],
  notes=["Port M14x1.5 to ISO 6149-1: add spot face and seal chamfer; check 10 mm thread depth against the standard.", "Seat face: lapped, Ra 0.4. Break its edges 0.05 max.", "O-ring bore 22 H8: Ra 0.8."]),
"CV-02": dict(k=2.5, I=[(13, 35, "%%c<>"), (8, 45, "%%c<>"), (12.376, 57, "M14x1.5-6H")], L=[(21.9, 28, 1, "%%c<> f7"), (24, 41, 2, "M24x1.5-6g")], R=[(32, 62, 1, "%%c<>")],
  B=[(28, 38, 1), (38, 52, 1), (28, 62, 2)], T=[(28, 32, 1), (28, 40, 2), (52, 62, 1)],
  G=[((52, 14), (-24, 25), "PERP", "0.03", "A")], D=((30, -10.95), -7),
  det=[dict(c=(33.2, 10.3), r=D8, k=8, H=[(32, 34.4, 1)], N=[((33.2, 9.6), (4, -14), "%%c19.2 0/-0.05|Ra 0.8, R0.2 CORNERS", 1)], G=[((33.8, 9.6), (-30, -14), "RUN", "0.05", "A")], note="O-ring groove, AS568-018")],
  ends=[("L", None, None, [((-8.5, 0), (-6, 20), "3 SLOTS ACROSS FACE|4 WIDE x 3 DEEP, 60%%d APART", 1)]), ("R", 28, "2 FLATS ON FLANGE")], fits=["21.9 f7"],
  notes=["O-ring groove 2.4 wide, Ra 0.8, corner radius 0.2.", "The left face is the 2 mm lift stop for the poppet.", "Port M14x1.5 to ISO 6149-1.", "Tighten until the flange meets the body. Torque to be set by thread test."]),
"CV-03": dict(k=4, L=[(17.8, 15, 1, "%%c<> 0/-0.05")], R=[(9, 28.5, 1, "%%c<>")], B=[(15, 26, 1), (15, 28.5, 2)],
  G=[((15, 5), (-48, 0), "PERP", "0.02", "A")], D=((22, 8.9), 8),
  ends=[("L", None, None, [((0, 0), (12, 24), "SEAL FACE Ra 0.4", 1)], [("H", -6.8, 0, -1)]), ("R", None, None, [((4.2, 1.5), (14, 22), "%%c9 SPRING SPIGOT", 1)])], fits=[],
  notes=["3 flow flats at 120 deg, 6.8 from the axis, along the full 11 mm length.", "Seal face: Ra 0.4, no tool marks across the seat land."]),
"OU-01": dict(k=2.5, I=[(12.376, 5, "M14x1.5-6H"), (9, 13, "%%c<> +0.1/0"), (24, 28, "M24x1.5-6H")], L=[(32, 0, 1, "%%c<>")], B=[(0, 10, 1), (10, 18, 1), (0, 34, 2)],
  G=[((34, 14), (12, -2), "PERP", "0.03", "A")],
  det=[dict(c=(18, 7.2), r=D8, k=8, H=[(16.65, 18, 1), (18, 19.5, -1)], N=[((17.3, 7.3), (-8, 14), "%%c14.6", -1), ((17.3, 4.9), (-8, -12), "%%c9.8", -1), ((19.2, 9.05), (9, 10), "%%c18.1 H9", 1)],
            G=[((18, 8.2), (9, -2), "FLAT", "0.02", None)], D=((18.7, 9.05), -9), note="Face groove, AS568-013, Ra 0.8")],
  ends=[("L", 28, "2 FLATS, 2 TO 14 FROM LEFT FACE"), ("R", None, None, [])], fits=["18.1 H9"],
  notes=["Face groove: inside dia 9.8, outside dia 14.6, 1.35 deep, Ra 0.8.", "The 1.5 mm deep recess locates the orifice disc.", "Port M14x1.5 to ISO 6149-1."]),
"OU-02": dict(k=2.5, I=[(9, 28, "%%c<> +0.1/0"), (12.376, 39, "M14x1.5-6H")], L=[(18, 19.5, 1, "%%c<> h9"), (24, 22, 2, "M24x1.5-6g")], R=[(32, 44, 1, "%%c<>")],
  B=[(19.5, 34, 1), (34, 44, 1), (19.5, 44, 2)], T=[(19.5, 21.5, 1), (19.5, 34.2, 2)], G=[((34.2, 14), (4, 25), "PERP", "0.03", "A")], D=((20.5, -9), -11),
  det=[dict(c=(20.4, 7.2), r=D8, k=8, H=[(19.5, 20.85, 1)], N=[((20.2, 7.3), (10, 10), "%%c14.6", 1), ((20.2, 4.9), (10, -10), "%%c9.8", 1)], G=[((19.5, 8.2), (-26, -2), "FLAT", "0.02", None)], note="Face groove, AS568-013, Ra 0.8")],
  ends=[("L", None, None, []), ("R", 28, "2 FLATS ON FLANGE")], fits=["18 h9"],
  notes=["Face groove: inside dia 9.8, outside dia 14.6, 1.35 deep, Ra 0.8.", "The 0.2 mm gap to Body A at the flange is intended: it shows that the disc is clamped.", "Port M14x1.5 to ISO 6149-1."]),
"OU-03": dict(k=4, L=[(18, 18, 1, "%%c<> h9")], B=[(18, 19.5, 1)], G=[((18.75, 9), (8, 5), "CONC", "0.05", "A"), ((18, 7), (-42, 4), "FLAT", "0.01", None), ((19.5, 7), (12, -6), "FLAT", "0.01", None)],
  det=[dict(c=(18.9, 2.2), r=1.8, k=12, H=[(18, 18.5, 1)], N=[((18.35, 1.5), (-10, -8), "%%c3.00 +0.02/0", -1), ((19.5, 2.5), (8, -4), "%%c5", 1), ((19, 2), (8, -14), "45%%d BACK CHAMFER", 1), ((18, 1.5), (-12, 8), "SHARP EDGE|NO BURR", -1)],
            D=((18.3, 1.5), -7), note="Orifice edge")],
  ends=[("L", None, None, [((0, 1.5), (8, 26), "UPSTREAM FACE: MARK", 1)]), ("R", None, None, [])], fits=["18 h9"],
  notes=["Upstream (left) edge of the 3.00 bore: sharp, no burr, no chamfer.", "Mark the upstream face and a serial number clear of the seal area.", "Flow-calibrate each disc with water at 0.5 MPa and record Cd (0.61 assumed in the calculation)."]),
"FL-01": dict(k=2, I=[(12.376, 5, "M14x1.5-6H"), (9, 13.5, "%%c<>"), (24, 40, "%%c<>"), (27, 70, "%%c<> H8"), (30, 83, "M30x1.5-6H")], L=[(38, 0, 1, "%%c<>")],
  B=[(0, 10, 1), (10, 16, 1), (16, 66, 1), (66, 76, 1), (0, 88, 2)], G=[((50, 12), (4, 24), "RUN", "0.1", "A"), ((88, 17), (12, -2), "PERP", "0.03", "A")], D=((74, -13.5), 8), F=[((55, -12), "1.6", 1)],
  det=[dict(c=(76, 14.2), r=D8, k=8, N=[((76, 13.8), (10, -8), "LEAD-IN 20%%d x 1|TO %%c27 H8", 1), ((74.6, 13.5), (-8, -10), "%%c27 H8|Ra 0.8", -1)], note="Chamfer at machining, not in model")],
  ends=[("L", 34, "2 FLATS, 2 TO 14 FROM LEFT FACE"), ("R", None, None, [])], fits=["27 H8"],
  notes=["O-ring land 27 H8: Ra 0.8.", "Port M14x1.5 to ISO 6149-1.", "Flush and cap both ports after cleaning."]),
"FL-02": dict(k=2, I=[(17, 68.7, "%%c<> H8"), (14, 74.7, "M14x1-6H"), (9, 84, "%%c<>"), (12.376, 97, "M14x1.5-6H")], L=[(26.9, 66, 1, "%%c<> f7"), (30, 78, 2, "M30x1.5-6g")], R=[(38, 102, 1, "%%c<>")],
  B=[(66, 71, 1), (71, 78, 1), (78, 92, 1), (66, 102, 2)], T=[(66, 69, 1), (66, 76, 2), (88, 102, 1)], G=[((88, 17), (-24, 25), "PERP", "0.03", "A")], D=((67.4, -13.45), -7),
  det=[dict(c=(70.2, 12.8), r=D8, k=8, H=[(69, 71.4, 1)], N=[((70.2, 12.1), (6, -14), "%%c24.2 0/-0.05|Ra 0.8", 1)], note="O-ring groove, AS568-021"),
       dict(c=(69.6, 8.2), r=D8, k=8, N=[((68, 8.5), (-8, -10), "%%c17 H8|Ra 0.8", -1), ((71.6, 7), (8, -8), "M14x1-6H", 1)], G=[((68.5, 8.5), (-30, 8), "RUN", "0.05", "A")], note="Element seal bore")],
  ends=[("R", 34, "2 FLATS ON FLANGE")], fits=["26.9 f7", "17 H8"],
  notes=["O-ring groove 2.4 wide, Ra 0.8, corner radius 0.2.", "17 H8 seals the element O-ring (AS568-015): Ra 0.8.", "Port M14x1.5 to ISO 6149-1."]),
"FL-03": dict(k=3, I=[(14, 46.5, "%%c<>"), (8, 74, "%%c<>")], L=[(18, 28, 1, "%%c<>")], R=[(14, 78, 1, "M14x1-6g"), (16.9, 71, 2, "%%c<> f7"), (20, 66, 3, "%%c<>")],
  B=[(28, 31, 1), (31, 62, 1), (62, 66, 1), (28, 71, 2), (28, 78, 3)], T=[(28, 36, 1, "<>", 0), (36, 57, 1, "3 x 7 = <>", 0)],
  G=[((60.7, 8.5), (-2, 22), "RUN", "0.05", "A")], D=((66.8, 8.45), 9), N=[((31.8, 8.5), (-15, 21), "%%c17 MESH SEAT", -1)],
  det=[dict(c=(68.7, 7.8), r=D8, k=8, H=[(67.5, 69.9, 1)], N=[((68.7, 7.1), (4, -14), "%%c14.2 0/-0.05|Ra 0.8", 1)], note="O-ring groove, AS568-015"),
       dict(c=(36, 7.6), r=4.4, k=5, H=[(33.5, 38.5, 1)], N=[((37.9, 7.9), (12, -8), "%%c15.8", 1), ((38, 7.3), (10, -16), "4 HOLES %%c4 THRU|PER GROOVE", 1)], note="Collection groove, 4 places")],
  ends=[("L", 14, "2 DRIVE FLATS, 0 TO 3")], fits=["16.9 f7"],
  notes=["4 grooves 5 wide. Each has 4 cross-holes dia 4 through the axis (8 openings) at 45 deg. Alternate grooves are turned 22.5 deg.", "Wrap 40 um mesh over dia 17. Weld or braze the seam and ends; bubble-point test.", "Electropolish and clean to the required level."]),
"FJ-01": dict(k=1, rot=67.5, I=[(40, -20, "%%c<>")], L=[(44, -30, 1, "%%c<>")], R=[(62, 1.9, 1, "%%c<> h7"), (70, 0, 2, "PCD %%c<>", 0), (90, 0, 3, "%%c<>")], B=[(-30, -10, 1), (-10, 0, 1), (-30, 1.9, 2)],
  G=[((0, 42), (14, 8), "PERP", "0.05", "A")], cy=218,
  det=[dict(c=(0.6, 24.3), r=4.4, k=5, H=[(-0.4, 1.9, 1)], N=[((1.2, 26.2), (12, 6), "%%c52.4", 1), ((1.2, 22.4), (12, -8), "%%c44.8", 1)], G=[((-0.4, 24.6), (-34, 10), "FLAT", "0.05", None)], note="Seal groove, Ra 0.4 circular lay"),
       dict(c=(0.8, 31), r=D8, k=8, H=[(0, 1.9, 1)], N=[((1.4, 31), (8, 12), "%%c62 h7", 1)], D=((0.7, 31), 9), note="Locating spigot")],
  ends=[("R", None, None, [((0, 38.3), (18, 14), "8x %%c6.6 THRU|EQUALLY SPACED", 1)], [], ("POS", "%%c0.2", "A"))], fits=["62 h7"],
  notes=["8 holes dia 6.6 on PCD 70 at 45 deg spacing, position dia 0.2 to A. Section turned to pass through a hole.", "Seal groove 2.3 deep from the spigot face. Confirm the gland with the seal vendor.", "Stub 44 / 40 for orbital TIG weld to the line.", "Clean and degrease for liquid-oxygen service."]),
"FJ-02": dict(k=1, rot=67.5, I=[(40, 20, "%%c<>")], L=[(70, 0, 1, "PCD %%c<>", 0), (90, 0, 2, "%%c<>")], R=[(44, 30, 1, "%%c<>")], B=[(0, 10, 1), (10, 30, 1), (0, 30, 2)],
  G=[((0, 42), (-42, 8), "PERP", "0.05", "A")], cy=218,
  det=[dict(c=(1.2, 30.4), r=D8, k=8, H=[(0, 2, 1)], N=[((0.9, 31.05), (-8, 14), "%%c62.1 H8", -1)], D=((1.3, 31.05), -9), G=[((2, 28.8), (-32, -12), "FLAT", "0.03", None)], note="Recess and seal face, Ra 0.4")],
  ends=[("L", None, None, [((0, 38.3), (18, 14), "8x %%c6.6 THRU|EQUALLY SPACED", 1)], [], ("POS", "%%c0.2", "A")), ("R", None, None, [])], fits=["62.1 H8"],
  notes=["8 holes dia 6.6 on PCD 70 at 45 deg spacing, position dia 0.2 to A. Section turned to pass through a hole.", "Recess floor is the seal face: Ra 0.4, circular lay, no radial scratches.", "Stub 44 / 40 for orbital TIG weld to the line.", "Clean and degrease for liquid-oxygen service."]),
"PP-01": dict(k=1.5, rot=45, I=[(30, 42, "%%c<> H8"), (34, 85, "M34x1.5-6H")], L=[(52, 0, 1, "PCD %%c<>", 0), (64, 0, 2, "%%c<>")], R=[(40, 90, 1, "%%c<>")], B=[(0, 10, 1), (10, 78, 1), (0, 90, 2)],
  G=[((56, 15), (-6, 14), "CYL", "0.02", None), ((90, 18.5), (14, 8), "PERP", "0.05", "A"), ((0, 30), (-40, 8), "PERP", "0.05", "A")], D=((64, -15), 8), F=[((22, -15), "0.4", 1)],
  det=[dict(c=(8, 3.2), r=4.4, k=5, H=[(8, 10, 1)], N=[((9, 2), (12, -10), "%%c4", 1), ((6, 4.46), (-10, 10), "M10x1-6H|8 DEEP", -1)], note="Gas port"),
       dict(c=(78, 16), r=D8, k=8, N=[((78, 15.4), (10, -8), "LEAD-IN 20%%d|TO %%c30 H8", 1)], note="Chamfer at machining, not in model")],
  ends=[("L", None, None, [((0, 28.75), (16, 14), "4x %%c5.5 THRU|EQUALLY SPACED", 1)])], fits=["30 H8"],
  notes=["Hard anodise 25 um. Hone the bore to 30 H8 and Ra 0.4 after anodising.", "4 mounting holes dia 5.5 on PCD 52 for M5 socket head screws. Section turned to pass through a hole.", "Port M10x1 to ISO 6149-1."]),
"PP-02": dict(k=2, rot=90, I=[(16, 73, "%%c<> H8")], L=[(29.9, 70, 1, "%%c<> f7"), (34, 79, 2, "M34x1.5-6g")], R=[(25, 96, 1, "PCD %%c<>", 0), (40, 96, 2, "%%c<>")], B=[(70, 78, 1), (78, 90, 1), (70, 96, 2)], T=[(70, 83, 1)],
  G=[((72, 14.95), (-46, 14), "CONC", "0.05", "A"), ((90, 18.5), (8, 12), "PERP", "0.05", "A")], D=((79.5, -8), 6),
  det=[dict(c=(84.8, 9.1), r=D8, k=8, H=[(83, 86.6, 1)], N=[((84.8, 10.2), (6, 16), "%%c20.4 +0.05/0|Ra 0.8", 1), ((82.6, 8), (-8, -8), "%%c16 H8", -1)], note="Rod seal groove, AS568-114")],
  ends=[("L", None, None, []), ("R", None, None, [((0, 13.7), (16, 14), "4x %%c2.5 VENT, THRU", 1), ((9.9, -9.9), (14, -26), "2x %%c4 x 4 DEEP, SPANNER|14 FROM AXIS", 1)])], fits=["16 H8", "29.9 f7"],
  notes=["4 vent holes dia 2.5 on PCD 25. Never plug them or connect them to pressure.", "Rod seal groove 3.6 wide, Ra 0.8.", "Spanner holes are midway between the vent holes.", "Hard anodised."]),
"PP-03": dict(k=1.5, L=[(12, 10, 1, "%%c<>"), (29.9, 12, 2, "%%c<> f7")], R=[(16, 110, 1, "%%c<> f7")], N=[((117, 5), (6, 22), "M10x1.5-6g", 1)], B=[(10, 22, 1), (22, 110, 1), (10, 122, 2)],
  G=[((20.5, 14.95), (-16, 12), "RUN", "0.03", "A"), ((22, 11), (14, 6), "PERP", "0.03", "A")], D=((62, 8), 9), F=[((84, 8), "0.4", 1)],
  det=[dict(c=(16.8, 13.6), r=4.4, k=5, H=[(15, 18.6, 1), (12, 15, -1)], N=[((16.8, 12.8), (10, -10), "%%c25.6 0/-0.05|Ra 0.8", 1)], note="Piston seal groove, AS568-120")],
  ends=[("L", None, None, [((3, 0), (14, 24), "SLOT 2 WIDE x 1.5 DEEP|ACROSS END BOSS", 1)]), ("R", None, None, [])], fits=["16 f7", "29.9 f7"],
  notes=["17-4PH, condition H1025.", "The cross slot lets gas reach the full piston face at the start of the stroke.", "Seal surfaces Ra 0.4."]),
}

def scale_txt(k): return "%g:1" % k

def part_sheet(part, spec, sheet_no, mass):
    s0 = part.solid; s = s0.rotate((0, 0, 0), (1, 0, 0), spec["rot"]) if spec.get("rot") else s0
    bb = s0.BoundingBox(); k = spec["k"]; name = part.name
    sh = Sheet(name[0].upper() + name[1:], part.pid, part.mat, scale_txt(k), sheet_no, mass, **({"rev": REV[part.pid]} if part.pid in REV else {}))
    dias, xs = model_sizes(s0); near = lambda v, st: any(abs(v - q) < .011 for q in st)
    chk = lambda what, v, st, on=1: CheckLog.add(part.pid, what, v, near(v, st)) if on else None
    x0, x1 = bb.xmin, bb.xmax; od = max(dias)
    cx, cy = 152, spec.get("cy", 222); tf = lambda x, z: (cx + (x - (x0 + x1) / 2) * k, cy + z * k)
    nt, nb = max([t[2] for t in spec.get("T", [])] + [0]), max([t[2] for t in spec.get("B", [])] + [0])
    polys = section(s)
    for p in polys:
        for q in polys_of(p): sh.hatch(Polygon([tf(*c) for c in q.exterior.coords], [[tf(*c) for c in r.coords] for r in q.interiors]))
    half = s.intersect(box(x0 - 1, x1 + 1, 0, 100, -100, 100))
    sec_edges = visible([half], (0, -1, 0), (1, 0, 0)); sh.edges(sec_edges, tf)
    sh.centre(tf(x0 - 7 / k, 0), tf(x1 + 7 / k, 0))
    top, bot, lft, rgt = cy + od / 2 * k, cy - od / 2 * k, tf(x0, 0)[0], tf(x1, 0)[0]
    for d, x, t in spec.get("I", []):
        chk("inner dia", d, dias); a, b = tf(x, -d / 2), tf(x, d / 2); sh.lin(a, a, b, k, 90, t)
    for side, key in ((-1, "L"), (1, "R")):
        for it in spec.get(key, []):
            d, x, lv, t = it[:4]; chk("outer dia", d, dias, it[4] if len(it) > 4 else 1)
            bx = lft - 2 - 9 * lv if side < 0 else rgt + 2 + 9 * lv
            if len(it) > 4:
                for z in (d / 2, -d / 2): sh.centre(tf(x - 3 * side * 0 - 2 / k, z), tf(x + 2 / k, z))
            sh.lin((bx, cy), tf(x, -d / 2), tf(x, d / 2), k, 90, t)
    for key, base, sg in (("B", bot, -1), ("T", top, 1)):
        for it in spec.get(key, []):
            a, b, lv = it[:3]; t = it[3] if len(it) > 3 else "<>"; on = it[4] if len(it) > 4 else 1
            chk("length to x", a, xs, on); chk("length to x", b, xs, on)
            y = base + sg * (2 + 6.5 * lv); sh.lin((tf(a, 0)[0], y), (tf(a, 0)[0], base), (tf(b, 0)[0], base), k, 0, t)
    for tip, off, kind, tol, dt in spec.get("G", []):
        t = tf(*tip); sh.fcf(t, (t[0] + off[0], t[1] + off[1]), kind, tol, dt)
    if spec.get("D"): (x, z), dy = spec["D"]; t = tf(x, z); sh.datum(t, (t[0], t[1] + dy))
    for tip, ra, up in spec.get("F", []): sh.finish(tf(*tip), ra, up)
    for tip, off, t, sd in spec.get("N", []): q = tf(*tip); sh.leader(q, (q[0] + off[0], q[1] + off[1]), t, sd)
    sh.label(cx, bot - 2 - 6.5 * nb - 7.5, "SECTION ON AXIS", "SCALE " + scale_txt(k))
    # detail views and end views share the lower row
    cells = [("E", e) for e in spec["ends"]] + [("D", d) for d in spec.get("det", [])]
    n = len(cells); w = 264 / n; letter = iter("BCDE"); vy = 92
    letters = {}
    for i, (typ, c) in enumerate(cells):
        ex = 11 + w * (i + .5)
        if typ == "E":
            nm, af, aft = c[0], c[1], c[2]; ns = c[3] if len(c) > 3 else []; ds = c[4] if len(c) > 4 else []; fr = c[5] if len(c) > 5 else None
            nrm, xd = ((-1, 0, 0), (0, -1, 0)) if nm == "L" else ((1, 0, 0), (0, 1, 0))
            k2 = next(q for q in (4, 3, 2.5, 2, 1.5, 1.2, 1, .8, .7, .6, .5) if od * q <= 54)
            g = lambda u, v: (ex + u * k2, vy + v * k2)
            ev = visible([s], nrm, xd)
            if part.pid == "FL-03": ev = [e for e in ev if len(e) == 2 or max(abs(q[0]) for q in e) > 7.02]   # drop hidden-line artefacts behind the closed end
            sh.edges(ev, g); r = od / 2 * k2 + 3
            sh.centre((ex - r, vy), (ex + r, vy)); sh.centre((ex, vy - r), (ex, vy + r))
            if part.pid.startswith("FJ"): sh.circle((ex, vy), 35 * k2, "CENTER")
            if part.pid == "PP-01": sh.circle((ex, vy), 26 * k2, "CENTER")
            rr = od / 2 * k2; ly = vy - rr - 13
            if af:
                CheckLog.add(part.pid, "across flats", af, any(f.geomType() == "PLANE" and abs(abs(f.Center().y) - af / 2) < .01 and abs(f.normalAt().y) > .99 for f in s0.Faces()))
                if part.pid != "FL-03":   # flats sit behind the end face in this view: hidden lines
                    hh = m.sqrt((od / 2) ** 2 - (af / 2) ** 2)
                    for q in (-1, 1): sh.line(g(q * af / 2, -hh), g(q * af / 2, hh), "HIDDEN")
                sh.lin((ex, vy - rr - 8), g(-af / 2, 0), g(af / 2, 0), k2, 0, "<> A/F"); sh.text(ex, vy - rr - 12, aft, 2, "CENTER", layer="DIM"); ly -= 4
            for h, a, b, lv in ds:
                CheckLog.add(part.pid, "flat to axis", abs(a - b), any(f.geomType() == "PLANE" and abs(abs(f.Center().y) - abs(a - b)) < .01 for f in s0.Faces()))
                sh.lin((ex, vy - rr - 8), g(a, 0), g(b, 0), k2, 0); 
            for tip, off, t, sd in ns:
                q = g(*tip); kn = (ex + (rr * .55 if sd > 0 else -rr * .55) , vy + rr + 9) if off[1] > 0 else (ex + off[0], vy - rr - 9)
                sh.leader(q, kn, t, sd)
                if off[1] < 0: ly -= 7
            if fr: sh.fcf_free = None; fx, fy = ex + rr * .55 + 4, vy + rr + 13; sh.frame_only((fx, fy), *fr)
            sh.label(ex, ly - 3, "LEFT END VIEW" if nm == "L" else "RIGHT END VIEW", "SCALE " + scale_txt(k2))
        else:
            L = next(letter); (xc, zc), r, k2 = c["c"], c["r"], c["k"]
            t = tf(xc, zc); sh.circle(t, r * k, "THIN"); sh.text(t[0] + r * k * .72 + 1.6, t[1] + r * k * .72 + 1.6, L, 3.2, bold=True)
            g = lambda x, z: (ex + (x - xc) * k2, vy + (z - zc) * k2); disc = Point(xc, zc).buffer(r, 128)
            for p in polys:
                for q in polys_of(p.intersection(disc)): sh.hatch(Polygon([g(*v) for v in q.exterior.coords], [[g(*v) for v in rr.coords] for rr in q.interiors]), gap=2.6)
            for e in sec_edges:
                cl = LineString(e).intersection(disc)
                for q in ([cl] if cl.geom_type == "LineString" else getattr(cl, "geoms", [])):
                    if q.geom_type == "LineString" and q.length > .01: sh.pline([g(*v) for v in q.coords])
            sh.circle((ex, vy), r * k2, "THIN"); R = r * k2
            for a, b, sg in c.get("H", []):
                chk("detail length", a, xs); chk("detail length", b, xs)
                sh.lin((ex, vy + sg * (R + 6)), (g(a, 0)[0], vy + sg * (R * .55)), (g(b, 0)[0], vy + sg * (R * .55)), k2)
            for tip, off, tx, sd in c.get("N", []): q = g(*tip); kx = ex + sd * (R * .55 + 3) if abs(off[1]) > 11 else ex + sd * (R + 1); sh.leader(q, (kx, vy + (off[1] / 16) * (R + 6)), tx, sd)
            for tip, off, kind, tol, dt in c.get("G", []):
                q = g(*tip); fw = 26 if dt else 20; left = off[0] < 0
                sh.fcf(q, (ex - R - 4 - fw + 14 if left else ex + R - 8, vy + (R + 5 if off[1] > 3 else -R - 10)), kind, tol, dt)
            if c.get("D"): (x, z), dy = c["D"]; q = g(x, z); sh.datum(q, (q[0], q[1] + dy))
            sh.label(ex, vy - R - 17, "DETAIL " + L, "SCALE %s   %s" % (scale_txt(k2), c.get("note", "")))
    # right column
    sh.iso([s0], 322, 252, 50, 52); sh.iso([s0.cut(box(-100, 300, -100, 0, 0, 100))], 381, 252, 50, 52)
    sh.text(322, 220, "ISOMETRIC", 2.4, "CENTER", True); sh.text(381, 220, "CUTAWAY", 2.4, "CENTER", True)
    y = 208
    if spec["fits"]:
        rows = []
        for f in spec["fits"]:
            v = float(f.split()[0]); u, l = FITS[f]; chk("fit", v, dias)
            rows.append(["%%c" + f, u, l, "%.3f" % (v + float(u)), "%.3f" % (v + float(l))])
        y = sh.table(297, y, [("FIT", 24), ("UPPER", 19), ("LOWER", 19), ("MAX SIZE", 24), ("MIN SIZE", 24)], rows, "FIT LIMITS (ISO 286), mm") - 8
    base = ["Sizes in mm. General tolerance ISO 2768-mK. Break sharp edges 0.2 max unless noted."]
    if any("M" in t and "x" in t for t in str(spec).split()): base.append("Threads are simplified: the model carries a plain diameter.")
    yend = sh.notes(297, y, base + spec["notes"], 74)
    if yend < 72: print("NOTES LOW", part.pid, yend)
    return sh

def fr_only(s, at, kind, tol, datum):
    x, y = at
    for w in (7, 13, 6): s.rect(x, y, w, 5, "GDT"); x += w
    s.symbol(kind, at[0] + 3.5, y + 2.5); s.text(at[0] + 13.5, y + 2.5, tol, 2.4, "CENTER", layer="GDT"); s.text(at[0] + 23, y + 2.5, datum, 2.4, "CENTER", layer="GDT")
Sheet.frame_only = fr_only

ASM = {  # view scale and the values that belong on each assembly sheet (from design_calculations.xlsx and the test drafts)
"01_gn2_check_valve": (2.5, [("Max expected operating pressure", "5 MPa"), ("Proof pressure", "7.5 MPa"), ("Flow case", "50 g/s GN2 at 3 MPa"), ("Pressure drop at flow case", "133 kPa (calculated)"), ("Cracking pressure", "about 30 kPa (target)"), ("Poppet lift", "2 mm")]),
"02_fuel_orifice_union": (3, [("Max expected operating pressure", "3 MPa"), ("Proof pressure", "4.5 MPa"), ("Design pressure drop", "0.5 MPa"), ("Flow at design drop", "128 g/s (calculated)"), ("Orifice", "3.00 mm, Cd 0.61 assumed")]),
"03_propellant_filter": (1.8, [("Max expected operating pressure", "3 MPa"), ("Proof pressure", "4.5 MPa"), ("Design flow", "128 g/s"), ("Filter rating", "40 um"), ("Clean pressure drop", "5.8 kPa (estimate)")]),
"04_cryogenic_flange_joint": (1.4, [("Max expected operating pressure", "1 MPa"), ("Proof pressure", "1.5 MPa"), ("Service temperature", "90 K (liquid oxygen)"), ("Bore", "40 mm"), ("Bolt torque, K = 0.2", "5.4 N m (verify lubricant)"), ("Preload per bolt", "4.5 kN")]),
"05_pneumatic_pusher": (1.5, [("Supply pressure", "4 MPa GN2"), ("Proof pressure", "6 MPa"), ("Stroke", "44 mm"), ("Net force at full pressure", "2.68 kN (calculated)"), ("Stroke time, 50 kg load", "42 ms (simulated)"), ("End speed, 50 kg load", "2.06 m/s (simulated)")]),
}

def asm_sheet(key, title, parts, sheet_no, mass):
    k, duty = ASM[key]; rot = 67.5 if key.startswith("04") else 0
    sol = [p.solid.rotate((0, 0, 0), (1, 0, 0), rot) if rot else p.solid for p in parts]
    bbs = [q.BoundingBox() for q in sol]; x0, x1 = min(b.xmin for b in bbs), max(b.xmax for b in bbs); od = 2 * max(b.zmax for b in bbs)
    sh = Sheet(title, key[:2] + "-ASSY", "See parts list", scale_txt(k), sheet_no, mass, "See part drawings", **({"rev": REV[key[:2] + "-ASSY"]} if key[:2] + "-ASSY" in REV else {}))
    cx, cy = 150, 190; tf = lambda x, z: (cx + (x - (x0 + x1) / 2) * k, cy + z * k)
    groups = {}
    for p, q in zip(parts, sol): groups.setdefault(p.pid, []).append((p, q))
    anchors = []
    for gi, (pid, ps) in enumerate(sorted(groups.items())):
        cand = []
        for p, q in ps:
            for g in section(q):
                for pg in polys_of(g):
                    P2 = Polygon([tf(*c) for c in pg.exterior.coords], [[tf(*c) for c in r.coords] for r in pg.interiors])
                    if pid[:2] + pid[3:] and p.mat in ("FKM", "EPDM"):
                        h = sh.msp.add_hatch(color=8, dxfattribs=dict(layer="HATCH")); h.paths.add_polyline_path(list(P2.exterior.coords)[:-1])
                    elif pid not in ("FJ-04", "FJ-07"): sh.hatch(P2,   # fasteners stay unhatched by convention
                        45 if gi % 2 == 0 else 135, 2.0 if gi < 2 else 1.4)
                    if P2.centroid.y > cy - 1: cand.append(P2)
        if cand:
            c = max(cand, key=lambda q: q.area).representative_point(); anchors.append((c.x, c.y, pid))
    halves = []
    for q in sol:
        h = q.intersect(box(-200, 300, 0, 200, -200, 200))
        halves += h.Solids()
    sh.edges(visible(halves, (0, -1, 0), (1, 0, 0)), tf)
    top, bot = cy + od / 2 * k, cy - od / 2 * k
    sh.centre((tf(x0, 0)[0] - 7, cy), (tf(x1, 0)[0] + 7, cy))
    anchors.sort(); lo, hi = 25, 280; n = len(anchors); want = [a[0] for a in anchors]; pos = []
    for w in want: pos.append(max(w, pos[-1] + 16 if pos else lo))
    shift = (sum(want) - sum(pos)) / n; pos = [p + shift for p in pos]
    by = min(top + 20, 276)
    for (ax, ay, pid), bx in zip(anchors, pos):
        sh.circle((ax, ay), .6, "DIM"); d = m.dist((ax, ay), (bx, by)); sh.line((ax, ay), (bx + (ax - bx) * 5 / d, by + (ay - by) * 5 / d), "DIM")
        sh.circle((bx, by), 5); sh.text(bx, by, pid[-2:].lstrip("0"), 3.4, "CENTER", True)
    sh.lin((cx, bot - 10), (tf(x0, 0)[0], bot), (tf(x1, 0)[0], bot), k)
    big = max(sol[:2], key=lambda q: q.BoundingBox().zmax); fx = next((f.BoundingBox().xmin for f in big.Faces() if f.geomType() == "CYLINDER" and abs(2 * cyl_r(f) - max(model_sizes(big)[0])) < .01), x0)
    D = max(model_sizes(big)[0]); sh.lin((tf(x0, 0)[0] - 13, cy), tf(fx, -D / 2), tf(fx, D / 2), k, 90, "%%c<>")
    CheckLog.add(key[:2] + "-ASSY", "overall length", x1 - x0, True); CheckLog.add(key[:2] + "-ASSY", "overall dia", D, D in model_sizes(big)[0])
    sh.label(cx, bot - 19, "SECTION ON AXIS", "SCALE " + scale_txt(k))
    rows = [[pid[-2:].lstrip("0"), pid, ps[0][0].name.split(" #")[0], ps[0][0].mat.replace(", hard anodised", " anod."), str(len(ps))] for pid, ps in sorted(groups.items())]
    sh.table(12, 84, [("ITEM", 10), ("PART NO.", 17), ("DESCRIPTION", 59), ("MATERIAL", 39), ("QTY", 9)], rows, "PARTS LIST")
    sh.table(154, 84, [("PARAMETER", 56), ("VALUE", 50)], duty, "DESIGN DATA (ASSUMED DUTY)")
    s_cut = [q.cut(box(-200, 300, -200, 0, 0, 200)) for q in sol]
    sh.iso([v for q in s_cut for v in q.Solids()], 352, 236, 106, 84); sh.text(352, 189, "CUTAWAY", 2.4, "CENTER", True)
    y = sh.notes(297, 180, [t for t in docs.DOCS[key]["asm"]], 74, "ASSEMBLY SEQUENCE") - 4
    y = sh.notes(297, y, ["Machined parts are detailed on the following sheets.", "Follow the test draft in the README. It needs approval before use."], 74)
    if y < 72: print("NOTES LOW", key, y)
    return sh

def render(key, parts):
    """Shaded isometric view with the front-top quarter cut away."""
    cut = build.box(-60, 200, -90, 0, 0, 90)
    el, az = np.radians(24), np.radians(-55)
    view = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross([0, 0, 1], view); right /= np.linalg.norm(right); up = np.cross(view, right)
    light = view + 0.6 * up - 0.4 * right; light /= np.linalg.norm(light)
    tris, cols, depth = [], [], []
    for p in parts:
        s = p.solid.cut(cut)
        for so in s.Solids():
            v, t = so.tessellate(0.03, 0.15)
            v = np.array([(a.x, a.y, a.z) for a in v])
            for tri in t:
                q = v[list(tri)]
                nrm = np.cross(q[1] - q[0], q[2] - q[0]); ln = np.linalg.norm(nrm)
                if ln < 1e-9 or np.dot(nrm, view) <= 0:
                    continue
                # split long triangles so that painter's ordering is reliable
                stack = [q]
                while stack:
                    a = stack.pop()
                    e = [np.linalg.norm(a[(i + 1) % 3] - a[i]) for i in range(3)]
                    i = int(np.argmax(e))
                    if e[i] > 2.5:
                        m_ = (a[i] + a[(i + 1) % 3]) / 2
                        b, c = a.copy(), a.copy(); b[(i + 1) % 3] = m_; c[i] = m_
                        stack += [b, c]
                        continue
                    shade = 0.35 + 0.65 * max(np.dot(nrm / ln, light), 0)
                    tris.append(np.c_[a @ right, a @ up]); depth.append((a @ view).mean())
                    cols.append(np.clip(np.array(p.color) * shade, 0, 1))
    order = np.argsort(depth)
    from matplotlib.collections import PolyCollection
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.add_collection(PolyCollection([tris[i] for i in order], facecolors=[cols[i] for i in order], edgecolors=[cols[i] for i in order], linewidths=0.25))
    ax.autoscale(); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(ROOT / key / "render_cutaway.png", dpi=170, bbox_inches="tight"); plt.close(fig)

def main(only=None):
    for key, (title, fn) in build.ASSEMBLIES.items():
        if only and not key.startswith(only): continue
        parts = fn(); out = ROOT / key / "drawings"; (out / "dxf").mkdir(parents=True, exist_ok=True)
        made = [p for p in parts if p.pid in S]; n = len(made) + 1; pages = []
        mass = {p.pid: p.solid.Volume() / 1000 * docs.DENSITY[p.mat] for p in made}
        asm_sheet(key, title, parts, "1 of %d" % n, sum(mass.values())).save(out / "dxf" / (key[:2] + "-ASSY.dxf"), pages)
        for i, p in enumerate(made, 2):
            part_sheet(p, S[p.pid], "%d of %d" % (i, n), mass[p.pid]).save(out / "dxf" / (p.pid + ".dxf"), pages)
        pdf = out / (key + "_drawings.pdf"); write_pdf(pages, pdf, title)
        import pymupdf as fitz
        with fitz.open(pdf) as d: d[0].get_pixmap(dpi=110).save(ROOT / key / "assembly_section.png")
        if not only: render(key, parts)
        print(key, n, "sheets")
    bad = [r for r in CheckLog.rows if not r[3]]
    print("dimensions checked against the CAD:", len(CheckLog.rows), "mismatches:", len(bad)); [print("  MISMATCH", r) for r in bad]
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
