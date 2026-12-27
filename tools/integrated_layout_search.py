"""Shape and sizing search behind tools/integrated_layout.py (doc 41 tables).

For given length, closure length and tail area it finds the body with least
wave plus friction drag that still clears every packaged item, then sizes tank,
ballast (12% static margin plus 3% reserve) and dorsal fin. Body area is a
spline that is linear in its knot values, so the shape step is a small
quadratic programme. Needs numpy and scipy (AGENTS s5 env plus scipy); not run
in CI. The chosen, rounded result lives in integrated_layout.candidate().

    python3 tools/integrated_layout_search.py
"""
import math

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import nnls

if __package__:
    from . import integrated_layout as il
else:
    import integrated_layout as il

N, H = 300, 50
TH = np.linspace(0, math.pi, N + 1)
TM = (TH[1:] + TH[:-1]) / 2
K = np.arange(1, H + 1)


def min_radius(c, x):
    """Smallest outer radius that clears everything packaged at station x."""
    s, skin = il.stations(c), c["skin"]
    r = il.duct_ro(c, x) + skin + 0.002 if x < s["engine_front"] else 0.05
    if abs(x - c["avionics_x"]) <= 0.13:
        r = max(r, il.duct_ro(c, 1.0) + skin + 0.038)
    if abs(x - c["autopilot_x"]) <= 0.05:
        a = il.AUTOPILOT
        r = max(r, math.hypot(a["width"] / 2, il.duct_ro(c, 1.0) + a["pad"] + a["height"]) + skin + 0.0004)
    if s["tank_front"] - 0.03 <= x <= s["engine_front"]:
        r = max(r, 0.0905)
    if s["engine_front"] - 0.03 <= x <= s["engine_aft"] + 0.03:
        r = max(r, il.ENGINE["od"] / 2 + c["engine_gap"] + skin + 0.0004)
    if s["ab_front"] - 0.02 <= x <= c["length"] - il.AB["cone"] + 0.02:
        r = max(r, il.AB["clear_od"] / 2 + skin + 0.0004)
    hx = il.hinge_x(c)
    if s["ab_front"] + 0.02 <= x <= hx - il.HUB["half_len"]:  # control rods
        r = max(r, il.AB["clear_od"] / 2 + il.SPINE["ring"] + skin + 0.0004)
    if abs(x - hx) <= 0.03:
        r = max(r, il.ab_radius(c, hx - 0.015) + il.HUB["sunk"] + 0.001 + skin + 0.0004)
    return r


def best_body(c):
    s, L = il.stations(c), c["length"]
    xs = np.linspace(0, L, 105)
    grid = L / 2 * (1 - np.cos(TH))
    lo = np.array([min_radius(c, x) for x in xs])
    lo[0], lo[-1] = c["lip_d"] / 2 + 0.0008, il.AB["exit_od"] / 2 + 0.0052
    lo = math.pi * lo ** 2
    ext = np.array([il.appendage_area(c, x) for x in grid])
    a = 2 / math.pi * np.sin(np.outer(K, TM)) / (L / 2 * np.sin(TM)) @ np.diff(np.eye(N + 1), axis=0)
    a = np.sqrt(math.pi / 4 * K)[:, None] * a
    xe, xa, bo = s["engine_front"], s["engine_aft"], L - il.AB["cone"]
    kx = [0, .12, .24] + [f * xe for f in (.32, .456, .6, .736)] + [
        xe - .14, xe + .03, (xe + xa) / 2, xa + .02, xa + .2, xa + .38, (xa + .38 + bo) / 2, bo - .03,
        bo + .32 * (L - bo), bo + .68 * (L - bo), L]
    kx = np.unique(np.round(kx, 3))
    spline = CubicSpline(kx, np.eye(len(kx)), bc_type="natural")
    q, r0, pl = a @ spline(np.clip(grid, 0, L)), a @ ext, spline(xs)
    fr = 0.0027 / 0.085 * L / len(xs) * pl.sum(0)  # friction, linearised at 85 mm

    # Part of the wing and tail wave drag does not cancel, so the body must also be
    # good alone. Convex problem: min z'Mz + g'z, ends fixed, clearances linear.
    k = il.CANCEL
    m, g = q.T @ q, 2 * k * q.T @ r0 + fr
    ends, mid = [0, len(kx) - 1], np.arange(1, len(kx) - 1)
    z_end = np.array([lo[0], lo[-1]])
    mm = m[np.ix_(mid, mid)]
    gg = g[mid] + 2 * m[np.ix_(mid, ends)] @ z_end
    con, rhs = pl[1:-1][:, mid], lo[1:-1] - pl[1:-1][:, ends] @ z_end
    # Lawson-Hanson least-distance form, solved exactly by non-negative least squares
    root = np.linalg.cholesky(2 * mm).T
    back = np.linalg.inv(root)
    centre = -back @ (back.T @ gg)
    e, h = con @ back, rhs - con @ centre
    scale = np.abs(h).max()
    a_ld = np.vstack([e.T, h / scale])
    f = np.zeros(len(a_ld))
    f[-1] = 1.0
    u, _ = nnls(a_ld, f, maxiter=5000)
    res = a_ld @ u - f
    if abs(res[-1]) < 1e-12:
        raise RuntimeError("no feasible body")
    z = np.empty(len(kx))
    z[ends], z[mid] = z_end, back @ (-res[:-1] / res[-1] * scale) + centre
    if (pl[1:-1] @ z - lo[1:-1]).min() < -1e-5 or z.min() <= 0:
        raise RuntimeError("no feasible body")
    return [(float(x), float(math.sqrt(v / math.pi))) for x, v in zip(kx, z)]


