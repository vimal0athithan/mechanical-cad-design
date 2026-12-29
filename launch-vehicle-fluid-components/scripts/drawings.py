"""A3 manufacturing drawings (section + end views + GD&T) and assembly sheets. Author: Vimal."""
import pathlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle
from matplotlib.path import Path
import cadquery as cq
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
import build

ROOT = build.ROOT
W, H = 420, 297   # A3, mm
DATE = "2026-12-30"

def pts(edge, n=40):
    return [edge.positionAt(t) for t in np.linspace(0, 1, 2 if edge.geomType() == "LINE" else n)]

def section_loops(solid):
    """Closed loops (x, z) of the section on the XZ plane."""
    plane = cq.Face.makePlane(600, 600, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0))
    loops = []
    for f in solid.intersect(plane).Faces():
        for i, w in enumerate([f.outerWire()] + f.innerWires()):
            poly, edges = [], [np.array([(p.x, p.z) for p in pts(e)]) for e in w.Edges()]
            poly = list(edges.pop(0))
            while edges:
                end = poly[-1]
                k, rv = min(((k, rv) for k in range(len(edges)) for rv in (False, True)),
                            key=lambda c: np.linalg.norm(edges[c[0]][-1 if c[1] else 0] - end))
                seg = edges.pop(k); poly += list(seg[::-1] if rv else seg)[1:]
            p = np.array(poly)
            area = 0.5 * np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])
            if (area < 0) == (i == 0):
                p = p[::-1]
            loops.append(p)
    return loops

def loops_path(loops, tf):
    verts, codes = [], []
    for p in loops:
        q = [tf(*v) for v in p] + [tf(*p[0])]
        verts += q; codes += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
    return Path(verts, codes)

def visible_edges(solid, normal, xdir):
    """Visible edges by hidden-line removal, in view coordinates."""
    algo = HLRBRep_Algo(); algo.Add(solid.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*normal), gp_Dir(*xdir))))
    algo.Update(); algo.Hide()
    res = HLRBRep_HLRToShape(algo); out = []
    for comp in (res.VCompound(), res.OutLineVCompound()):
        if comp.IsNull():
            continue
        BRepLib.BuildCurves3d_s(comp, 1e-6)
        out += [[(p.x, p.y) for p in pts(e)] for e in cq.Shape.cast(comp).Edges()]
    return out

# ------------------------------------------------------------------ drawing primitives
def sheet(title, number, material, scale, pdf_note=""):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.add_patch(Rectangle((8, 8), W - 16, H - 16, fill=False, lw=1.2))
    x0, y0, w, h = W - 8 - 170, 8, 170, 40
    ax.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=1))
    for yy in (18, 28): ax.plot([x0, x0 + w], [y0 + yy - 8 + 0, y0 + yy - 8 + 0], "k", lw=0.5)
    text = lambda x, y, s, **k: ax.text(x, y, s, va="center", **{"fontsize": 8, **k})
    text(x0 + 3, y0 + 34, title, fontsize=11, fontweight="bold")
    text(x0 + 3, y0 + 25, "Drawing no. %s" % number); text(x0 + 92, y0 + 25, "Material: %s" % material, fontsize=7.5)
    text(x0 + 3, y0 + 15, "Drawn: Vimal    Date: %s    Checked: ________" % DATE)
    text(x0 + 3, y0 + 5, "Units mm  |  Scale %s  |  A3  |  Rev A  |  STUDY DESIGN - not released for flight" % scale, fontsize=7)
    return fig, ax, text

