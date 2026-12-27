"""Integrated airframe layout screen (R01-R05 together). Source of the 18 §3 baseline since
2026-12-27; an estimate, not released for manufacture.

One parameter set drives body shape, intake, engine, afterburner, tank, wing
box, tail, masses, CG, neutral point, yaw stability and a drag estimate, so a
change to one shows up in all of them. Standard library only.

    python3 tools/integrated_layout.py            # report for both candidates
    python3 tools/integrated_layout.py --json
    python3 tools/integrated_layout.py --write    # refresh the station CSV
Trade tables come from tools/integrated_layout_search.py.

Datum: nose tip (here the intake lip plane) x=0, +X aft, +Z up. SI in code,
mm where a name says so. Every value tagged ASSUMED needs evidence; screening
methods (slender-body area rule, DATCOM-style lift slopes, one-dimensional
inlet momentum) carry no validated error bound here.
"""
import argparse
import bisect
import csv
import json
import math
from pathlib import Path

if __package__:
    from .loads_recovery import isa_density
    from .geometry_candidates import WING_MAC_M, WING_ROOT_CHORD_M, WING_TIP_CHORD_M
else:
    from loads_recovery import isa_density
    from geometry_candidates import WING_MAC_M, WING_ROOT_CHORD_M, WING_TIP_CHORD_M

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "proposals/geometry/integrated_layout"
GAMMA, R_AIR = 1.4, 287.05

# --- Sourced engine envelope --------------------------------------------------
# JetCat P550-PRO-S product page, read 2026-12-27: 419 mm, 175 mm, 5400 g, PR 3.8.
# JetCat PRO Engines 2024 catalogue: GL/GH 419/416 mm (including starter),
# 178.6 mm, 5305/4900 g. Datasheet V1.1: 0.93 kg/s, 550 N, 1650 ml/min.
ENGINE = dict(length=0.419, od=0.175, od_gl_gh=0.1786, mass=5.40, w_static=0.93)
# Baseline unit (18 s3.4, 36) for comparison: 385 mm long, 100 mm rings, 0.83 kg.
# Envelope agreed with the propulsion workstream (PR 3, docs 44-45): 125 mm
# diffuser + 550 mm burner + 300 mm nozzle and closure; 127 mm over the blanket plus 3 mm
# of ventilated space each side; 94 mm outside at the nozzle; fixed 88 mm throat
# (90 mm ring as the stand-test alternative, doc 47);
# hot section 2.6 kg from its CAD and tail wrap (doc 48), pump and valves 0.6 kg placed forward.
AB = dict(length=0.975, cone=0.300, clear_od=0.133, exit_od=0.094, throat=0.088,
          hot_kg=2.60, cold_kg=0.60)
TI_FROM = 1.400  # titanium skin aft of here, for the engine case and burner heat (doc 48)
PIPE_KG_M = 1.55  # 100 mm x 0.5 mm stainless pipe plus blanket, ASSUMED

# --- Controlled planform, 18 s3.2 ---------------------------------------------
B, S_W, SWEEP, TC = 0.95, 0.14, math.radians(30), 0.04
Y_MAC = B / 6 * (1 + 2 * 0.4) / 1.4
MAC_LE_OFFSET = Y_MAC * math.tan(SWEEP)

RHO_CFRP = 1550.0  # kg/m3, ASSUMED generic carbon/epoxy laminate


# --- Tail drive (doc 41) ------------------------------------------------------
# Servos sit in the cool bay above the wing spar. Three 5 mm rods run aft, one each
# side to a stabilator hub and one on top to the rudder. They use the free ring
# around the afterburner; only beside the engine do they need shallow blisters.
# Hubs are sunk into the ring the nozzle closure leaves. PROPOSED.
SPINE = dict(width=0.012, height=0.0045, x0=1.140, x1=1.680, ring=0.009)
HUB = dict(width=0.020, sunk=0.006, height=0.022, half_len=0.160, spindle=0.010, bearing_span=0.018)
DROGUE = dict(width=0.032, height=0.034, x0=2.200, x1=2.600, bay=(2.350, 2.596), end=0.75)
# Belly pads (doc 51) as inset wear plates 3 mm proud, and a tail shoe because the landing
# attitude puts the tail down first (tools/airframe_loads.py). x is mid-pad.
# A front skid swings down for landing: pivot at the front of its bay, shoe trailing
# at about 1065 mm, about 100 mm of damped travel (doc 51). It stows flush in the
# 54 deg gap the tank leaves under the duct; the fixed front pad sits ahead of it.
SKID_BAY = dict(x0=0.842, x1=1.096, width=0.044, depth=0.040, kg=0.81, x=0.93)
PADS = (dict(x=0.775, width=0.040, height=0.003, half_len=0.06, kg=0.10),
        dict(x=1.750, width=0.040, height=0.003, half_len=0.12, kg=0.25),
        dict(x=2.530, width=0.030, height=0.003, half_len=0.07, kg=0.10))