def bisect(lo, hi, too_small, n=14):
    for _ in range(n):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if too_small(mid) else (lo, mid)
    return hi


def margin(c):
    g = il.cg_sweep(c)
    aft = max(g["empty_cg"], g["full_cg"])
    return min((il.neutral_point(c, m)["np"] - aft) / il.WING_MAC_M for m in (.15, .9, 1.1)), aft


WING_KEYS = ("WING_ROOT_CHORD_M", "WING_TIP_CHORD_M", "WING_MAC_M", "Y_MAC", "MAC_LE_OFFSET", "B")


def touchdown(start_kg, area, clmax=1.0):
    """1.15 x stall at 1500 m with 0.4 kg of fuel left; clmax is ASSUMED."""
    m = start_kg - il.candidate()["fuel_kg"] + 0.4
    return 1.15 * math.sqrt(2 * m * 9.81 / (il.isa_density(1500) * area * clmax))


def size(length=2.60, closure=0.300, stab=0.038, hot_kg=None, wing=0.14, gear_kg=0.0, fin_back=0.45,
         engine_kg=None):
    """wing scales the 18 s3.2 planform at constant shape; wing mass goes with area."""
    keep, engine, saved = dict(il.AB), il.ENGINE["mass"], {k: getattr(il, k) for k in WING_KEYS + ("S_W",)}
    try:
        il.S_W = wing
        for k in WING_KEYS:
            setattr(il, k, saved[k] * math.sqrt(wing / saved["S_W"]))
        il.AB.update(length=0.675 + closure, cone=closure)
        if hot_kg is not None:
            il.AB["hot_kg"] = hot_kg
        il.ENGINE["mass"] = engine_kg or engine
        c = il.candidate()
        if gear_kg:
            c["tank_sector"] = 0.55  # the wheels need the space under the duct
        c.update(length=length, gear_kg=gear_kg, stab=dict(area=stab, semi=0.12 * math.sqrt(stab / 0.01543)),
                 stab_x=length - .17, fin_x=length - fin_back)
        c["box_x"] = il.stations(c)["engine_front"] - .011 - c["box_w"] / 2
        for _ in range(3):
            c["knots"] = best_body(c)

            def tank(v):
                c["tank_len"] = v
                return il.tank_volume(c, il.Body(c["knots"])) * 1000 < c["fuel_kg"] / .81 * 1.08

            def ballast(v):
                c["ballast_kg"] = v
                return margin(c)[0] < 0.15

            def fin(v):
                c["fin"] = dict(area=v, height=math.sqrt(1.03 * v))
                return il.yaw_stability(c, margin(c)[1], .15)["cn_beta"] < 0.12

            tank(bisect(.1, .8, tank)); ballast(bisect(0, 6, ballast)); fin(bisect(.005, .09, fin))
        g, d = il.cg_sweep(c), il.drag(c, 1.05)
        return dict(c=c, drag=d["total"], wave=d["wave"], start=g["full_kg"], ballast=c["ballast_kg"],
                    cg=margin(c)[1], fin=c["fin"]["area"], fuel_shift=g["excursion_mm"], touchdown=touchdown(g["full_kg"], wing),
                    clear=min(il.fits(c, il.Body(c["knots"])).values()))
    finally:
        il.AB.clear()
        il.AB.update(keep)
        il.ENGINE["mass"] = engine
        for k, v in saved.items():
            setattr(il, k, v)


def show(label, **kw):
    try:
        r = size(**kw)
    except RuntimeError as e:
        print(f"{label:34s} {e}")
        return
    print(f"{label:34s} drag {r['drag']:4.0f} N (wave {r['wave']:3.0f})  start {r['start']:5.2f} kg  ballast {r['ballast']:4.2f}"
          f"  aft CG {r['cg']:.3f}  fin {r['fin']:.3f} m2  fuel shift {r['fuel_shift']:.0f} mm  min clearance {r['clear']:.1f} mm  touchdown {r['touchdown']:.0f} m/s", flush=True)


def main():
    print("M1.05, 3048 m, screening drag. Baseline case: 2.60 m, 300 mm closure, 0.038 m2 tail.")
    for v in (.155, .20, .25, .30, .35):
        show(f"closure {1000 * v:.0f} mm", closure=v)
    for v in (2.3, 2.5, 2.6, 2.7, 2.8, 3.0):
        show(f"length {v:.2f} m", length=v)
    for v in (.025, .038, .045, .055):
        show(f"stabilator {v:.4f} m2", stab=v)
    for v in (1.5, 2.0, 2.5):
        show(f"afterburner hot section {v:.1f} kg", hot_kg=v)
    for v in (.14, .16, .18, .20):
        show(f"wing area {v:.2f} m2", wing=v)
    show("fallback with wheels", gear_kg=1.10)
    show("P550-PRO-GH engine, 4.90 kg", engine_kg=4.90)


if __name__ == "__main__":
    main()