def symbol(ax, kind, cx, cy):
    L = lambda xs, ys: ax.plot(xs, ys, "k", lw=0.7, solid_capstyle="butt")
    if kind == "FLATNESS": L([cx - 2.2, cx + 1, cx + 2.2, cx - 1, cx - 2.2], [cy - 1.2, cy - 1.2, cy + 1.2, cy + 1.2, cy - 1.2])
    elif kind == "PERPENDICULARITY": L([cx - 2, cx + 2], [cy - 1.6, cy - 1.6]); L([cx, cx], [cy - 1.6, cy + 1.8])
    elif kind == "RUNOUT": L([cx - 1.6, cx + 1.6], [cy - 1.6, cy + 1.6]); L([cx + 0.1, cx + 1.6, cx + 1.5], [cy + 1.2, cy + 1.6, cy + 0.1])
    else:
        ax.add_patch(Circle((cx, cy), 1.5, fill=False, lw=0.7))
        if kind == "CONCENTRICITY": ax.add_patch(Circle((cx, cy), 0.7, fill=False, lw=0.7))
        if kind == "POSITION": L([cx - 2.2, cx + 2.2], [cy, cy]); L([cx, cx], [cy - 2.2, cy + 2.2])
        if kind == "CYLINDRICITY": L([cx - 2.4, cx - 0.9], [cy - 2, cy + 2]); L([cx + 0.9, cx + 2.4], [cy - 2, cy + 2])

def fcf(ax, x, y, kind, tol, datum=None):
    """Feature control frame with lower-left corner (x, y). Returns its width."""
    widths = [8, 14] + ([7] if datum else [])
    xx = x
    for w in widths:
        ax.add_patch(Rectangle((xx, y), w, 5, fill=True, fc="white", ec="k", lw=0.7)); xx += w
    symbol(ax, kind, x + 4, y + 2.5)
    ax.text(x + 15, y + 2.5, tol, ha="center", va="center", fontsize=7)
    if datum: ax.text(x + 25.5, y + 2.5, datum, ha="center", va="center", fontsize=7)
    return xx - x

def datum_flag(ax, at, box, letter):
    ax.plot([at[0], box[0]], [at[1], box[1]], "k", lw=0.6)
    ax.add_patch(Polygon([(at[0] - 1.4, at[1]), (at[0] + 1.4, at[1]), (at[0], at[1] + (2 if box[1] > at[1] else -2))], fc="k"))
    ax.add_patch(Rectangle((box[0] - 3, box[1] - 3), 6, 6, fc="white", ec="k", lw=0.8))
    ax.text(box[0], box[1], letter, ha="center", va="center", fontsize=8)

def spread(wanted, gap, lo, hi):
    """Keep labels in order and at least gap apart inside [lo, hi]."""
    out = []
    for w in wanted:
        out.append(max(w, out[-1] + gap if out else lo))
    over = out[-1] - hi if out else 0
    if over > 0:
        out[-1] = hi
        for i in range(len(out) - 2, -1, -1):
            out[i] = min(out[i], out[i + 1] - gap)
    return out