SERVO = dict(length=0.0404, thick=0.0201, height=0.0381, kg=0.070, stall_nm=7.35)
# PX4 docs: Cube 38.25 x 38.25 x 22.3 mm, standard carrier 94.5 x 44.3 x 17.3 mm.
# getfpv: mini carrier 47.5 x 38.5 x 17.8 mm. Heights are added: worst stack.
AUTOPILOT = dict(length=0.0475, width=0.0385, height=0.0178 + 0.0223, pad=0.002)
PACK_6S = dict(length=0.108, width=0.042, height=0.034, pad=0.002)  # doc 50
BOOM = dict(ahead=0.330, od=0.008, kg=0.06)  # 1.7 body diameters ahead of the lip, doc 52


def candidate():
    """Selected layout. Replace values here; everything else follows."""
    return dict(
        name="integrated", length=2.60, pipe=0.0,
        knots=[(0.000, 0.0408), (0.120, 0.0536), (0.240, 0.0623), (0.383, 0.0718), (0.545, 0.0812),
               (0.718, 0.0893), (0.880, 0.0935), (1.056, 0.0961), (1.226, 0.0945),
               (1.406, 0.0963), (1.635, 0.0943), (1.815, 0.0917), (1.995, 0.0878),
               (2.148, 0.0823), (2.270, 0.0756), (2.396, 0.0635), (2.504, 0.0541),
               (2.600, 0.0522)],
        lip_d=0.080, duct_d=0.088, face_d=0.115, duct_wall=0.0006,
        skin=0.0010, engine_gap=0.0055, joint_gap=0.010,
        box_x=1.145, box_w=0.080, tank_len=0.281, tank_sector=0.85, fuel_kg=3.00,
        pump_x=0.58, avionics_x=0.745, autopilot_x=0.785, ballast_x=0.13, ballast_kg=3.02, gear_kg=0.0,
        stab_x=2.43, stab=dict(area=0.038, semi=0.188),
        fin_x=2.15, fin=dict(area=0.029, height=0.173), rudder_frac=0.20)


# --- Geometry -----------------------------------------------------------------
class Body:
    """Cross-section area is a natural cubic spline of station, so area and
    its slope and curvature are continuous; radius follows from the area."""

    def __init__(self, knots):
        x = [k[0] for k in knots]
        if len(x) < 3 or any(b <= a for a, b in zip(x, x[1:])) or min(k[1] for k in knots) <= 0:
            raise ValueError("knots need increasing x and positive radius")
        r = [math.pi * k[1] ** 2 for k in knots]
        n = len(x)
        h = [x[i + 1] - x[i] for i in range(n - 1)]
        c2, u = [0.0] * n, [0.0] * n  # second derivatives, Thomas algorithm
        for i in range(1, n - 1):
            p = 2 * (h[i - 1] + h[i]) - h[i - 1] * c2[i - 1]
            c2[i] = h[i] / p
            u[i] = (6 * ((r[i + 1] - r[i]) / h[i] - (r[i] - r[i - 1]) / h[i - 1]) - h[i - 1] * u[i - 1]) / p
        m = [0.0] * n
        for i in range(n - 2, 0, -1):
            m[i] = u[i] - c2[i] * m[i + 1]
        self.x, self.r, self.h, self.m = x, r, h, m

    def _seg(self, x):
        if not self.x[0] - 1e-9 <= x <= self.x[-1] + 1e-9:
            raise ValueError("station outside body")
        return min(max(bisect.bisect_right(self.x, x) - 1, 0), len(self.h) - 1)

    def area(self, x):
        i = self._seg(x)
        h = self.h[i]
        a, b = (self.x[i + 1] - x) / h, (x - self.x[i]) / h
        return (a * self.r[i] + b * self.r[i + 1]
                + ((a ** 3 - a) * self.m[i] + (b ** 3 - b) * self.m[i + 1]) * h * h / 6)

    def radius(self, x):
        return math.sqrt(self.area(x) / math.pi)

    def slope(self, x):
        """dR/dx from dS/dx."""
        i = self._seg(x)
        h = self.h[i]
        a, b = (self.x[i + 1] - x) / h, (x - self.x[i]) / h
        ds = ((self.r[i + 1] - self.r[i]) / h
              + (-(3 * a * a - 1) * self.m[i] + (3 * b * b - 1) * self.m[i + 1]) * h / 6)
        return ds / (2 * math.pi * self.radius(x))


def _integrate(f, a, b, n=200):
    n += n % 2
    h = (b - a) / n
    return h / 3 * (f(a) + f(b) + sum((4 if i % 2 else 2) * f(a + i * h) for i in range(1, n)))


def _wetted(body, a, b):
    return _integrate(lambda x: 2 * math.pi * body.radius(x), a, b)


def stations(c):
    """Axial stack derived from the aft end, so the jet never enters a tailcone."""
    s = dict(exit=c["length"])
    s["ab_front"] = s["exit"] - AB["length"]
    s["pipe_front"] = s["ab_front"] - c["pipe"]
    s["engine_aft"] = s["pipe_front"] - c["joint_gap"]
    s["engine_front"] = s["engine_aft"] - ENGINE["length"]
    s["box_front"] = c["box_x"] - c["box_w"] / 2
    s["box_aft"] = c["box_x"] + c["box_w"] / 2
    s["tank_aft"] = s["box_front"] - 0.005  # the bay above the spar holds the tail servos
    s["tank_front"] = s["tank_aft"] - c["tank_len"]
    s["root_le"] = c["box_x"] - WING_ROOT_CHORD_M / 2
    s["mac_c4"] = s["root_le"] + MAC_LE_OFFSET + 0.25 * WING_MAC_M
    return s


