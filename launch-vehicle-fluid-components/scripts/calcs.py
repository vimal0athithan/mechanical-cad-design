"""Design calculations (live Excel formulas) and two lumped-parameter simulations. Author: Vimal.
Every input marked 'assumed' is a study assumption, not data from any company."""
import math, pathlib, re, shutil, subprocess, tempfile
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = pathlib.Path(__file__).resolve().parent.parent
pi = math.pi
# row = (key, description, value or formula using {key}, unit, basis)   key None = heading
A = "assumed"
SHEETS = {
"1 Check valve": [
 (None, "Operating point (GN2 pressurant line)"),
 ("meop","Max expected operating pressure",5,"MPa",A), ("kp","Proof factor",1.5,"-",A), ("kb","Burst factor",2.5,"-",A),
 ("p","Flow-case inlet pressure",3,"MPa",A), ("T","Gas temperature",293,"K",A), ("R","N2 gas constant",296.8,"J/kg K","property"), ("mdot","Flow rate",0.05,"kg/s",A),
 ("rho","Gas density at inlet","={p}*1e6/({R}*{T})","kg/m3","ideal gas"),
 (None, "Pressure drop, incompressible estimate, poppet fully open (2 mm)"),
 ("a1","Seat bore area, dia 8","=PI()/4*8^2","mm2","CAD"),
 ("a2","Curtain area, dia 8 at 2 mm lift","=PI()*8*2","mm2","CAD"),
 ("a3","Area past 3 poppet flats","=3*(9^2*ACOS(6.8/9)-6.8*SQRT(9^2-6.8^2))","mm2","CAD"),
 ("a4","Lift-stop slots, 3 arms x 4 x 3","=3*4*3","mm2","CAD, conservative"),
 ("dp1","Drop, seat bore (Cd 0.8)","=({mdot}/(0.8*{a1}*1e-6))^2/(2*{rho})/1000","kPa","orifice eq."),
 ("dp2","Drop, curtain (Cd 0.65)","=({mdot}/(0.65*{a2}*1e-6))^2/(2*{rho})/1000","kPa","orifice eq."),
 ("dp3","Drop, flats (Cd 0.8)","=({mdot}/(0.8*{a3}*1e-6))^2/(2*{rho})/1000","kPa","orifice eq."),
 ("dp4","Drop, slots (Cd 0.7)","=({mdot}/(0.7*{a4}*1e-6))^2/(2*{rho})/1000","kPa","orifice eq."),
 ("dpt","Total drop (series, conservative)","={dp1}+{dp2}+{dp3}+{dp4}","kPa","sum"),
 ("dpr","Drop / inlet pressure (below 10 percent keeps estimate usable)","={dpt}/({p}*1000)*100","%","check"),
 (None, "Spring"),
 ("pc","Target cracking pressure",30,"kPa",A), ("ds","Effective seal diameter",9,"mm","land 8 to 10"),
 ("Fc","Cracking force","={pc}*1000*PI()/4*({ds}/1000)^2","N","p x A"),
 ("G","Shear modulus, SS 302",69000,"MPa","handbook"), ("d","Wire dia",1,"mm","CAD"), ("D","Mean coil dia",11,"mm","CAD"), ("Na","Active coils",4,"-","6 total"),
 ("k","Spring rate","={G}*{d}^4/(8*{D}^3*{Na})","N/mm","helical spring"),
 ("x0","Preload deflection","={Fc}/{k}","mm",""), ("Li","Installed length",12,"mm","CAD"),
 ("Lf","Free length to order","={Li}+{x0}","mm",""), ("Fm","Force at 2 mm lift","={Fc}+2*{k}","N",""),
 ("Kw","Wahl factor","=(4*{D}/{d}-1)/(4*{D}/{d}-4)+0.615/({D}/{d})","-",""),
 ("tau","Max shear stress","=8*{Fm}*{D}*{Kw}/(PI()*{d}^3)","MPa",""),
 ("Ls","Solid length","=6*{d}","mm","ground ends"), ("mar","Length margin at full lift","=({Li}-2)-{Ls}","mm","must be > 0"),
 (None, "Strength"),
 ("sh","Hoop stress at cavity, burst (ri 9, ro 16)","={meop}*{kb}*(16^2+9^2)/(16^2-9^2)","MPa","Lame"),
 ("sy","316L yield, annealed",170,"MPa","handbook min."), ("msh","Yield / hoop stress at burst","={sy}/{sh}","-","must be > 1"),
 ("Fs","Cap separating force at burst (seal dia 22)","={meop}*{kb}*PI()/4*22^2","N",""),
 ("tt","Thread shear stress, M24x1.5, 12 mm","={Fs}/(PI()*22.4*12*0.75)","MPa","75 percent area"),
 ("Fr","Reverse load on poppet at proof (dia 10)","={meop}*{kp}*PI()/4*10^2","N","upper bound"),
 ("sb","Seat bearing stress on PCTFE","={Fr}/(PI()/4*(10^2-8^2))","MPa","compare with supplier data"),
],
"2 Orifice union": [
 (None, "Orifice flow (MMH-like fuel)"),
 ("meop","Max expected operating pressure",3,"MPa",A), ("rho","Fuel density",875,"kg/m3","MMH near 20 C"), ("dp","Design pressure drop",0.5,"MPa",A),
 ("d","Orifice diameter",3,"mm","CAD"), ("D","Upstream bore",9,"mm","CAD"), ("Cd","Discharge coefficient, sharp edge",0.61,"-","to be calibrated"),
 ("Ao","Orifice area","=PI()/4*{d}^2","mm2",""),
 ("mdot","Mass flow","={Cd}*{Ao}*1e-6*SQRT(2*{rho}*{dp}*1e6/(1-({d}/{D})^4))","kg/s","ISO-style orifice eq."),
 ("v","Jet velocity","={mdot}/({rho}*{Ao}*1e-6)","m/s",""),
 ("mu","Viscosity",0.00085,"Pa s",A), ("Re","Reynolds number","={rho}*{v}*{d}/1000/{mu}","-","turbulent if > 1e4"),
 ("mw","Water flow at same pressure drop (bench calibration)","={mdot}*SQRT(998/{rho})","kg/s","same Cd assumed"),
 ("tol","Flow change for +0.02 mm on diameter","=((({d}+0.02)/{d})^2-1)*100","%","tolerance effect"),
 (None, "Strength and seals"),
 ("sd","Disc bending stress at MEOP (dp across disc)","=1.24*{meop}*(7.3/1.5)^2","MPa","simply supported plate"),
 ("sy","316L yield",170,"MPa","handbook min."), ("ms","Yield / disc stress","={sy}/{sd}","-","must be > 1"),
 ("sq","Face-seal squeeze (1.78 cord, 1.35 groove)","=(1.78-1.35)/1.78*100","%","target 20 to 30"),
],
"3 Filter": [
 (None, "Flow"),
 ("meop","Max expected operating pressure",3,"MPa",A), ("mdot","Design flow",0.128,"kg/s","matches orifice union"), ("rho","Fuel density",875,"kg/m3","MMH near 20 C"),
 ("Ag","Mesh area over collection grooves (4 x 5 mm, dia 17.5)","=4*5*PI()*17.5","mm2","CAD"), ("fo","Mesh open-area fraction",0.3,"-",A),
 ("Ao","Effective open area","={Ag}*{fo}","mm2",""),
 ("dpm","Clean-mesh pressure drop, orifice estimate","=({mdot}/(0.6*{Ao}*1e-6))^2/(2*{rho})/1000","kPa","lower bound"),
 ("vp","Velocity at dia 8 outlet bore","={mdot}/({rho}*PI()/4*0.008^2)","m/s",""),
 ("dpp","Port and turning losses, K = 1.5","=1.5*{rho}*{vp}^2/2/1000","kPa","K assumed"),
 ("dpt","Clean pressure drop estimate","={dpm}+{dpp}","kPa","confirm by test"),
 (None, "Strength"),
 ("st","Element tube hoop stress, clogged at MEOP (groove wall 0.9)","={meop}*7.9/0.9","MPa","thin wall"),
 ("sy","316L yield",170,"MPa","handbook min."), ("ms","Yield / tube stress","={sy}/{st}","-","mesh collapse rating is separate"),
 ("Fs","Cap separating force at proof (seal dia 27)","=1.5*{meop}*PI()/4*27^2","N",""),
 ("tt","Thread shear stress, M30x1.5, 12 mm","={Fs}/(PI()*28.4*12*0.75)","MPa","75 percent area"),
],
"4 Cryo flange": [
 (None, "Line (liquid oxygen)"),
 ("meop","Max expected operating pressure",1,"MPa",A), ("pr","Proof pressure","=1.5*{meop}","MPa",""), ("mdot","LOX flow",4.17,"kg/s",A), ("rho","LOX density",1141,"kg/m3","normal boiling point"),
 ("D","Bore",40,"mm","CAD"), ("v","Velocity","={mdot}/({rho}*PI()/4*({D}/1000)^2)","m/s",""),
 ("f","Darcy friction factor",0.015,"-",A), ("dpm","Pressure drop per metre","={f}/({D}/1000)*{rho}*{v}^2/2/1000","kPa/m","Darcy-Weisbach"),
 (None, "Thermal contraction, NIST cryogenic fit for 304 stainless (4 to 300 K)"),
 ("T","Cold temperature",90,"K",""),
 ("e90","Length change at T vs 293 K","=(-295.54-0.39811*{T}+0.0092683*{T}^2-0.000020261*{T}^3+0.000000017127*{T}^4)*1E-5","m/m","NIST"),
 ("dD","Diameter change at seal (dia 49)","=49*{e90}","mm",""),
 ("dL","Length change per metre of line","=1000*{e90}","mm/m","line needs flexibility"),
 (None, "Bolts (8 x M6 A2-70)"),
 ("Fp","Pressure end load at proof (seal dia 52.2)","={pr}*PI()/4*52.2^2","N",""),
 ("w","Seal seating line load",40,"N/mm","assumed; take from seal vendor"),
 ("Fg","Seal seating load","={w}*PI()*49","N",""), ("Fi","Preload per bolt",4500,"N",A),
 ("Ft","Total preload","=8*{Fi}","N",""), ("mb","Preload / (pressure + seal load)","={Ft}/({Fp}+{Fg})","-","target > 2"),
 ("As","M6 tensile stress area",20.1,"mm2","ISO 898"), ("Rp","A2-70 0.2 percent proof stress",450,"MPa","ISO 3506"),
 ("util","Bolt stress utilisation at preload","={Fi}/({As}*{Rp})*100","%",""),
 ("Tq","Tightening torque, K = 0.2","=0.2*{Fi}*0.006","N m","K depends on lubricant; verify"),
 ("le","Nut thread engagement / diameter","=5/6","-","standard full nut"),
],
"5 Pusher": [
 (None, "Force and stroke (GN2)"),
 ("p","Supply pressure",4,"MPa",A), ("Db","Bore",30,"mm","CAD"), ("s","Stroke (piston face to cushion)",44,"mm","CAD"), ("Fr","Seal friction",150,"N",A),
 ("F","Net force at full pressure","={p}*PI()/4*{Db}^2-{Fr}","N",""),
 ("E","Work over stroke if pressure held","={F}*{s}/1000","J","upper bound"),
 (None, "Strength"),
 ("sh","Cylinder hoop stress at proof (ri 15, ro 20)","=1.5*{p}*(20^2+15^2)/(20^2-15^2)","MPa","Lame"),
 ("sy","6061-T6 yield",240,"MPa","typical minimum"), ("ms","Yield / hoop stress","={sy}/{sh}","-",""),
 ("sr","Rod stress (dia 16)","={p}*PI()/4*{Db}^2/(PI()/4*16^2)","MPa",""),
 ("I","Rod second moment of area","=PI()*16^4/64","mm4",""),
 ("Pcr","Euler buckling load, K = 2, L = 62","=PI()^2*196000*{I}/(2*62)^2","N",""),
 ("mbk","Buckling load / thrust","={Pcr}/({p}*PI()/4*{Db}^2)","-",""),
 (None, "End stop"),
 ("Ac","Cushion ring area (dia 28 / 16)","=PI()/4*(28^2-16^2)","mm2","CAD"),
 ("Uc","Cushion energy at 30 percent strain (E = 40 MPa, t = 4)","=0.5*40*0.3^2*{Ac}*4/1000","J","rough; E assumed"),
 ("ratio","Stroke work / cushion capacity","={E}/{Uc}","-","> 1: load or external stop must absorb"),
 (None, "Mounting screws (4 x M5 ISO 4762)"),
 ("Fm","Load per screw at proof, 4 screws","=1.5*{p}*PI()/4*{Db}^2/4","N","no preload or prying included"),
 ("As","M5 tensile stress area",14.2,"mm2","ISO 898"), ("ss","Screw stress at proof","={Fm}/{As}","MPa","A2-70 proof stress 450"),
 ("hc","Head clearance to cylinder wall (PCD 52, head 8.5, wall dia 40)","=52/2-8.5/2-40/2","mm","CAD, must be > 0"),
 (None, "Gland vents (4 x dia 2.5 on PCD 25)"),
 ("web","Wall between vent hole and seal groove (dia 20.45 max)","=25/2-2.5/2-20.45/2","mm","CAD, target 1"),
 ("Av","Total vent area","=4*PI()/4*2.5^2","mm2","CAD"),
 ("ve","Mean air speed in vents at 2.06 m/s rod speed","=PI()/4*({Db}^2-16^2)*2.06/{Av}","m/s","incompressible; end of stroke, 50 kg load"),
],
}