# ------------------------------------------------------------------ part drawing
# dia: label -> (diameter, x of a point on that surface).  xs: station list from datum.
# face: (x, symbol, tol, datum).  dgd: diameter label -> (symbol, tol, datum). datum: (dia label, x B)
def part_drawing(pdf, part, spec):
    s = part.solid; bb = s.BoundingBox()
    length, dmax = bb.xlen, max(bb.ylen, bb.zlen)
    scale = next(k for k in (5, 4, 3, 2.5, 2, 1.5, 1) if length * k <= 190 and dmax * k <= 105)
    fig, ax, text = sheet(part.name, "%s" % part.pid, part.mat, "%g:1" % scale)
    cx0, cy = 45 + (190 - length * scale) / 2, 162
    tf = lambda x, z: (cx0 + (x - bb.xmin) * scale, cy + z * scale)
    loops = section_loops(s)
    ax.add_patch(PathPatch(loops_path(loops, tf), fc="none", hatch="////", lw=0, ec="0.45"))
    half = s.intersect(build.box(bb.xmin - 1, bb.xmax + 1, 0, 100, -100, 100))
    for e in visible_edges(half, (0, -1, 0), (1, 0, 0)):
        ax.plot(*zip(*[tf(*p) for p in e]), "k", lw=0.9)
    ax.plot([cx0 - 6, cx0 + length * scale + 6], [cy, cy], "k", lw=0.5, ls=(0, (12, 3, 2, 3)))
    text(cx0 + length * scale / 2, 282, "SECTION ON AXIS", ha="center", fontsize=9, fontweight="bold")
    top, bot = cy + dmax / 2 * scale, cy - dmax / 2 * scale
    # diameter callouts above the view
    items = sorted(spec["dia"].items(), key=lambda kv: kv[1][1])
    n = len(items)
    lx = spread([tf(v[1], 0)[0] for _, v in items], 17, 22, 250)
    for i, ((label, (d, x)), tx) in enumerate(zip(items, lx)):
        ty = top + 9 + (i % 3) * 13
        px, py = tf(x, d / 2)
        ax.plot([px, tx], [py, ty - 1], "k", lw=0.45, zorder=0.5); ax.plot(px, py, "k.", ms=3)
        ax.text(tx, ty, label, ha="center", va="bottom", fontsize=7.5, bbox=dict(fc="white", ec="none", pad=0.6))
        if label in spec.get("dgd", {}):
            fcf(ax, tx - 11, ty + 4.3, *spec["dgd"][label])
        if label == spec.get("A", (None,))[0]:   # datum A sits on this size dimension
            bx_ = tx - 0.75 * len(label) - 7
            ax.plot([bx_ + 3, tx - 0.75 * len(label)], [ty + 1.8, ty + 1.8], "k", lw=0.6)
            ax.add_patch(Rectangle((bx_ - 3, ty - 1.2), 6, 6, fc="white", ec="k", lw=0.8, zorder=3))
            ax.text(bx_, ty + 1.8, "A", ha="center", va="center", fontsize=8, zorder=4)
    # ordinate lengths below
    xs = sorted(set([round(bb.xmin, 3)] + spec["xs"] + [round(bb.xmax, 3)]))
    ox = spread([tf(x, 0)[0] for x in xs], 6.5, 22, 250)
    for x, tx in zip(xs, ox):
        px = tf(x, 0)[0]
        ax.plot([px, px, tx, tx], [bot - 2, bot - 8, bot - 13, bot - 16], "k", lw=0.4)
        ax.text(tx, bot - 17, "%g" % round(x - bb.xmin, 2), rotation=90, ha="center", va="top", fontsize=7.5)
    text(14, bot - 20, "from\nleft face", fontsize=6.5)
    fy = bot - 37
    lastx = 0
    for x, kind, tol, datum in spec.get("face", []):
        px = tf(x, 0)[0]; bx = max(px - 15, lastx + 4)
        ax.plot([px, px, bx + 4], [bot - 2, fy + 8, fy + 5], color="0.35", lw=0.5, ls="--")
        lastx = bx + fcf(ax, bx, fy, kind, tol, datum)
        ax.text(bx, fy - 3, "face at %g" % round(x - bb.xmin, 2), fontsize=6.5)
    # end views
    for (name, normal, xd), ey in zip((("VIEW FROM LEFT END", (-1, 0, 0), (0, -1, 0)),
                                       ("VIEW FROM RIGHT END", (1, 0, 0), (0, 1, 0))), (222, 120)):
        k = min(scale, 66 / dmax)
        ex = 335
        for e in visible_edges(s, normal, xd):
            ax.plot(*zip(*[(ex + u * k, ey + v * k) for u, v in e]), "k", lw=0.7)
        r = dmax / 2 * k + 4
        ax.plot([ex - r, ex + r], [ey, ey], "k", lw=0.4, ls=(0, (10, 3, 2, 3)))
        ax.plot([ex, ex], [ey - r, ey + r], "k", lw=0.4, ls=(0, (10, 3, 2, 3)))
        text(ex, ey - 41, "%s (%.2g:1)" % (name, k), ha="center", fontsize=8, fontweight="bold")
    notes = ["General: ISO 2768-mK; surfaces Ra 1.6 um unless stated; break sharp edges 0.2 max (except where noted).",
             "Threads are cosmetic: model shows the plain diameter named in the thread callout."] + spec["notes"]
    text(14, 46 + 4.6 * len(notes) - 2, "NOTES", fontweight="bold")
    for i, t_ in enumerate(notes):
        text(14, 46 + 4.6 * (len(notes) - 1 - i) - 7, "%d. %s" % (i + 1, t_), fontsize=7)
    pdf.savefig(fig); plt.close(fig)