def tank_volume(c, body):
    """Annulus between duct and skin; 5 mm bladder/foam allowance each side."""
    s = stations(c)
    ri = c["duct_d"] / 2 + c["duct_wall"] + 0.005
    return _integrate(lambda x: c["tank_sector"] * math.pi * ((body.radius(x) - c["skin"] - 0.005) ** 2 - ri ** 2),
                      s["tank_front"], s["tank_aft"], 60)


def duct_ro(c, x):
    """Duct outer radius: lip to full bore over the first 0.35 m."""
    return (c["lip_d"] + min(1.0, x / 0.35) * (c["duct_d"] - c["lip_d"])) / 2 + c["duct_wall"]


def ab_radius(c, x):
    """Outside of the afterburner envelope, ventilated space included."""
    end = c["length"] - AB["cone"]
    r0, r1 = AB["clear_od"] / 2, AB["exit_od"] / 2
    return r0 + (r1 - r0) * min(1.0, max(0.0, (x - end) / 0.130))


def fits(c, body):
    """Radial/axial clearances in mm; negative means interference."""
    s, out = stations(c), {}
    n = 40
    inner = lambda x: body.radius(x) - c["skin"]
    eng = [s["engine_front"] + ENGINE["length"] * i / n for i in range(n + 1)]
    out["engine radial gap (175 mm P550-PRO-S)"] = min(inner(x) for x in eng) - ENGINE["od"] / 2 - c["engine_gap"]
    out["engine radial gap (178.6 mm GL/GH), bare"] = min(inner(x) for x in eng) - ENGINE["od_gl_gh"] / 2
    ab = [s["ab_front"] + (AB["length"] - AB["cone"]) * i / n for i in range(n + 1)]
    out["afterburner burner section gap"] = min(inner(x) for x in ab) - AB["clear_od"] / 2
    out["nozzle exit gap"] = inner(c["length"]) - AB["exit_od"] / 2 - 0.002
    ro = c["duct_d"] / 2 + c["duct_wall"]
    fwd = [0.05 + (s["engine_front"] - 0.05) * i / n for i in range(n + 1)]
    out["duct radial gap, 0.05 m to engine"] = min(inner(x) - duct_ro(c, x) for x in fwd)
    if c["gear_kg"] > 0:  # fallback only: an 80 x 30 mm wheel laid flat under the duct
        wheel = [s["tank_front"] + (s["engine_front"] - s["tank_front"]) * i / n for i in range(n + 1)]
        out["80x30 mm wheel stowed beside duct"] = min(inner(x) for x in wheel) - math.hypot(0.040, ro + 0.030)
    # flat boxes on the round duct: the outer corners meet the skin first
    for key, d, xm in (("autopilot on mini carrier, corner to skin", AUTOPILOT, c["autopilot_x"]),
                       ("6S pack, corner to skin", PACK_6S, c["avionics_x"])):
        r_in = min(inner(xm + f * d["length"] / 2) for f in (-1, 0, 1))
        out[key] = r_in - math.hypot(d["width"] / 2, ro + d["pad"] + d["height"])
    bay = [s["box_front"] + c["box_w"] * i / 8 for i in range(9)]
    out["tail servos above spar, corner to skin"] = min(inner(x) for x in bay) - math.hypot(
        SERVO["thick"] / 2, ro + 0.001 + SERVO["height"])
    half = math.pi * (1 - c["tank_sector"])
    out["landing skid bay, side to tank"] = (ro + 0.005) * math.sin(half) - SKID_BAY["width"] / 2
    out["landing skid bay, depth"] = min(inner(x) for x in (SKID_BAY["x0"], SKID_BAY["x1"])) - ro - 0.002 - SKID_BAY["depth"]
    aft = [s["ab_front"] + 0.03 + (hinge_x(c) - HUB["half_len"] - s["ab_front"] - 0.03) * i / n for i in range(n + 1)]
    out["control rods in ring round afterburner"] = min(inner(x) for x in aft) - AB["clear_od"] / 2 - SPINE["ring"]
    hx = hinge_x(c)
    out["stabilator hub sunk beside nozzle"] = min(
        inner(x) - ab_radius(c, x) for x in (hx - 0.015, hx, hx + 0.015)) - HUB["sunk"] - 0.001
    out["wing box to engine front face, axial"] = s["engine_front"] - s["box_aft"] - 0.010
    # low wing: 6 mm box centred z_box below the axis, 3 mm to the duct, inside the skin
    z = box_z(c)
    out["wing box below duct, half-width inside skin"] = math.sqrt(
        max(0.0, inner(c["box_x"]) ** 2 - (abs(z) + 0.0035) ** 2)) - 0.040
    out["avionics annulus depth over 38 mm need"] = inner(c["avionics_x"]) - ro - 0.038
    return {k: v * 1000 for k, v in out.items()}


def box_z(c):
    return -(c["duct_d"] / 2 + c["duct_wall"] + 0.003 + 0.0035)


def pad_area(c, x):
    aft = c["length"] - 2.6
    return sum(p["width"] * p["height"] * _bump(x - (aft if p["x"] > 2 else 0), p["x"] - p["half_len"], p["x"] + p["half_len"],
                                               p["half_len"], p["half_len"], 0.0) for p in PADS)