def write_workbook(path):
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    wb.properties.creator = wb.properties.lastModifiedBy = "Vimal"
    for title, rows in SHEETS.items():
        ws = wb.create_sheet(title)
        ws.append(["Parameter", "Symbol", "Value", "Unit", "Basis / assumption"])
        for c in ws[1]: c.font = Font(bold=True)
        ref = {}
        for row in rows:
            if row[0] is None:
                ws.append([row[1]]); ws.cell(ws.max_row, 1).font = Font(bold=True, color="1F4E79"); continue
            key, desc, val, unit, basis = row
            r = ws.max_row + 1
            if isinstance(val, str):
                val = re.sub(r"\{(\w+)\}", lambda mm: ref[mm.group(1)], val)
            ws.append([desc, key, val, unit, basis]); ref[key] = "C%d" % r
            if basis in (A,) or "assumed" in str(basis):
                ws.cell(r, 3).fill = PatternFill("solid", fgColor="FFF2CC")
            ws.cell(r, 3).number_format = "0.000E+00" if key == "e90" else "#,##0.000"
        for col, w in zip("ABCDE", (58, 8, 16, 9, 34)): ws.column_dimensions[col].width = w
        for row_ in ws.iter_rows():
            for c in row_: c.alignment = Alignment(vertical="top", wrap_text=True)
        ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(path)

