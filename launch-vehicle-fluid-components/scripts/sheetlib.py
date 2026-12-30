"""Drawing-sheet library: views, real dimensions, GD&T and title block, written as DXF and PDF. Author: Vimal."""
import math as m
import numpy as np
import cadquery as cq
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

W, H, DATE = 420, 297, "2026-12-30"
LAYERS = {"OUTLINE": (7, 50), "THIN": (8, 18), "HATCH": (8, 13), "CENTER": (4, 18), "DIM": (5, 18),
          "TEXT": (7, 25), "BORDER": (7, 70), "GDT": (5, 25), "HIDDEN": (8, 25)}

# ------------------------------------------------------------------ geometry
def edge_pts(e, n=61):
    if e.geomType() == "LINE":
        return [e.positionAt(0), e.positionAt(1)]
    return [e.positionAt(t) for t in np.linspace(0, 1, n)]

def visible(solids, normal, xdir):
    """Visible edges after hidden-line removal, as 2D polylines."""
    algo = HLRBRep_Algo()
    for s in solids: algo.Add(s.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*normal), gp_Dir(*xdir))))
    algo.Update(); algo.Hide()
    res, out = HLRBRep_HLRToShape(algo), []
    for comp in (res.VCompound(), res.OutLineVCompound()):
        if comp.IsNull(): continue
        BRepLib.BuildCurves3d_s(comp, 1e-6)
        out += [[(p.x, p.y) for p in edge_pts(e)] for e in cq.Shape.cast(comp).Edges()]
    return out

def section(solid):
    """Section on the XZ plane as shapely polygons in (x, z)."""
    plane = cq.Face.makePlane(600, 600, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0))
    polys = []
    for f in solid.intersect(plane).Faces():
        rings = []
        for w in [f.outerWire()] + f.innerWires():
            segs = [[(p.x, p.z) for p in edge_pts(e)] for e in w.Edges()]
            ring = list(segs.pop(0))
            while segs:
                d = lambda c: m.dist(segs[c[0]][-1 if c[1] else 0], ring[-1])
                k, rv = min(((k, rv) for k in range(len(segs)) for rv in (False, True)), key=d)
                s = segs.pop(k); ring += (s[::-1] if rv else s)[1:]
            rings.append(ring)
        polys.append(Polygon(rings[0], rings[1:]).buffer(0))
    return polys

def polys_of(g):
    if g.is_empty: return []
    return [g] if g.geom_type == "Polygon" else [p for p in g.geoms if p.geom_type == "Polygon"]

def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))

class CheckLog:
    """Every printed size is compared with the faces of the CAD solid."""
    rows = []
    @classmethod
    def add(cls, part, what, value, ok): cls.rows.append((part, what, round(value, 3), bool(ok)))

def cyl_r(face):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    return BRepAdaptor_Surface(face.wrapped).Cylinder().Radius()

def model_sizes(solid):
    dias, xs = set(), set()
    for f in solid.Faces():
        g = f.geomType()
        if g == "CYLINDER": dias.add(round(2 * cyl_r(f), 3))
        bb = f.BoundingBox()
        if g == "PLANE" and bb.xlen < 1e-4: xs.add(round(bb.xmin, 3))
        if g in ("CONE", "CYLINDER"):
            xs |= {round(bb.xmin, 3), round(bb.xmax, 3)}
            if g == "CONE":
                dias |= {round(2 * m.hypot(e.positionAt(0).y, e.positionAt(0).z), 3) for e in f.Edges() if e.geomType() == "CIRCLE"}
    return dias, xs