def _bump(x, x0, x1, nose, tail, end):
    """Smooth 0..1 profile: parabolic nose and tail, `end` left at x1."""
    if not x0 <= x <= x1:
        return 0.0
    u, v = min(1.0, (x - x0) / nose), max(0.0, (x - (x1 - tail)) / tail)
    return u * (2 - u) * (1 - (1 - end) * v * v)


def fairing_area(c, x):
    """Cross-section of rod fairings, stabilator hubs and drogue housing at x."""
    aft = c["length"] - DROGUE["x1"]  # the housing moves with the tail
    side_end = hinge_x(c) + HUB["half_len"]
    a = 3 * SPINE["width"] * SPINE["height"] * _bump(x, SPINE["x0"], SPINE["x1"], 0.10, 0.10, 0.0)
    a += 2 * math.pi / 4 * HUB["width"] * HUB["height"] * _bump(
        x, side_end - 2 * HUB["half_len"], side_end, HUB["half_len"], HUB["half_len"], 0.0)
    return a + DROGUE["width"] * DROGUE["height"] * _bump(
        x, DROGUE["x0"] + aft, DROGUE["x1"] + aft, 0.15, 0.04, DROGUE["end"])


def stab_mac(c):
    root = 2 * (c["stab"]["area"] / 2) / (c["stab"]["semi"] * (1 + TAIL_TAPER))
    return root * 2 / 3 * (1 + TAIL_TAPER + TAIL_TAPER ** 2) / (1 + TAIL_TAPER)


def hinge_x(c):
    """Stabilator spindle at 35% of the mean chord; stab_x is mid-chord."""
    return c["stab_x"] - 0.15 * stab_mac(c)


def appendage_area(c, x):
    """Everything outside the body at x, as the area rule sees it."""
    s, st, fn = stations(c), c["stab"], c["fin"]
    return (2 * panel_cut(x, s["root_le"], 0.075, B / 2, WING_ROOT_CHORD_M, WING_TIP_CHORD_M, SWEEP, TC)
            + 2 * tail_cut(x, st["area"] / 2, st["semi"], c["stab_x"], STAB_TC)
            + tail_cut(x, fn["area"], fn["height"], c["fin_x"], FIN_TC) + fairing_area(c, x) + pad_area(c, x))


# --- Inlet --------------------------------------------------------------------
def isa(alt):
    t = 288.15 - 0.0065 * alt
    return t, isa_density(alt) * R_AIR * t


def mach_from_area_ratio(ar):
    """Subsonic root of A/A*."""
    if ar < 1:
        return None
    f = lambda m: (1 / m) * ((2 / 2.4) * (1 + 0.2 * m * m)) ** 3 - ar
    lo, hi = 1e-4, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def shock_recovery(m):
    if m <= 1:
        return 1.0
    return ((1.2 * m * m / (1 + 0.2 * m * m)) ** 3.5) * ((2.4 / (2.8 * m * m - 0.4)) ** 2.5)


def inlet(lip_d, mach, alt):
    """Engine corrected flow follows N/sqrt(Tt) at constant rpm (13 Method B)."""
    t, p = isa(alt)
    tt = t * (1 + 0.2 * mach * mach)
    pt = p * (1 + 0.2 * mach * mach) ** 3.5 * shock_recovery(mach)
    wcorr = ENGINE["w_static"] * math.sqrt(288.15 / tt)
    w = wcorr * (pt / 101325) / math.sqrt(tt / 288.15)
    k = math.sqrt(GAMMA / R_AIR) * (1.2 ** -3)
    a_star = w * math.sqrt(tt) / (pt * k)
    a_lip = math.pi * lip_d ** 2 / 4
    m = mach_from_area_ratio(a_lip / a_star)
    out = dict(mass_flow=w, choke_d_mm=1000 * math.sqrt(4 * a_star / math.pi), lip_mach=m)
    if m is None or mach == 0:
        return out
    v0 = mach * math.sqrt(GAMMA * R_AIR * t)
    a0 = w / (p / (R_AIR * t) * v0)
    ps = pt / (1 + 0.2 * m * m) ** 3.5
    v = m * math.sqrt(GAMMA * R_AIR * tt / (1 + 0.2 * m * m))
    out.update(capture_ratio=a0 / a_lip, a0=a0, additive_n=a_lip * (ps - p) + w * (v - v0))
    return out


def duct_loss(c):
    """Friction total-pressure loss fraction of the constant-diameter duct at M1/10 kft."""
    i = inlet(c["duct_d"], 1.0, 3048)
    m = i["lip_mach"]
    s = stations(c)
    return 4 * 0.003 * s["engine_front"] / c["duct_d"] * 0.7 * m * m


# --- Drag ---------------------------------------------------------------------
def panel_cut(x, root_le, y0, y1, c0, c1, sweep, tc, n=60):
    """One straight-tapered parabolic-section panel's cross-section at x (M=1 cut).
    c0 and root_le are at y=0; the exposed part runs y0..y1, c1 is at y1."""
    h, tot = (y1 - y0) / n, 0.0
    for i in range(n):
        y = y0 + (i + 0.5) * h
        ch = c0 + (c1 - c0) * y / y1
        u = (x - root_le - y * math.tan(sweep)) / ch
        if 0 < u < 1:
            tot += 4 * tc * ch * u * (1 - u) * h
    return tot