SPECS = {
"CV-01": dict(
  dia={"12.38 (M14x1.5 port)": (12.376, 3), "8 +0.1/0": (8, 12), "10 seat land": (10, 14.5), "18 H8": (18, 21), "22 H8": (22, 34), "M24x1.5-6H": (24, 46), "32": (32, 26)},
  xs=[10, 14, 15, 28, 40, 52], A=("18 H8", 21), dgd={"22 H8": ("RUNOUT", "0.05", "A")},
  face=[(15, "FLATNESS", "0.01", None), (52, "PERPENDICULARITY", "0.03", "A")],
  notes=["Port form M14x1.5 to ISO 6149-1 (spot face, seal chamfer, thread depth: check 10 deep against the standard).",
         "Seat face at 15: lap, Ra 0.4. Do not break its edges more than 0.05.", "2 wrench flats 28 across, from 2 to 12.",
         "Lead-in chamfer 20 deg x 1 at entry to 22 H8 to protect the O-ring."]),
"CV-02": dict(
  dia={"13": (13, 33), "21.9 f7": (21.9, 30), "19.2 0/-0.05": (19.2, 33.2), "8": (8, 45), "M24x1.5-6g": (24, 46), "32": (32, 56), "12.38 (M14x1.5 port)": (12.376, 58)},
  xs=[31, 32, 34.4, 38, 40, 52, 61], A=("21.9 f7", 30), dgd={"19.2 0/-0.05": ("RUNOUT", "0.05", "A")},
  face=[(52, "PERPENDICULARITY", "0.03", "A")],
  notes=["3 flow slots 4 wide x 3 deep through the left face, at 60 deg spacing (end view).",
         "O-ring groove 2.4 wide, Ra 0.8, corner radius 0.2.", "2 wrench flats 28 across, on the flange.", "Port form M14x1.5 to ISO 6149-1."]),
"CV-03": dict(
  dia={"17.8 0/-0.05": (17.8, 24), "9": (9, 27.5)}, xs=[26, 28.5], A=("17.8 0/-0.05", 24), dgd={},
  face=[(15, "PERPENDICULARITY", "0.02", "A")],
  notes=["3 flats at 120 deg, 6.8 from axis, from 0 to 11 (end view).", "Seal face at 0: Ra 0.4, no tool marks across the land."]),
"OU-01": dict(
  dia={"12.38 (M14x1.5 port)": (12.376, 3), "9 +0.1/0": (9, 13), "14.6 groove": (14.6, 17.2), "18.1 H9": (18.1, 19), "M24x1.5-6H": (24, 28), "32": (32, 26)},
  xs=[10, 16.65, 18, 19.5], A=("18.1 H9", 19), dgd={},
  face=[(18, "FLATNESS", "0.02", None), (34, "PERPENDICULARITY", "0.03", "A")],
  notes=["Face groove: ID 9.8, OD 14.6, 1.35 deep, Ra 0.8.", "2 wrench flats 28 across, from 2 to 14.", "Port form M14x1.5 to ISO 6149-1."]),
"OU-02": dict(
  dia={"9 +0.1/0": (9, 27), "14.6 groove": (14.6, 20.2), "18 h9": (18, 20.5), "M24x1.5-6g": (24, 28), "32": (32, 40), "12.38 (M14x1.5 port)": (12.376, 41)},
  xs=[20.85, 21.5, 34, 34.2], A=("18 h9", 20.5), dgd={},
  face=[(19.5, "FLATNESS", "0.02", None), (34.2, "PERPENDICULARITY", "0.03", "A")],
  notes=["Face groove: ID 9.8, OD 14.6, 1.35 deep, Ra 0.8.", "Gap of 0.2 to Body A at the flange is intended: it guarantees the disc is clamped.",
         "2 wrench flats 28 across, on the flange.", "Port form M14x1.5 to ISO 6149-1."]),
"OU-03": dict(
  dia={"3.00 +0.02/0": (3, 18.25), "5": (5, 19.3), "18 h9": (18, 19)}, xs=[18.5, 19.5], A=("3.00 +0.02/0", 18.25),
  dgd={"18 h9": ("CONCENTRICITY", "0.05", "A")}, face=[(18, "FLATNESS", "0.01", None), (19.5, "FLATNESS", "0.01", None)],
  notes=["Upstream (left) edge of the 3.00 bore: sharp, no burr, no chamfer. Mark this face.", "Throat length 0.5, then 45 deg back chamfer to dia 5.",
         "Flow-calibrate each disc with water and record Cd."]),
"FL-01": dict(
  dia={"12.38 (M14x1.5 port)": (12.376, 3), "9": (9, 14), "24": (24, 45), "27 H8": (27, 71), "M30x1.5-6H": (30, 84), "38": (38, 30)},
  xs=[10, 16, 66, 76], A=("27 H8", 71), dgd={"24": ("RUNOUT", "0.1", "A")}, face=[(88, "PERPENDICULARITY", "0.03", "A")],
  notes=["2 wrench flats 34 across, from 2 to 14.", "Bore Ra 0.8 at O-ring land (27 H8). Lead-in chamfer 20 deg x 1.", "Port form M14x1.5 to ISO 6149-1."]),
"FL-02": dict(
  dia={"17 H8": (17, 68), "26.9 f7": (26.9, 67.5), "24.2 0/-0.05": (24.2, 70), "M14x1-6H": (14, 74), "9": (9, 85), "M30x1.5-6g": (30, 82), "38": (38, 95), "12.38 (port)": (12.376, 97)},
  xs=[69, 71.4, 71, 78, 88, 92], A=("26.9 f7", 67.5), dgd={"17 H8": ("RUNOUT", "0.05", "A")}, face=[(88, "PERPENDICULARITY", "0.03", "A")],
  notes=["O-ring groove 2.4 wide, Ra 0.8.", "2 wrench flats 34 across, on the flange.", "Port form M14x1.5 to ISO 6149-1."]),
"FL-03": dict(
  dia={"18": (18, 29.5), "14 bore": (14, 33), "17": (17, 46), "15.8 groove": (15.8, 40), "20": (20, 64), "16.9 f7": (16.9, 66.8), "14.2 0/-0.05": (14.2, 68.7), "M14x1-6g": (14, 75), "8": (8, 73)},
  xs=[31, 33.5, 38.5, 62, 66, 67.5, 69.9, 71], A=("16.9 f7", 66.8), dgd={"17": ("RUNOUT", "0.05", "A")}, face=[],
  notes=["4 collection grooves 5 wide, dia 15.8 root, centred 8, 15, 22, 29 from left face.",
         "Each groove: 4 cross-holes dia 4 drilled through (8 openings) at 45 deg spacing; alternate grooves rotated 22.5 deg.",
         "2 drive flats 14 across on the closed end (0 to 3).", "Mesh (40 um) wrapped over dia 17, seam and ends welded or brazed; qualify by bubble-point test.", "Electropolish and clean to propellant cleanliness level."]),
"FJ-01": dict(
  dia={"40": (40, -20), "44": (44, -16), "44.8 groove ID": (44.8, 0.7), "52.4 groove OD": (52.4, 0.7), "62 h7": (62, 1), "90": (90, -5)},
  xs=[-10, -0.4, 0], A=("62 h7", 1), dgd={}, face=[(-0.4, "FLATNESS", "0.05", None), (0, "PERPENDICULARITY", "0.05", "A")],
  notes=["8 holes dia 6.6 equally spaced on PCD 70, first at 22.5 deg. POSITION dia 0.2 to A.", "Seal groove 2.3 deep from spigot face, Ra 0.4, circular lay.",
         "Weld stub dia 44 / dia 40 for orbital TIG weld to line.", "Degrease and clean for liquid-oxygen service before assembly."]),
"FJ-02": dict(
  dia={"40": (40, 20), "44": (44, 18), "62.1 H8": (62.1, 1), "90": (90, 6)},
  xs=[0, 2, 10], A=("62.1 H8", 1), dgd={}, face=[(2, "FLATNESS", "0.03", None), (0, "PERPENDICULARITY", "0.05", "A")],
  notes=["8 holes dia 6.6 equally spaced on PCD 70, first at 22.5 deg. POSITION dia 0.2 to A.", "Seal face (recess floor): Ra 0.4, circular lay, no radial scratches.",
         "Weld stub dia 44 / dia 40 for orbital TIG weld to line.", "Degrease and clean for liquid-oxygen service before assembly."]),
"PP-01": dict(
  dia={"8.9 (M10x1 port)": (8.92, 3), "4": (4, 9), "30 H8": (30, 45), "M34x1.5-6H": (34, 84), "40": (40, 50), "56": (56, 5)},
  xs=[8, 10, 78], A=("30 H8", 45), dgd={"30 H8": ("CYLINDRICITY", "0.02", None)}, face=[(0, "PERPENDICULARITY", "0.05", "A"), (90, "PERPENDICULARITY", "0.05", "A")],
  notes=["4 mounting holes dia 5.5 through the flange on PCD 48 at 45 deg.", "Bore: Ra 0.4 after hard anodise (25 um); hone.",
         "Port form M10x1 to ISO 6149-1. Lead-in chamfer 20 deg at thread-to-bore step."]),
"PP-02": dict(
  dia={"16 H8": (16, 74), "29.9 f7": (29.9, 72), "M34x1.5-6g": (34, 84), "20.4 +0.05/0": (20.4, 84.8), "40": (40, 93)},
  xs=[78, 83, 86.6, 90], A=("16 H8", 74), dgd={"29.9 f7": ("CONCENTRICITY", "0.05", "A")}, face=[(90, "PERPENDICULARITY", "0.05", "A")],
  notes=["2 vent holes dia 3 through, 12 from axis. Never plug or connect to pressure.", "Rod seal groove 3.6 wide, Ra 0.8.", "2 spanner drive holes dia 4 x 4 deep in right face, 14 from axis, at 90 deg to the vent holes."]),
"PP-03": dict(
  dia={"12": (12, 11), "29.9 f7": (29.9, 13.5), "25.6 0/-0.05": (25.6, 16.8), "16 f7": (16, 60), "M10x1.5-6g": (10, 116)},
  xs=[12, 15, 18.6, 22, 110], A=("16 f7", 60), dgd={"29.9 f7": ("RUNOUT", "0.03", "A")}, face=[(22, "PERPENDICULARITY", "0.03", "A")],
  notes=["Cross slot 2 wide x 1.5 deep in the 12 dia end boss: lets gas reach the full piston face.", "Seal surfaces Ra 0.4. Condition H1025."]),
}