# ------------------------------------------------------------------ sheet
class Sheet:
    def __init__(s, title, number, material, scale, sheet, mass=None, finish="Ra 1.6 unless stated", rev=("B", "Redrawn with full dimensions, detail views and fits")):
        s.doc = ezdxf.new("R2010", setup=True); s.doc.header["$INSUNITS"] = 4
        s.msp = s.doc.modelspace(); s.part = number
        st = s.doc.styles.new("VT"); st.dxf.font = "LiberationSans-Regular.ttf"
        sb = s.doc.styles.new("VB"); sb.dxf.font = "LiberationSans-Bold.ttf"
        for n, (c, lw) in LAYERS.items():
            s.doc.layers.add(n, color=c, lineweight=lw, linetype=n if n in ("CENTER", "HIDDEN") else "CONTINUOUS")
        s.doc.header["$LTSCALE"] = 6
        d = s.doc.dimstyles.new("VD")
        for k, v in dict(dimtxt=2.5, dimasz=2.2, dimexe=1.0, dimexo=1.0, dimgap=0.7, dimdec=2, dimzin=8, dimdsep=ord("."),
                         dimtad=1, dimtxsty="VT", dimclrd=5, dimclre=5, dimclrt=5, dimtih=0, dimtoh=0, dimlwd=18, dimlwe=18,
                         dimtix=0, dimtmove=0).items(): d.set_dxf_attrib(k, v)
        s.frame(title, number, material, scale, sheet, mass, finish, rev)

    # primitives
    def line(s, a, b, layer="OUTLINE", **k): s.msp.add_line(a, b, dxfattribs=dict(layer=layer, **k))
    def pline(s, pts, layer="OUTLINE", close=False): s.msp.add_lwpolyline(pts, close=close, dxfattribs=dict(layer=layer))
    def circle(s, c, r, layer="OUTLINE"): s.msp.add_circle(c, r, dxfattribs=dict(layer=layer))
    def text(s, x, y, t, h=2.5, al="LEFT", bold=False, layer="TEXT", rot=0):
        e = s.msp.add_text(t, height=h, rotation=rot, dxfattribs=dict(layer=layer, style="VB" if bold else "VT"))
        e.set_placement((x, y), align=getattr(TA, {"LEFT": "MIDDLE_LEFT", "CENTER": "MIDDLE_CENTER", "RIGHT": "MIDDLE_RIGHT"}[al]))
    def rect(s, x, y, w, h, layer="BORDER"): s.pline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], layer, True)
    def solid(s, pts, layer="DIM"): s.msp.add_solid(pts if len(pts) == 4 else pts + [pts[-1]], dxfattribs=dict(layer=layer))
    def arrow(s, tip, frm, layer="DIM", size=2.2):
        a = m.atan2(frm[1] - tip[1], frm[0] - tip[0]); c, q = m.cos(a), m.sin(a)
        s.solid([tip, (tip[0] + size * c - .37 * q, tip[1] + size * q + .37 * c), (tip[0] + size * c + .37 * q, tip[1] + size * q - .37 * c)], layer)
    def white(s, x, y, w, h):
        e = s.msp.add_hatch(color=7, dxfattribs=dict(layer="TEXT")); e.set_solid_fill(color=7); e.rgb = (255, 255, 255)
        e.paths.add_polyline_path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])

    def frame(s, title, number, material, scale, sheet, mass, finish, rev):
        s.rect(5, 5, W - 10, H - 10)
        for i in range(8):   # zone marks
            x = 5 + (W - 10) * (i + .5) / 8; s.text(x, 7.2, str(8 - i), 2, "CENTER"); s.text(x, H - 7.2, str(8 - i), 2, "CENTER")
        s.rect(9.5, 9.5, W - 19, H - 19, "OUTLINE")
        x, y, w = 295, 9.5, 115.5
        s.rect(x, y, w, 56)
        for yy in (8, 16, 24, 32, 43): s.line((x, y + yy), (x + w, y + yy), "OUTLINE")
        def cell(cx, cy, lab, val, h=2.6, bold=False):
            s.text(cx + 1.2, cy + 6.2, lab, 1.6); s.text(cx + 1.2, cy + 2.6, val, h, bold=bold)
        s.text(x + 2, y + 52.5, "TITLE", 1.6); s.text(x + 2, y + 47.4, title, 4.2 if len(title) < 32 else 3.4, bold=True)
        s.text(x + 2, y + 40.3, "DRAWING NO.", 1.6); s.text(x + 2, y + 35.6, number, 4.2, bold=True)
        s.text(x + 60, y + 40.3, "STATUS", 1.6); s.text(x + 60, y + 36.6, "CONCEPT DESIGN", 2.4, bold=True)
        s.text(x + 60, y + 33.7, "Not built or tested. Not for manufacture.", 1.8)
        s.line((x + 58, y + 32), (x + 58, y + 43), "OUTLINE")
        cell(x, y + 24, "MATERIAL", material); cell(x + 74, y + 24, "MASS (CAD)", "-" if mass is None else "%.1f g" % mass)
        cell(x, y + 16, "DESIGNED AND DRAWN BY", "Vimal"); cell(x + 38, y + 16, "DATE", DATE); cell(x + 74, y + 16, "CHECKED BY", "")
        cell(x, y + 8, "SCALE", scale); cell(x + 38, y + 8, "SIZE", "A3"); cell(x + 74, y + 8, "SHEET", sheet)
        cell(x, y, "GENERAL TOLERANCE", "ISO 2768-mK"); cell(x + 38, y, "UNITS / FINISH", "mm / um. " + finish, 1.9); cell(x + 95, y, "REV", rev[0], bold=True)
        for cx, y0, y1 in ((38, 0, 24), (74, 8, 32), (95, 0, 8)): s.line((x + cx, y + y0), (x + cx, y + y1), "OUTLINE")
        # third-angle symbol
        gx, gy = x + 104, y + 28
        s.pline([(gx - 6, gy - 1.2), (gx - 1, gy - 2.2), (gx - 1, gy + 2.2), (gx - 6, gy + 1.2)], "THIN", True)
        s.circle((gx + 4, gy), 2.2, "THIN"); s.circle((gx + 4, gy), 1.2, "THIN")
        s.rect(x, y + 56, w, 5, "OUTLINE")
        s.text(x + 1.5, y + 58.5, "REV %s  %s  %s" % (rev[0], DATE, rev[1]), 1.8)

    # dimensions: k = paper mm per model mm
    def lin(s, base, p1, p2, k, angle=0, text="<>", shift=None):
        o = dict(dimlfac=1 / k)
        s.msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, text=text, dimstyle="VD", override=o,
                             dxfattribs=dict(layer="DIM")).render()

    def leader(s, tip, knee, text, side=1, h=2.5, dot=False):
        lines = text.split("|"); w = 1.5
        end = (knee[0] + side * 3, knee[1])
        s.pline([tip, knee, end], "DIM")
        s.circle(tip, .5, "DIM") if dot else s.arrow(tip, knee)
        for i, t in enumerate(lines):
            s.text(end[0] + side * 1, end[1] - i * (h + 1.1), t, h, "LEFT" if side > 0 else "RIGHT", layer="DIM")

    def symbol(s, kind, cx, cy):
        L = lambda *p: s.pline(list(p), "GDT")
        if kind == "FLAT": s.pline([(cx - 2.2, cy - 1.1), (cx + 1, cy - 1.1), (cx + 2.2, cy + 1.1), (cx - 1, cy + 1.1)], "GDT", True)
        elif kind == "PERP": L((cx - 2, cy - 1.5), (cx + 2, cy - 1.5)); L((cx, cy - 1.5), (cx, cy + 1.7))
        elif kind == "RUN": s.arrow((cx + 1.6, cy + 1.6), (cx - 1.6, cy - 1.6), "GDT", 1.8); L((cx - 1.6, cy - 1.6), (cx + 1.3, cy + 1.3))
        elif kind == "CONC": s.circle((cx, cy), 1.6, "GDT"); s.circle((cx, cy), .8, "GDT")
        elif kind == "POS": s.circle((cx, cy), 1.3, "GDT"); L((cx - 2.1, cy), (cx + 2.1, cy)); L((cx, cy - 2.1), (cx, cy + 2.1))
        elif kind == "CYL": s.circle((cx, cy), 1.1, "GDT"); L((cx - 2.5, cy - 1.7), (cx - .9, cy + 1.7)); L((cx + .9, cy - 1.7), (cx + 2.5, cy + 1.7))

    def fcf(s, tip, at, kind, tol, datum=None):
        """Feature control frame at lower-left `at`, arrow to `tip`."""
        x, y = at; ws = [7, 13] + ([6] if datum else []); tot = sum(ws)
        ax = min(max(tip[0], x), x + tot); ay = y if tip[1] < y else y + 5
        if y < tip[1] < y + 5: ax, ay = (x if tip[0] < x else x + tot), y + 2.5
        s.line((ax, ay), tip, "GDT"); s.arrow(tip, (ax, ay), "GDT")
        for w in ws: s.rect(x, y, w, 5, "GDT"); x += w
        s.symbol(kind, at[0] + 3.5, y + 2.5); s.text(at[0] + 13.5, y + 2.5, tol, 2.4, "CENTER", layer="GDT")
        if datum: s.text(at[0] + 23, y + 2.5, datum, 2.4, "CENTER", layer="GDT")

    def datum(s, tip, at, letter="A"):
        up = 1 if at[1] > tip[1] else -1
        s.solid([(tip[0] - 1.4, tip[1]), (tip[0] + 1.4, tip[1]), (tip[0], tip[1] + 2.2 * up)], "GDT")
        s.line((tip[0], tip[1] + 2 * up), at, "GDT"); s.rect(at[0] - 2.5, at[1] if up > 0 else at[1] - 5, 5, 5, "GDT")
        s.text(at[0], at[1] + 2.5 * up, letter, 2.8, "CENTER", bold=True, layer="GDT")

    def finish(s, tip, ra, up=1):
        x, y = tip
        s.pline([(x - 1.3, y + 2.2 * up), (x, y), (x + 2.6, y + 4.4 * up), (x + 9.5, y + 4.4 * up)], "GDT")
        s.line((x - 1.3, y + 2.2 * up), (x + 1.3, y + 2.2 * up), "GDT")
        s.text(x + 3.4, y + (2.6 if up > 0 else -2.6), "Ra " + ra, 2.0, layer="GDT")

    # views
    def hatch(s, poly, angle=45, gap=2.0):
        hc = s.msp.add_hatch(dxfattribs=dict(layer="HATCH", color=8))
        hc.set_pattern_fill("ANSI31", scale=gap / 3.175, angle=angle - 45)
        hc.paths.add_polyline_path(list(poly.exterior.coords)[:-1], is_closed=True, flags=1)
        for r in poly.interiors: hc.paths.add_polyline_path(list(r.coords)[:-1], is_closed=True, flags=16)

    def edges(s, pls, tf, layer="OUTLINE"):
        seen = set()
        for p in pls:
            q = [tf(*v) for v in p]
            key = tuple(sorted(((round(q[0][0], 2), round(q[0][1], 2)), (round(q[-1][0], 2), round(q[-1][1], 2))))) + (round(q[len(q) // 2][0], 2), round(q[len(q) // 2][1], 2))
            if key in seen or LineString(q).length < .02: continue
            seen.add(key); s.curve(q, layer)

    def curve(s, q, layer):
        """Write true circles and arcs where the points lie on one, so the DXF stays editable."""
        if len(q) > 10:
            shut = m.dist(q[0], q[-1]) < 1e-3; a, b, c = (np.array(q[i]) for i in ((0, len(q) // 3, 2 * len(q) // 3) if shut else (0, len(q) // 2, -1)))
            d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
            if abs(d) > 1e-6:
                u = [(v @ v) for v in (a, b, c)]
                o = np.array([(u[0] * (b[1] - c[1]) + u[1] * (c[1] - a[1]) + u[2] * (a[1] - b[1])) / d, (u[0] * (c[0] - b[0]) + u[1] * (a[0] - c[0]) + u[2] * (b[0] - a[0])) / d])
                R = m.dist(o, a)
                if R < 400 and max(abs(m.dist(o, v) - R) for v in q) < 2e-3:
                    if shut: return s.circle(tuple(o), R, layer)
                    an = [m.degrees(m.atan2(v[1] - o[1], v[0] - o[0])) for v in (q[0], q[1], q[-1])]
                    ccw = ((an[1] - an[0] + 540) % 360 - 180) > 0
                    return s.msp.add_arc(tuple(o), R, *((an[0], an[2]) if ccw else (an[2], an[0])), dxfattribs=dict(layer=layer))
        s.pline(q, layer)

    def centre(s, a, b): s.line(a, b, "CENTER")
    def label(s, x, y, t, sub=None):
        s.text(x, y, t, 3.2, "CENTER", bold=True)
        if sub: s.text(x, y - 4.2, sub, 2.2, "CENTER")

    def notes(s, x, y, items, width=62, title="NOTES"):
        import textwrap
        s.text(x, y, title, 2.8, bold=True); y -= 4.4
        for i, n in enumerate(items, 1):
            for j, ln in enumerate(textwrap.wrap(n, width)):
                s.text(x + (0 if j == 0 else 3.6), y, ("%d. " % i if j == 0 else "") + ln, 2.05); y -= 3.15
            y -= .5
        return y

    def table(s, x, y, cols, rows, title=None, h=4.4, size=2.05):
        tot = sum(w for _, w in cols)
        if title: s.text(x, y + 2.6, title, 2.8, bold=True)
        for r, row in enumerate([[c for c, _ in cols]] + rows):
            yy = y - (r + 1) * h; xx = x
            s.rect(x, yy, tot, h, "THIN")
            for (c, w), v in zip(cols, row):
                s.text(xx + 1, yy + h / 2, str(v), size, bold=(r == 0)); xx += w
                if xx < x + tot - .1: s.line((xx, yy), (xx, yy + h), "THIN")
        return y - (len(rows) + 1) * h

    def iso(s, solids, cx, cy, wmax, hmax, normal=(-1, -1.15, .8)):
        n = np.array(normal, float); n /= np.linalg.norm(n); xd = np.cross([0, 0, 1], n); xd /= np.linalg.norm(xd)
        pls = visible(solids, tuple(n), tuple(xd))
        a = np.vstack([np.array(p) for p in pls]); lo, hi = a.min(0), a.max(0)
        k = min(wmax / (hi[0] - lo[0]), hmax / (hi[1] - lo[1])); mid = (lo + hi) / 2
        s.edges(pls, lambda u, v: (cx + (u - mid[0]) * k, cy + (v - mid[1]) * k))

    def save(s, dxf, pdf_pages):
        s.doc.saveas(dxf); pdf_pages.append(s.doc)

def write_pdf(docs, path, title):
    import pymupdf as fitz
    from ezdxf.addons.drawing import RenderContext, Frontend, layout, pymupdf as pmb
    from ezdxf.addons.drawing.config import Configuration, ColorPolicy, BackgroundPolicy, LineweightPolicy
    out = fitz.open()
    cfg = Configuration(color_policy=ColorPolicy.BLACK, background_policy=BackgroundPolicy.WHITE,
                        lineweight_policy=LineweightPolicy.ABSOLUTE, min_lineweight=.13)
    for d in docs:
        be = pmb.PyMuPdfBackend()
        Frontend(RenderContext(d), be, config=cfg).draw_layout(d.modelspace())
        # page equals the sheet: extents are the border (5 mm in from the paper edge)
        data = be.get_pdf_bytes(layout.Page(W, H, layout.Units.mm, margins=layout.Margins.all(5)), settings=layout.Settings(fit_page=False, scale=1))
        with fitz.open("pdf", data) as one: out.insert_pdf(one)
    out.set_metadata({"author": "Vimal", "title": title}); out.save(path, deflate=True, garbage=4); out.close()