STAB_TC, FIN_TC = 0.05, 0.04  # PROPOSED; 18 s3.2 had 0.06
TAIL_SWEEP, TAIL_TAPER = math.radians(45), 0.43  # taper from 38; sweep PROPOSED


def tail_cut(x, area, height, x_mid, tc):
    """One swept tail panel of given exposed area and height, mid-chord-centred."""
    c0 = 2 * area / (height * (1 + TAIL_TAPER))
    le = x_mid - 0.25 * area / height - 0.45 * height * math.tan(TAIL_SWEEP)
    return panel_cut(x, le, 0.0, height, c0, TAIL_TAPER * c0, TAIL_SWEEP, tc, 24)


def wave_drag_area(area, length, harmonics=50, n=400):
    """von Karman slender-body D/q for area(x): (pi/4) sum k*a_k^2 with
    S'(x) = sum a_k sin(k theta). harmonics=50 resolves about beta*R at M1.1;
    lip and base slope steps make the sum grow slowly with it."""
    th = [math.pi * i / n for i in range(n + 1)]
    s = [area(length / 2 * (1 - math.cos(t))) for t in th]
    total = 0.0
    for k in range(1, harmonics + 1):
        # a_k = (2/pi) int S'(x) sin(k th) dth ; use dS over each cell
        ak = 0.0
        for i in range(n):
            tm = (th[i] + th[i + 1]) / 2
            dx = length / 2 * math.sin(tm) * (th[i + 1] - th[i])
            ak += (s[i + 1] - s[i]) / dx * math.sin(k * tm) * (th[i + 1] - th[i])
        total += k * (2 / math.pi * ak) ** 2
    return math.pi / 4 * total


CANCEL = 0.6  # share of the area-rule benefit assumed real, ASSUMED (doc 47)


def drag(c, mach=1.05, alt=3048):
    body, s = Body(c["knots"]), stations(c)
    t, p = isa(alt)
    v = mach * math.sqrt(GAMMA * R_AIR * t)
    q = 0.7 * p * mach * mach
    mu = 1.458e-6 * t ** 1.5 / (t + 110.4)
    cf = lambda l: 0.455 / math.log10(p / (R_AIR * t) * v * l / mu) ** 2.58 * (1 + 0.144 * mach ** 2) ** -0.65
    y0 = body.radius(c["box_x"]) * 0.8
    st, fn = c["stab"], c["fin"]

    L = c["length"]
    clamp = lambda x: min(max(x, 0.0), L)
    ext = lambda x: appendage_area(c, clamp(x))
    alone = lambda x: body.area(clamp(x))
    joined = q * wave_drag_area(lambda x: alone(x) + ext(x), L)
    separate = q * (wave_drag_area(alone, L) + wave_drag_area(ext, L))
    # added surface: side walls only, since each fairing covers its own width of skin
    wet = (3 * 2 * SPINE["height"] * (SPINE["x1"] - SPINE["x0"])
           + 2 * 2 * HUB["half_len"] * 0.7 * 2 * HUB["width"]
           + 2 * DROGUE["height"] * (DROGUE["x1"] - DROGUE["x0"])
           + sum(4 * p["height"] * p["half_len"] for p in PADS))

    jet = math.pi * AB["throat"] ** 2 / 4  # lit exit, docs 44-46
    base = max(0.0, body.area(c["length"]) - jet)
    exposed = S_W - 2 * y0 * (WING_ROOT_CHORD_M + (WING_TIP_CHORD_M - WING_ROOT_CHORD_M) * y0 / B)
    w = 20.0 * 9.81
    d = dict(
        wave=CANCEL * joined + (1 - CANCEL) * separate,
        body_friction=q * cf(c["length"]) * _wetted(body, 0, c["length"]),
        wing_friction=q * cf(WING_MAC_M) * 2 * exposed,
        tail_friction=q * cf(0.09) * 2 * (st["area"] + fn["area"]),
        fairing_friction=q * cf(1.0) * wet,
        boom_friction=q * cf(0.35) * math.pi * BOOM["od"] * (BOOM["ahead"] + 0.10),
        additive=inlet(c["lip_d"], mach, alt).get("additive_n", float("nan")),
        base=q * 0.12 * (base + DROGUE["end"] * DROGUE["width"] * DROGUE["height"]),   # Cp_base=-0.12 ASSUMED
        induced=w * w / (q * math.pi * B * B * 0.85),
        gaps=q * 0.0002 * _wetted(body, 0, c["length"]),  # excrescence ASSUMED
    )
    d["total"] = sum(d.values())
    d["total_full_cancel"] = d["total"] - d["wave"] + joined
    d["total_no_cancel"] = d["total"] - d["wave"] + separate
    return d


