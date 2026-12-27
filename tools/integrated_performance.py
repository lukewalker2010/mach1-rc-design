#!/usr/bin/env python3
"""Thrust minus drag and sortie fuel for the integrated airframe layout (39)
with the fixed-throat 110 mm afterburner candidate (46). Write-up: 47.

The body table is a snapshot of proposals/geometry/integrated_layout/
body_stations.csv from the airframe branch, so this runs before both merge.
Stdlib only. Run: python3 tools/integrated_performance.py [--samples N]
"""
import argparse
import csv
import math
import random
from dataclasses import replace
from pathlib import Path

if __package__:
    from . import ab_candidate as ab, area_rule as ar, flight_performance as fp
else:
    import ab_candidate as ab
    import area_rule as ar
    import flight_performance as fp

TABLE = Path(__file__).resolve().parents[1] / "proposals/propulsion/integrated_body_stations.csv"
WING_X = 1.090
RHO_FUEL = .81          # kg/L, as 18 and 39


def load_law(path=TABLE):
    """Monotone-smooth radius law: Catmull-Rom through the station table."""
    with open(path) as f:
        rows = [(float(r["x_mm"]) / 1e3, float(r["outer_radius_mm"]) / 1e3) for r in csv.DictReader(f)]
    xs, rs = zip(*rows)

    def r(x):
        x = min(max(x, xs[0]), xs[-1])
        lo, hi = 0, len(xs) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if xs[m] <= x else (lo, m)
        h = xs[hi] - xs[lo]
        t = (x - xs[lo]) / h
        d0 = (rs[hi] - rs[max(lo - 1, 0)]) / (xs[hi] - xs[max(lo - 1, 0)])
        k = min(hi + 1, len(xs) - 1)
        d1 = (rs[k] - rs[lo]) / (xs[k] - xs[lo])
        return ((2*t**3 - 3*t*t + 1) * rs[lo] + (t**3 - 2*t*t + t) * h * d0
                + (3*t*t - 2*t**3) * rs[hi] + (t**3 - t*t) * h * d1)
    return r, xs[-1], max(rs), rs[-1]


LAW, LENGTH, R_MAX, R_TAIL = load_law()
SHAPE = ar.body_factor(LAW, LENGTH, R_MAX)
LIP = .24     # lip-slope allowance, x Sears-Haack: the same absolute amount as 44
CANCEL = .60  # share of the area-rule cancellation assumed real; range .2-.95 (47 sec 2)


def tail_section_area(x, tc=.05):
    """Cross-section of the exposed stabilator (0.038 m2) and dorsal fin
    (0.025 m2), biconvex, swept 45 deg. Panel shapes are read off layout 39."""
    total = 0.0
    for n, xle, span, c0, c1 in ((2, 2.30, .170, .150, .075), (1, 2.27, .190, .170, .090)):
        dy = span / 40
        for i in range(40):
            y = (i + .5) * dy
            c = c0 + (c1 - c0) * y / span
            u = (x - xle - y) / c
            if 0 < u < 1:
                total += n * 4 * tc * c * u * (1 - u) * dy
    return total


def total_factor(law=LAW, tc=.04, tail_tc=.05):
    """Area-rule wave drag of body, wing and tail together, x Sears-Haack."""
    return ar.wave_drag_area(lambda x: math.pi * law(x)**2 + ar.wing_section_area(x, WING_X, tc=tc)
                             + tail_section_area(x, tail_tc), LENGTH) / ar.sears_haack(LENGTH, R_MAX)


TOGETHER = total_factor()


def airframe(mass=21.1, **kw):
    """Layout 39 with the area-rule factor of the bare body plus the lip."""
    a = dict(length=LENGTH, radius=R_MAX, tail_radius=R_TAIL, nozzle_d=.088, inlet_d=.082,
             tail_s=.063, tail_mac=.13, scoop_flow=.033, mass=mass, law=LAW, wave_shape=SHAPE + LIP)
    a.update(kw)
    return fp.Airframe(**a)


def limited_lit(e, M, alt, T7, dT=0.0):
    """Lit state behind the fixed throat with fuel trimmed so turbine
    temperature stays at or below its normal full-rpm value."""
    A = math.pi / 4 * (ab.G.throat_d / 1e3) ** 2
    bore = ab.G.bore / 1e3
    w = e.wet(M, alt, T7, bore, dT=dT)
    if w["A8"] <= A:
        r = ab.match(e, M, alt, T7, dT=dT)
        return dict(net=r["net"], mair=r["mair"], fuel=r["fuel"] + r["ab_fuel"], T7=T7, limited=False)
    lo, hi = w["T5"] + 5, T7
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if e.wet(M, alt, mid, bore, dT=dT)["A8"] < A else (lo, mid)
    w = e.wet(M, alt, lo, bore, dT=dT)
    return dict(net=w["net"], mair=w["mair"], fuel=w["fuel"] + w["ab_fuel"], T7=lo, limited=True)