def recalc(path):
    """Recalculate with LibreOffice and return {sheet: {key: value}}."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(tmp), str(path)], check=True, capture_output=True)
    out = tmp / path.name
    wb = openpyxl.load_workbook(out, data_only=True)
    res = {ws.title: {r[1].value: r[2].value for r in ws.iter_rows(min_row=2) if r[1].value} for ws in wb}
    shutil.copy(out, path)   # keep cached values so the file shows numbers anywhere
    return res

def check_valve_sim(res):
    """Quasi-static lift and total pressure drop against flow."""
    r = res["1 Check valve"]; rho, k, Fc = r["rho"], r["k"], r["Fc"]
    a_seat, a_face, a3, a4 = pi / 4 * 9e-3**2, pi / 4 * 17.8e-3**2 - r["a3"] * 1e-6, r["a3"] * 1e-6, r["a4"] * 1e-6
    def drops(md, h):
        q = lambda cd, a: (md / (cd * a))**2 / (2 * rho)
        return q(0.8, r["a1"] * 1e-6), q(0.65, pi * 8e-3 * h * 1e-3), q(0.8, a3), q(0.7, a4)
    flows = np.linspace(0.002, 0.08, 80); lift, dp = [], []
    for md in flows:
        f = lambda h: drops(md, h)[1] * a_seat + drops(md, h)[2] * a_face - (Fc + k * h)
        if f(2.0) >= 0: h = 2.0
        else:
            lo, hi = 1e-3, 2.0
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
            h = (lo + hi) / 2
        lift.append(h); dp.append(sum(drops(md, h)) / 1000)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), layout="constrained")
    ax[0].plot(flows * 1000, lift); ax[0].set(xlabel="GN2 flow (g/s)", ylabel="Poppet lift (mm)", title="Poppet lift (quasi-static)")
    ax[1].plot(flows * 1000, dp); ax[1].set(xlabel="GN2 flow (g/s)", ylabel="Total pressure drop (kPa)", title="Pressure drop at 3 MPa inlet")
    for a in ax: a.grid(alpha=0.3)
    fig.savefig(ROOT / "01_gn2_check_valve" / "simulation_lift_dp.png", dpi=180); plt.close(fig)
    full = next((q * 1000 for q, h in zip(flows, lift) if h >= 2.0), None)
    return {"full_open_g_s": full, "lift_at_50g_s": float(np.interp(0.05, flows, lift)), "dp_at_50g_s_kPa": float(np.interp(0.05, flows, dp))}

def pusher_sim(mass=50.0):
    """Gas fills the cap chamber through the dia 4 port and drives an assumed moving mass."""
    g, R, T, ps, Cd, Ah = 1.4, 296.8, 293.0, 4e6, 0.7, pi / 4 * 4e-3**2
    A_ = pi / 4 * 0.030**2; V0 = A_ * 0.002
    p, x, v, t, dt = 1e5, 0.0, 0.0, 0.0, 2e-6
    out = []
    while x < 0.044 and t < 1:
        pr = min(max(p / ps, (2 / (g + 1))**(g / (g - 1))), 1.0)
        md = Cd * Ah * ps * math.sqrt(2 * g / ((g - 1) * R * T) * max(pr**(2 / g) - pr**((g + 1) / g), 0))
        V = V0 + A_ * x
        p += g / V * (R * T * md - p * A_ * v) * dt
        F = (p - 1e5) * A_ - 150
        v = max(v + (F / mass) * dt, 0.0) if (v > 0 or F > 0) else 0.0
        x += v * dt; t += dt
        out.append((t * 1000, x * 1000, v, p / 1e6))
    d = np.array(out)
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.2), layout="constrained")
    for a, i, lab, ttl in zip(ax, (1, 2, 3), ("Stroke (mm)", "Speed (m/s)", "Chamber pressure (MPa)"), ("Stroke", "Speed", "Cap-side pressure")):
        a.plot(d[:, 0], d[:, i]); a.set(xlabel="Time (ms)", ylabel=lab, title="%s, %d kg load" % (ttl, mass)); a.grid(alpha=0.3)
    fig.savefig(ROOT / "05_pneumatic_pusher" / "simulation_stroke.png", dpi=180); plt.close(fig)
    return {"time_ms": float(d[-1, 0]), "end_speed_m_s": float(d[-1, 2]), "end_energy_J": float(0.5 * mass * d[-1, 2]**2)}

def main():
    for k in ("01_gn2_check_valve", "05_pneumatic_pusher"): (ROOT / k).mkdir(parents=True, exist_ok=True)
    path = ROOT / "design_calculations.xlsx"
    write_workbook(path)
    res = recalc(path)
    for s, d in res.items():
        print("\n== " + s)
        for key, val in d.items():
            print("  %-6s %s" % (key, ("%.5g" % val) if isinstance(val, (int, float)) else val))
    cv, pp = check_valve_sim(res), pusher_sim()
    print("\ncheck valve sim", cv, "\npusher sim", pp)
    return res, cv, pp

if __name__ == "__main__":
    main()