# --- Mass and CG --------------------------------------------------------------
def mass_rows(c):
    """name: (kg, x, +/-kg, +/-m). Baseline rows from 18 s3.4 unless noted."""
    body, s = Body(c["knots"]), stations(c)
    centroid = lambda a, b: _integrate(lambda x: 2 * math.pi * x * body.radius(x), a, b) / _wetted(body, a, b)
    fwd_x, aft_x = centroid(0, TI_FROM), centroid(TI_FROM, c["length"])
    duct_len = s["engine_front"]
    duct = math.pi * c["duct_d"] * c["duct_wall"] * duct_len * RHO_CFRP * 1.15  # joints
    rows = {
        "engine": (ENGINE["mass"], s["engine_front"] + ENGINE["length"] / 2, 0.05, 0.020),
        "wing": (0.60 * S_W / 0.14, s["mac_c4"] + 0.02, 0.06, 0.005),  # 0.50 + thicker skin, doc 40
        "stabilator": (0.10 * c["stab"]["area"] / 0.01543, c["stab_x"], 0.02, 0.005),
        "fin and rudder": (4.0 * c["fin"]["area"] + 0.03, c["fin_x"], 0.03, 0.005),  # 4 kg/m2 ASSUMED
        # doc 41 estimate: 0.7 mm CFRP to TI_FROM, 0.4 mm Ti behind it,
        # 20% for joints and fasteners, frames and hatches 0.55 kg ASSUMED
        "forward fuselage skin": (1.2 * 0.0007 * RHO_CFRP * _wetted(body, 0, TI_FROM), fwd_x, 0.12, 0.020),
        "aft metal skin": (1.2 * 0.0004 * 4430 * _wetted(body, TI_FROM, c["length"]), aft_x, 0.12, 0.010),
        "frames and hatches": (0.55, 1.45, 0.15, 0.050),
        # ASSUMED allowances: spindles, bearings, ring; three 5 mm Ti tubes, guides, blisters;
        # canopy, riser and mechanical lock
        "stabilator hubs and frames": (0.24, hinge_x(c), 0.05, 0.010),
        "rods, guides and blisters": (0.22, (SPINE["x0"] + c["length"]) / 2, 0.10, 0.050),
        "burner link frame and engine-bay foil": (0.20, 1.95, 0.06, 0.050),  # doc 48, ASSUMED split
        "tail servos and links": (3 * SERVO["kg"] + 0.05, c["box_x"], 0.02, 0.010),
        "drogue, riser and door lock": (0.17, sum(DROGUE["bay"]) / 2, 0.04, 0.010),
        "static boom": (BOOM["kg"], -BOOM["ahead"] / 2, 0.01, 0.010),
        "intake duct": (duct, duct_len / 2, 0.05, 0.010),
        "fuel system": (0.50, c["pump_x"], 0.05, 0.020),
        "avionics and batteries": (1.10, c["avionics_x"], 0.05, 0.010),
        # fallback only (doc 51); the main case takes off from a ground cradle
        "landing gear": (c["gear_kg"], s["box_front"] - 0.10, 0.10, 0.020),
        "front landing skid": (0.0 if c["gear_kg"] else SKID_BAY["kg"], SKID_BAY["x"], 0.10, 0.030),
        "belly pads and tail shoe": (sum(p["kg"] for p in PADS), sum(p["kg"] * p["x"] for p in PADS) / sum(p["kg"] for p in PADS), 0.08, 0.030),
        "misc": (0.30, s["box_front"], 0.05, 0.050),
        "ballast": (c["ballast_kg"], c["ballast_x"], 0.0, 0.0),
    }
    rows["afterburner hot section"] = (AB["hot_kg"], s["ab_front"] + 0.475 * AB["length"], 0.30, 0.030)
    rows["afterburner pump, valves, igniter"] = (AB["cold_kg"], c["pump_x"], 0.10, 0.020)
    rows["jet pipe"] = (PIPE_KG_M * c["pipe"], s["ab_front"] - c["pipe"] / 2, 0.05, 0.010)
    return {k: v for k, v in rows.items() if v[0] > 0}


def cg_sweep(c, points=21):
    rows, s = mass_rows(c), stations(c)
    dry = sum(r[0] for r in rows.values())
    mom = sum(r[0] * r[1] for r in rows.values())
    xf = (s["tank_front"] + s["tank_aft"]) / 2
    states = []
    for i in range(points):
        mf = c["fuel_kg"] * i / (points - 1)
        states.append((mf, dry + mf, (mom + mf * xf) / (dry + mf)))
    # independent worst case: each row at the mass/station extreme that moves CG most
    bounds = []
    for mf, m, cg in (states[0], states[-1]):
        for sign in (-1, 1):
            tm, tmom = mf, mf * (xf + sign * 0.010)
            for kg, x, dm, dx in rows.values():
                xx = x + sign * dx
                mm = kg + (dm if (xx - cg) * sign > 0 else -dm)
                tm, tmom = tm + mm, tmom + mm * xx
            bounds.append(tmom / tm)
    return dict(dry_kg=dry, full_kg=dry + c["fuel_kg"], fuel_x=xf,
                empty_cg=states[0][2], full_cg=states[-1][2],
                excursion_mm=1000 * (max(x[2] for x in states) - min(x[2] for x in states)),
                min_cg=min(bounds), max_cg=max(bounds), states=states)


# --- Stability ----------------------------------------------------------------
def lift_slope(ar, tan_half, mach):
    """DATCOM/Helmbold subsonic form, per rad on own area."""
    b2 = 1 - mach * mach
    return 2 * math.pi * ar / (2 + math.sqrt(4 + ar * ar * (b2 + tan_half ** 2)))