def drag(M, alt, af, d, mdot, dT=0.0, cancel=CANCEL, together=TOGETHER):
    """44's drag sum with the wave part blended between two limits:
    cancel 0 adds the wave drag of body, wing, tail and junctions; cancel 1
    is the area rule on their combined cross-section, where bumps cancel."""
    D = fp.drag(M, alt, af, d, mdot, dT)
    combined = D["body_wave"] * (together + LIP) / af.wave_shape
    parts = ("body_wave", "wing_wave", "tail_wave", "interference")
    change = cancel * (combined - sum(D[k] for k in parts))
    D["cancellation"] = change
    D["total"] += change
    return D


def excess(e, af, d, M, alt=3048., T7=1700., dT=0.0, cancel=CANCEL):
    t = limited_lit(e, M, alt, T7, dT)
    D = drag(M, alt, af, d, t["mair"], dT, cancel)
    return t["net"] - D["total"], t, D


def monte_carlo(af, n, T7=1700., dT=0.0, seed=1, gate=(.95, 1.0, 1.02, 1.05), cancel=None):
    rng, X, T, D = random.Random(seed), [], [], []
    for _ in range(n):
        e, d, dT7 = fp.sample(rng, fp.P550)
        c = rng.triangular(.2, .95, CANCEL)
        c = c if cancel is None else cancel
        r = [excess(e, af, d, M, T7=T7 + dT7, dT=dT, cancel=c) for M in gate]
        X.append(min(x[0] for x in r)); T.append(r[-1][1]["net"]); D.append(r[-1][2]["total"])
    q = lambda v: [fp.pct(v, p) for p in (.1, .5, .9)]
    return dict(p=sum(x > 0 for x in X) / n, excess=q(X), thrust=q(T), drag=q(D))