# ------------------------------------------------------------------ assembly sheet and renders
def assembly_drawing(pdf, key, title, parts):
    bbs = [p.solid.BoundingBox() for p in parts]
    x0, x1 = min(b.xmin for b in bbs), max(b.xmax for b in bbs)
    dmax = 2 * max(max(abs(b.zmin), abs(b.zmax)) for b in bbs)
    scale = next(k for k in (4, 3, 2.5, 2, 1.5, 1) if (x1 - x0) * k <= 235 and dmax * k <= 150)
    fig, ax, text = sheet(title + " - assembly", key[:2] + "-ASSY", "see parts list", "%g:1" % scale)
    cx0, cy = 20 + (235 - (x1 - x0) * scale) / 2, 155
    tf = lambda x, z: (cx0 + (x - x0) * scale, cy + z * scale)
    groups = {}
    for p in parts:
        groups.setdefault(p.pid, []).append(p)
    anchors = []
    for pid, ps in groups.items():
        best = None
        for p in ps:
            solid = p.solid
            if key.startswith("04") and pid in ("FJ-04", "FJ-05", "FJ-06", "FJ-07"):
                # fasteners sit at 22.5 deg: rotate so that one lies in the section plane
                solid = solid.rotate((0, 0, 0), (1, 0, 0), 22.5)
            loops = section_loops(solid)
            if not loops:
                continue
            ax.add_patch(PathPatch(loops_path(loops, tf), fc=p.color, ec="k", lw=0.6))
            top = max(loops, key=lambda q: q[:, 1].max())
            if best is None or top[:, 1].max() > best[1]:
                zz = top[:, 1].max()
                at_top = top[top[:, 1] > zz - 0.4]
                best = (float(at_top[:, 0].mean()), float(zz))
        if best:
            anchors.append((best[0], best[1] - 0.15, pid))
    ax.plot([cx0 - 6, cx0 + (x1 - x0) * scale + 6], [cy, cy], "k", lw=0.5, ls=(0, (12, 3, 2, 3)))
    anchors.sort()
    bxs = spread([tf(a[0], 0)[0] for a in anchors], 16, 20, 260)
    by = cy + dmax / 2 * scale + 22
    for (x, z, pid), bx in zip(anchors, bxs):
        px, py = tf(x, z)
        ax.plot([px, bx], [py, by - 5], "k", lw=0.5); ax.plot(px, py, "k.", ms=4)
        ax.add_patch(Circle((bx, by), 6, fc="white", ec="k", lw=0.9))
        ax.text(bx, by, pid[-2:].lstrip("0"), ha="center", va="center", fontsize=9)
    tx, ty = 268, 270
    for i, h in enumerate(("Item", "Description", "Material", "Qty")):
        text(tx + (0, 11, 87, 128)[i], ty, h, fontweight="bold")
    for n, (pid, ps) in enumerate(sorted(groups.items())):
        yy = ty - 7 * (n + 1)
        name = ps[0].name.split(" #")[0]
        for i, v in enumerate((pid[-2:].lstrip("0"), name, ps[0].mat, str(len(ps)))):
            text(tx + (0, 11, 87, 128)[i], yy, v, fontsize=6.8)
        ax.plot([tx, tx + 136], [yy - 3.5, yy - 3.5], color="0.7", lw=0.4)
    pdf.savefig(fig)
    fig.savefig(ROOT / key / "assembly_section.png", dpi=110)
    plt.close(fig)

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

def main():
    made = []
    for key, (title, fn) in build.ASSEMBLIES.items():
        parts = fn()
        (ROOT / key / "drawings").mkdir(parents=True, exist_ok=True)
        path = ROOT / key / "drawings" / (key + "_drawings.pdf")
        with PdfPages(path, metadata={"Author": "Vimal", "Title": title}) as pdf:
            assembly_drawing(pdf, key, title, parts)
            for p in parts:
                if p.pid in SPECS:
                    part_drawing(pdf, p, SPECS[p.pid]); made.append(p.pid)
        render(key, parts)
        print(key, "done")
    print("part drawings:", len(made), made)

if __name__ == "__main__":
    main()