def neutral_point(c, mach=0.3, boat_tail=0.5):
    """Slender-body fuselage + wing + stabilator. boat_tail scales the aft-body
    potential-flow download (1 = inviscid, 0 = fully separated)."""
    body, s = Body(c["knots"]), stations(c)
    if mach < 1:
        aw = lift_slope(B * B / S_W, 0.444, mach)
        xw = s["mac_c4"]
        down = 1 - 2 * aw / (math.pi * B * B / S_W)
    else:
        # ASSUMED M1.05-1.2 band for a swept 4% wing: slope 5.0/rad, centre at 0.42 MAC
        aw, xw, down = 5.0, s["mac_c4"] + 0.17 * WING_MAC_M, 0.7
    parts = [(aw, xw)]
    st = c["stab"]
    ar_t = (2 * st["semi"]) ** 2 / st["area"]
    a_t = lift_slope(ar_t, 0.15, min(mach, 0.9)) if mach < 1 else 3.0
    d_t = 2 * body.radius(min(c["stab_x"], c["length"]))
    k = (1 + d_t / (d_t + 2 * st["semi"])) ** 2
    parts.append((a_t * k * down * 0.95 * st["area"] / S_W, c["stab_x"] - 0.004))
    parts.append((2 * body.area(0) / S_W, 0.0))  # captured stream turned at the lip
    n = 200
    for i in range(n):
        a, b = c["length"] * i / n, c["length"] * (i + 1) / n
        ds = body.area(b) - body.area(a)
        parts.append((2 * ds / S_W * (1 if ds > 0 else boat_tail), (a + b) / 2))
    cl = sum(p[0] for p in parts)
    return dict(cl_alpha=cl, np=sum(p[0] * p[1] for p in parts) / cl, wing_ac=xw)


def yaw_stability(c, cg, mach=0.3, boat_tail=0.5):
    """Cn_beta per rad on S b. One dorsal fin (no ventral: it would strike first
    on landing); aspect ratio uses the body as a reflection plane."""
    body, f = Body(c["knots"]), c["fin"]
    n = -2 * body.area(0) * cg
    m = 200
    for i in range(m):
        a, b = c["length"] * i / m, c["length"] * (i + 1) / m
        ds = body.area(b) - body.area(a)
        n += 2 * ds * (1 if ds > 0 else boat_tail) * ((a + b) / 2 - cg)
    ar = 2 * f["height"] ** 2 / f["area"]
    slope = lift_slope(ar, 0.4, min(mach, 0.9))
    d = 2 * body.radius(min(c["fin_x"], c["length"]))
    k = 1 + d / (d + 2 * f["height"])
    fin = slope * k * 0.95 * f["area"] * (c["fin_x"] - cg)
    return dict(cn_beta=(n + fin) / (S_W * B), body=n / (S_W * B), fin=fin / (S_W * B))


# --- Report -------------------------------------------------------------------
def evaluate(c):
    body, s, g = Body(c["knots"]), stations(c), cg_sweep(c)
    clear = fits(c, body)
    np_low, np_hi, np_ss = (neutral_point(c, m) for m in (0.15, 0.9, 1.1))
    # Mach 0.9 sets the worst case (doc 49 s6), so check both ends of the subsonic range
    np_worst = min((neutral_point(c, m, 1.0) for m in (0.15, 0.9)), key=lambda n: n["np"])
    sm = lambda np, cg: (np["np"] - cg) / WING_MAC_M
    aft = max(g["empty_cg"], g["full_cg"])
    vol = tank_volume(c, body)
    yaw = yaw_stability(c, aft, 0.15)
    mid = (g["empty_cg"] + g["full_cg"]) / 2
    lo, hi = mid - 0.020, mid + 0.020
    slope = max(abs(body.slope(c["length"] * i / 400)) for i in range(400) if c["length"] * i / 400 > s["engine_aft"] - 0.05)
    checks = {
        "engine, afterburner, duct, wing box and avionics envelopes clear": min(clear.values()) >= 0,
        "tank holds fuel at 0.81 kg/l with 8% spare": vol * 1000 >= c["fuel_kg"] / 0.81 * 1.08,
        "fuel burn moves CG less than the +/-20 mm band": lo <= min(g["empty_cg"], g["full_cg"]) and aft <= hi,
        "worst-case unweighed build tolerance inside +/-20 mm": lo <= g["min_cg"] and g["max_cg"] <= hi,
        "static margin >= 12% MAC, nominal, M0.15-1.1": min(sm(n, aft) for n in (np_low, np_hi, np_ss)) >= 0.12,
        "static margin >= 12% MAC, worst CG and inviscid boat-tail": sm(np_worst, g["max_cg"]) >= 0.12,
        "yaw stiffness Cn_beta >= 0.10/rad (ASSUMED target)": yaw["cn_beta"] >= 0.10,
        "boat-tail slope <= 10 deg": math.degrees(math.atan(slope)) <= 10,
        "intake not choked at sea-level static": inlet(c["lip_d"], 0.0, 0)["lip_mach"] is not None,
    }
    return dict(name=c["name"], stations=s, clearances_mm=clear, tank_l=vol * 1000, cg=g,
                np=dict(low=np_low, m09=np_hi, m11=np_ss, low_worst=np_worst),
                static_margin=dict(low=sm(np_low, aft), m09=sm(np_hi, aft), m11=sm(np_ss, aft),
                                   low_worst=sm(np_worst, g["max_cg"])),
                yaw=yaw, inlet_static=inlet(c["lip_d"], 0.0, 0), inlet_m1=inlet(c["lip_d"], 1.0, 3048),
                duct_loss=duct_loss(c), drag={m: drag(c, m) for m in (1.05, 1.10)},
                boat_tail_deg=math.degrees(math.atan(slope)), wetted_m2=_wetted(body, 0, c["length"]),
                rows=mass_rows(c), checks=checks)