def sortie(e, af, d=fp.DragParams(), T7=1700., light=.60, hold_s=7., field=1500., dash=3048.,
           dT=0.0, mu=.03, cl_to=.9, flow_limit=1.05, dt=.1, cancel=CANCEL):
    """Fixed-throat sortie from start-up to one go-around. Phase times other
    than climb, acceleration and take-off are planning assumptions (44)."""
    idle, rows, tot = .18 * e.fuel0, [], 0.0

    def add(name, t, f, **k):
        nonlocal tot
        tot += f
        rows.append(dict(phase=name, time=t, fuel=f, total=tot, **k))

    def unlit(M, h):
        r = ab.match(e, max(M, .01), h, None, flow_limit=flow_limit, dT=dT)
        return r, drag(max(M, .1), h, af, d, r["mair"], dT, cancel)["total"]
    add("start, taxi, checks", 45, 45 * idle)
    _, _, rho, a = fp.atmos(field, dT)
    W = af.mass * 9.81
    vlo = 1.1 * math.sqrt(2 * W / (rho * af.wing_s * cl_to))
    r = ab.match(e, .01, field, None, flow_limit=flow_limit, dT=dT)
    v = x = t = f = 0.0
    while v < vlo:
        # thrust at rolling speed interpolated static to lift-off; CD0 S from M0.3
        T = r["net"] * (1 - .25 * v / vlo)
        D = .5 * rho * v * v * .010
        v += (T - D - mu * W) / af.mass * dt
        x += v * dt; t += dt; f += r["fuel"] * dt
    add("take-off run", t, f, distance=x, speed=vlo)
    h, t, f, tc = field, 0.0, 0.0, .5
    while h < dash:
        r, D = unlit(.5, h)
        roc = min((r["net"] - D) / W, .5) * .5 * a
        if roc <= 0:
            raise ValueError("cannot climb")
        h += roc * tc; t += tc; f += r["fuel"] * tc
    add("climb M0.5, unlit", t, f)

    def loiter(name, M, secs, alt):
        r, D = unlit(M, alt)
        idl = idle * fp.atmos(alt)[1] / fp.P0
        share = min(1, 1.15 * D / r["net"])
        add(name, secs, secs * (idl + (r["fuel"] - idl) * share), throttle=share)
    loiter("position and turn M0.5", .5, 40, dash)
    M, t, f, held, x, lit_t = .5, 0.0, 0.0, 0.0, 0.0, 0.0
    a = fp.atmos(dash, dT)[3]
    m = af.mass - tot
    while held < hold_s:
        lit = M >= light
        if lit:
            ex, s, _ = excess(e, af, d, M, dash, T7, dT, cancel); burn = s["fuel"]
        else:
            r, D = unlit(M, dash); ex, burn = r["net"] - D, r["fuel"]
        if M < 1.05:
            if ex < 5 or t > 90:
                add(f"dash stalls at M{M:.2f}", t, f, ok=False)
                return rows
            M += ex / m / a * dt
        else:
            held += dt
        t += dt; x += M * a * dt; f += burn * dt; lit_t += dt * lit
    add(f"accelerate, hold M1.05 {hold_s:.0f} s", t, f, distance=x, lit=lit_t)
    loiter("decelerate, return M0.5", .5, 45, dash)
    loiter("circuit and approach M0.25", .25, 60, field)
    loiter("reserve: one go-around M0.3", .3, 60, field)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=600)
    n = ap.parse_args(argv).samples
    e, af, d = fp.Engine(), airframe(), fp.DragParams()
    print("INTEGRATED LAYOUT 39 + FIXED-THROAT AFTERBURNER 46 - estimates (47)")
    print(f"  body wetted {fp.body_wetted_area(af):.2f} m2; wave factor x Sears-Haack: body alone {SHAPE:.2f}, with wing and tail {TOGETHER:.2f}, plus lip {LIP}")
    print("  thrust, then drag and spare by share of area-rule cancellation")
    print("  Mach  thrust    none         60%          full")
    for M in (.6, .8, .9, .95, 1.0, 1.02, 1.05, 1.1):
        row = [excess(e, af, d, M, cancel=c) for c in (0, CANCEL, 1)]
        t = row[0][1]
        print(f"  {M:.2f} {t['net']:6.0f}  " + "  ".join(f"{D['total']:5.0f} {x:+5.0f}" for x, _, D in row)
              + (f"   fuel trimmed, T7 {t['T7']:.0f} K" if t["limited"] else ""))
    x0, t0, D = excess(e, af, d, 1.05)
    print("  M1.05 drag: " + ", ".join(f"{k} {v:.0f}" for k, v in D.items() if k not in ("q", "total")))
    need = x0 - excess(e, af, d, 1.05, cancel=0)[0]
    print(f"  thrust equals drag at M1.05 with cancellation {CANCEL - x0 / (need / CANCEL):.2f}")
    for lab, T7, dT, c in (("1700 K", 1700, 0, None), ("1600 K", 1600, 0, None), ("1500 K", 1500, 0, None),
                           ("1700 K, 15 K warm", 1700, 15, None), ("1700 K, 15 K cold", 1700, -15, None),
                           ("1700 K, none", 1700, 0, 0.), ("1700 K, full", 1700, 0, 1.)):
        m = monte_carlo(af, n, T7, dT, cancel=c)
        print(f"  {lab:<18} share closing {m['p']:.2f}, worst spare P10/50/90 " + "/".join(f"{x:+.0f}" for x in m["excess"])
              + ", thrust P50 {:.0f}, drag P50 {:.0f}".format(m["thrust"][1], m["drag"][1]))
    print("  Levers at M1.05 (change in drag):")
    ref, md = D["total"], t0["mair"]
    thin = replace(af, wing_tc=.03, tail_tc=.03)
    print(f"    3% thick wing and tail  {drag(1.05, 3048, thin, d, md, together=total_factor(tc=.03, tail_tc=.03))['total'] - ref:+.0f} N")
    print(f"    78 mm lip               {drag(1.05, 3048, replace(af, inlet_d=.078), d, md)['total'] - ref:+.0f} N")
    for fl in (1.0, 1.05, 1.15):
        for li in (.5, .6):
            r = sortie(e, af, flow_limit=fl, light=li)
            if fl == 1.05 and li == .6:
                for q in r:
                    print(f"    {q['phase']:<34} {q['time']:5.1f} s {q['fuel']:.3f} kg cum {q['total']:.3f}"
                          + (f"  {q['distance']:.0f} m" if "distance" in q else "") + (f"  lit {q['lit']:.0f} s" if "lit" in q else "")
                          + (f"  lift-off {q['speed']:.0f} m/s" if "speed" in q else "") + (f"  throttle share {q['throttle']:.2f}" if "throttle" in q else ""))
            ok = all(q.get("ok", True) for q in r)
            print(f"  sortie, flow cap {fl:.2f}, light M{li:.1f}: " + (f"{r[-1]['total']:.2f} kg = {r[-1]['total']/RHO_FUEL:.2f} L incl. go-around, {r[-2]['total']:.2f} kg without" if ok else r[-1]["phase"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