def documented_layout():
    """The 18 s3 aircraft with the real engine length: why it cannot be assembled.

    Uses the continuous body law of 29, box 950-1150 mm (I-04), afterburner
    flange 1390 mm and exit 1800 mm, 18 s3.4 masses and the 01 fin area."""
    if __package__:
        from .fuselage_profile import KNOTS
        from .cg_candidates import BASE, cg
    else:
        from fuselage_profile import KNOTS
        from cg_candidates import BASE, cg
    law = [(x, max(r, 0.001)) for x, r in KNOTS]
    front = 1.390 - ENGINE["length"]
    c = candidate()
    c.update(knots=law, box_x=1.050, lip_d=0.002, stab_x=2.35, stab=dict(area=0.01543, semi=0.120),
             fin_x=2.30, fin=dict(area=0.0089, height=0.096))
    aft = cg(BASE, 0.0, 0.45)[2]
    np_ = neutral_point(c, 0.9)["np"]
    # engine kept behind the box: engine front at 1.160 m, afterburner follows it
    rows = dict(BASE)
    rows["engine"] = (ENGINE["mass"], 1.160 + ENGINE["length"] / 2)
    rows["afterburner"] = (BASE["afterburner"][0], 1.160 + ENGINE["length"] + 0.010 + 0.19)
    m, mom, x = cg(rows, 0.0, 0.45)
    return dict(engine_front=front, overlap_with_wing_box_mm=1000 * (1.150 - front),
                tailcone_behind_exit_mm=1000 * (2.60 - 1.80),
                waist_gap_mm=1000 * (0.086 - 0.001 - ENGINE["od"] / 2),
                static_margin_empty_m09=(np_ - aft) / WING_MAC_M,
                cn_beta_empty=yaw_stability(c, aft, 0.15)["cn_beta"],
                moved_engine_dry_cg=x, extra_nose_ballast_for_0995=m * (x - CG_MAX_18) / (CG_MAX_18 - 0.10))


CG_MAX_18 = 0.995  # 18 s6 G1: 0.975 +/- 0.020 m

CANDIDATES = {"integrated": candidate}


def station_rows(step_mm=25):
    c = candidate()
    body = Body(c["knots"])
    return [(x, round(1000 * body.radius(x / 1000), 2), round(1000 * duct_ro(c, x / 1000), 2)
             if x / 1000 <= stations(c)["engine_front"] - 0.015 else "")
            for x in range(0, int(round(c["length"] * 1000)) + 1, step_mm)]


def write_csv():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "body_stations.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["x_mm", "outer_radius_mm", "duct_outer_radius_mm"])
        w.writerows(station_rows())
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        print("wrote", write_csv().relative_to(ROOT))
    res = {k: evaluate(f()) for k, f in CANDIDATES.items()}
    if a.json:
        print(json.dumps(res, indent=2, default=str))
        return 0
    for r in res.values():
        g = r["cg"]
        print(f"\n=== Candidate {r['name']} ===")
        print("stations mm:", {k: round(v * 1000) for k, v in r["stations"].items() if v})
        for k, v in r["clearances_mm"].items():
            print(f"  {k:52s} {v:7.1f} mm")
        print(f"  tank {r['tank_l']:.2f} l at x={g['fuel_x']:.3f}; wetted {r['wetted_m2']:.3f} m2; boat-tail {r['boat_tail_deg']:.1f} deg")
        for k, v in r["rows"].items():
            print(f"    {k:28s}{v[0]:6.2f} kg @ {v[1]:.3f} m")
        print(f"  dry {g['dry_kg']:.2f} full {g['full_kg']:.2f} kg; CG empty {g['empty_cg']:.4f} full {g['full_cg']:.4f}; worst {g['min_cg']:.4f}..{g['max_cg']:.4f}")
        print("  static margin", {k: round(v, 3) for k, v in r["static_margin"].items()}, "NP", round(r["np"]["low"]["np"], 3))
        print("  yaw", {k: round(v, 3) for k, v in r["yaw"].items()})
        print("  inlet static", r["inlet_static"], "\n  inlet M1", r["inlet_m1"], "duct loss", round(r["duct_loss"], 4))
        for m, d in r["drag"].items():
            print(f"  drag M{m}:", {k: round(v, 1) for k, v in d.items()})
        for k, v in r["checks"].items():
            print(f"  {'PASS' if v else 'FAIL'}  {k}")
    print("\n=== Documented layout with the real engine ===")
    for k, v in documented_layout().items():
        print(f"  {k:32s} {v:9.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
