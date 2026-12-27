#!/usr/bin/env python3
"""Thrust minus drag and sortie fuel for the integrated airframe layout (41)
with the fixed-throat 110 mm afterburner candidate (46). Write-up: 47.

The shape is a snapshot of the airframe branch made by
proposals/propulsion/snapshot_layout.py, so this runs before both merge.
Stdlib only. Run: python3 tools/integrated_performance.py [--samples N]
"""
import argparse
import json
import math
import random
from dataclasses import dataclass, replace
from pathlib import Path

if __package__:
    from . import ab_candidate as ab, area_rule as ar, flight_performance as fp
else:
    import ab_candidate as ab
    import area_rule as ar
    import flight_performance as fp

SNAPSHOT = Path(__file__).resolve().parents[1] / "proposals/propulsion/layout_snapshot.json"
RHO_FUEL = .81          # kg/L, as 18 and 41
PIPE_LOSS = .01   # total pressure lost in the straight tailpipe (46 sec 5)
LIP = .24     # lip-slope allowance, x Sears-Haack: the same absolute amount as 44
CANCEL = .60  # share of the area-rule cancellation assumed real; range .2-.95 (47 sec 2)

# Pressure drag of the whole aircraft from the flow simulation in 49 (PR 8), N at
# 3048 m and zero lift: spill included, base excluded, slow-growth mesh. Hubs and
# housing were simulated at Mach 1.05 only; their 8 N saving is applied at 1.0 and
# 1.1 too. Mach 0.95 is the fast-growth mesh times the ratio of the two meshes at
# Mach 1.05, until its own fine run settles.
SIM = [(.95, 27.03 * 187.9 / 206.6), (1.0, 118. - 8.), (1.05, 187.9), (1.1, 242. - 8.)]
SIM_RANGE = (.88, 1.0, 1.25)      # multiplier: low, best, high. JUDGEMENT, 49 sec 4
SIM_REPLACES = ("body_wave", "wing_wave", "tail_wave", "interference", "spillage", "fairing_wave", "cancellation")


def simulated_pressure(M, q):
    """Newtons at dynamic pressure q, or None below the simulated range."""
    if M < SIM[0][0]:
        return None
    return fp.interp(M, SIM) * q / (.5 * 1.4 * fp.atmos(3048.)[1] * M * M)


def smooth_table(ys, step, length):
    """Cubic Hermite through equally spaced values (last cell may be short)."""
    xs = [min(i * step, length) for i in range(len(ys))]
    n = len(xs) - 1
    d = [(ys[min(i + 1, n)] - ys[max(i - 1, 0)]) / (xs[min(i + 1, n)] - xs[max(i - 1, 0)]) for i in range(n + 1)]

    def f(x):
        x = min(max(x, 0.0), length)
        i = min(int(x / step), n - 1)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return ((2*t**3 - 3*t*t + 1) * ys[i] + (t**3 - 2*t*t + t) * h * d[i]
                + (3*t*t - 2*t**3) * ys[i + 1] + (t**3 - t*t) * h * d[i + 1])
    return f


@dataclass(frozen=True)
class Layout:
    """One airframe case. Wave factors are multiples of its Sears-Haack body."""
    af: fp.Airframe
    alone: float          # body only
    fairings: float       # rod fairings, hubs, drogue housing, pads on their own
    together: float       # body, wing, tail and fairings as one cross-section
    fairing_wet: float    # m2
    drogue_base: float    # m2


def engine(e=None):
    """Engine with the tailpipe friction added to the burner's cold loss."""
    e = e or fp.Engine()
    return fp.Engine(e.spec, replace(e.c, ab_cold_loss=e.c.ab_cold_loss + PIPE_LOSS))


def load(case="layout", throat=.088, path=SNAPSHOT, modes=ar.N_MODES, points=ar.N_THETA):
    raw = json.loads(Path(path).read_text())
    c, step = raw["cases"][case], raw["step_m"]
    L, law = c["length"], smooth_table(c["radius_m"], step, c["length"])
    wing, fair = (smooth_table(c[k], step, L) for k in ("wing_tail_m2", "fairings_m2"))
    r_max = max(c["radius_m"])
    sh = ar.sears_haack(L, r_max)

    def wave(area):
        return ar.wave_drag_area(area, L, points, modes) / sh
    alone = wave(lambda x: math.pi * law(x)**2)
    af = fp.Airframe(length=L, radius=r_max, tail_radius=c["radius_m"][-1], nozzle_d=throat,
                     scoop_flow=.033, law=law, wave_shape=alone + LIP,
                     **{k: c[k] for k in ("wing_s", "wing_s_exposed", "wing_mac", "wing_span", "tail_s", "tail_mac", "mass", "inlet_d")})
    return Layout(af, alone, wave(fair), wave(lambda x: math.pi * law(x)**2 + wing(x) + fair(x)),
                  c["fairing_wet_m2"], c["drogue_base_m2"])


def lip_mach(e, lip_d, flow=1.0, alt=0.0, dT=0.0):
    """Mach number at the lip in static running, ahead of any lip loss."""
    s = e.core(.01, alt, dT)
    T, p, _, _ = fp.atmos(alt, dT)
    return fp.subsonic_mach(flow * s["mair"] * math.sqrt(fp.R * T) / (math.pi / 4 * lip_d**2 * p), 1.4)


def limited_lit(e, M, alt, T7, dT=0.0, throat=.088):
    """Lit state behind the fixed throat with fuel trimmed so turbine
    temperature stays at or below its normal full-rpm value."""
    A = math.pi / 4 * throat ** 2
    bore = ab.G.bore / 1e3
    w = e.wet(M, alt, T7, bore, dT=dT)
    if w["A8"] <= A:
        r = ab.match(e, M, alt, T7, throat * 1e3, dT=dT)
        return dict(net=r["net"], mair=r["mair"], fuel=r["fuel"] + r["ab_fuel"], T7=T7, limited=False)
    lo, hi = w["T5"] + 5, T7
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if e.wet(M, alt, mid, bore, dT=dT)["A8"] < A else (lo, mid)
    w = e.wet(M, alt, lo, bore, dT=dT)
    return dict(net=w["net"], mair=w["mair"], fuel=w["fuel"] + w["ab_fuel"], T7=lo, limited=True)


def drag(M, alt, lay, d, mdot, dT=0.0, cancel=CANCEL, sim=None):
    """44's drag sum plus fairings, with the wave part blended between two
    limits: cancel 0 adds the wave drag of body, wing, tail, fairings and
    junctions; cancel 1 is the area rule on their combined cross-section.
    sim, if given, multiplies the simulated pressure drag, which then replaces
    all of those terms and the spill from Mach 0.95 up."""
    af = lay.af
    D = fp.drag(M, alt, af, d, mdot, dT)
    T, _, rho, a = fp.atmos(alt, dT)
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)
    unit = D["body_wave"] / af.wave_shape
    D["fairing_friction"] = D["q"] * lay.fairing_wet * d.cf_factor * fp.cf_turbulent(rho * M * a / mu, M)
    D["fairing_wave"] = unit * lay.fairings
    D["drogue_base"] = D["q"] * d.base_cp * lay.drogue_base
    parts = ("body_wave", "wing_wave", "tail_wave", "interference", "fairing_wave")
    D["cancellation"] = cancel * (unit * (lay.together + LIP) - sum(D[k] for k in parts))
    D["total"] += sum(D[k] for k in ("fairing_friction", "fairing_wave", "drogue_base", "cancellation"))
    p = None if sim is None else simulated_pressure(M, D["q"])
    if p is not None:
        D["total"] += sim * p - sum(D.pop(k) for k in SIM_REPLACES)
        D["simulated_pressure"] = sim * p
    return D


def excess(e, lay, d, M, alt=3048., T7=1700., dT=0.0, cancel=CANCEL, sim=None):
    t = limited_lit(e, M, alt, T7, dT, lay.af.nozzle_d)
    D = drag(M, alt, lay, d, t["mair"], dT, cancel, sim)
    return t["net"] - D["total"], t, D


def monte_carlo(lay, n, T7=1700., dT=0.0, seed=1, gate=(.95, 1.0, 1.02, 1.05), cancel=None, sim=False):
    rng, X, T, D = random.Random(seed), [], [], []
    for _ in range(n):
        e, d, dT7 = fp.sample(rng, fp.P550)
        e = engine(e)
        c = rng.triangular(.2, .95, CANCEL)
        c = c if cancel is None else cancel
        k = rng.triangular(SIM_RANGE[0], SIM_RANGE[2], SIM_RANGE[1]) if sim else None
        r = [excess(e, lay, d, M, T7=T7 + dT7, dT=dT, cancel=c, sim=k) for M in gate]
        X.append(min(x[0] for x in r)); T.append(r[-1][1]["net"]); D.append(r[-1][2]["total"])
    q = lambda v: [fp.pct(v, p) for p in (.1, .5, .9)]
    return dict(p=sum(x > 0 for x in X) / n, excess=q(X), thrust=q(T), drag=q(D))


def sortie(e, lay, d=fp.DragParams(), T7=1700., light=.60, hold_s=7., field=1500., dash=3048.,
           dT=0.0, mu=.03, cl_to=.9, flow_limit=1.05, dt=.1, cancel=CANCEL, sim=None):
    """Fixed-throat sortie from start-up to one go-around. Phase times other
    than climb, acceleration and take-off are planning assumptions (44)."""
    af = lay.af
    idle, rows, tot = .18 * e.fuel0, [], 0.0

    def add(name, t, f, **k):
        nonlocal tot
        tot += f
        rows.append(dict(phase=name, time=t, fuel=f, total=tot, **k))

    def unlit(M, h):
        r = ab.match(e, max(M, .01), h, None, af.nozzle_d * 1e3, flow_limit=flow_limit, dT=dT)
        return r, drag(max(M, .1), h, lay, d, r["mair"], dT, cancel, sim)["total"]
    add("start, taxi, checks", 45, 45 * idle)
    _, _, rho, a = fp.atmos(field, dT)
    W = af.mass * 9.81
    vlo = 1.1 * math.sqrt(2 * W / (rho * af.wing_s * cl_to))
    r = ab.match(e, .01, field, None, af.nozzle_d * 1e3, flow_limit=flow_limit, dT=dT)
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
            ex, s, _ = excess(e, lay, d, M, dash, T7, dT, cancel, sim); burn = s["fuel"]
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
    e, lay, d = engine(), load(), fp.DragParams()
    af = lay.af
    print("INTEGRATED LAYOUT 41 + FIXED-THROAT AFTERBURNER 46 - estimates (47)")
    print(f"  start mass {af.mass} kg, body wetted {fp.body_wetted_area(af):.2f} m2; wave factor x Sears-Haack: "
          f"body alone {lay.alone:.2f}, everything {lay.together:.2f}, plus lip {LIP}")
    print("  thrust, then drag and spare by share of area-rule cancellation")
    print("  Mach  thrust    none         60%          full")
    for M in (.6, .8, .9, .95, 1.0, 1.02, 1.05, 1.1):
        row = [excess(e, lay, d, M, cancel=c) for c in (0, CANCEL, 1)]
        t = row[0][1]
        print(f"  {M:.2f} {t['net']:6.0f}  " + "  ".join(f"{D['total']:5.0f} {x:+5.0f}" for x, _, D in row)
              + (f"   fuel trimmed, T7 {t['T7']:.0f} K" if t["limited"] else ""))
    x0, t0, D = excess(e, lay, d, 1.05)
    print("  M1.05 drag: " + ", ".join(f"{k} {v:.0f}" for k, v in D.items() if k not in ("q", "total")))
    need = x0 - excess(e, lay, d, 1.05, cancel=0)[0]
    print(f"  thrust equals drag at M1.05 with cancellation {CANCEL - x0 / (need / CANCEL):.2f}")
    for lab, T7, dT, c in (("1700 K", 1700, 0, None), ("1600 K", 1600, 0, None), ("1500 K", 1500, 0, None),
                           ("1700 K, 15 K warm", 1700, 15, None), ("1700 K, 15 K cold", 1700, -15, None),
                           ("1700 K, none", 1700, 0, 0.), ("1700 K, full", 1700, 0, 1.)):
        m = monte_carlo(lay, n, T7, dT, cancel=c)
        print(f"  {lab:<18} share closing {m['p']:.2f}, worst spare P10/50/90 " + "/".join(f"{x:+.0f}" for x in m["excess"])
              + ", thrust P50 {:.0f}, drag P50 {:.0f}".format(m["thrust"][1], m["drag"][1]))
    print("  WITH THE SIMULATED PRESSURE DRAG OF 49, the figures to use:")
    hot = load(throat=.090)
    for M in (.95, 1.0, 1.05, 1.1):
        x, t, D = excess(e, lay, d, M, sim=1.)
        lo, hi = (excess(e, lay, d, M, sim=k)[2]["total"] for k in (SIM_RANGE[0], SIM_RANGE[2]))
        print(f"  {M:.2f} thrust {t['net']:.0f}, drag {D['total']:.0f} ({lo:.0f} to {hi:.0f} from the pressure part alone), spare {x:+.0f}")
    for v, T7 in ((lay, 1700), (lay, 1600), (lay, 1500), (hot, 1800)):
        for dT in (0, 15, -15):
            m = monte_carlo(v, n, T7, dT, sim=True)
            x = excess(e, v, d, 1.05, T7=T7, dT=dT, sim=1.)[0]
            print(f"  {T7} K, {dT:+d} K air: spare {x:+.0f}, share closing {m['p']:.2f}, worst spare P10/50/90 "
                  + "/".join(f"{y:+.0f}" for y in m["excess"]) + f", drag P50 {m['drag'][1]:.0f}")
    for v, T7 in ((lay, 1700.), (hot, 1800.)):
        rows = sortie(e, v, T7=T7, sim=1.)
        print(f"  sortie at {T7:.0f} K: {rows[-1]['total']:.2f} kg, dash {rows[4]['distance']:.0f} m, lit {rows[4]['lit']:.0f} s")
    print("  Airframe trades, each re-optimised (M1.05 spare; median worst-point spare; share closing; sortie):")
    for name in ("search_base", "wing_018", "closure_250"):
        v = load(name)
        q, r = monte_carlo(v, n), sortie(e, v)
        print(f"    {name:<12} {excess(e, v, d, 1.05)[0]:+.0f} N, {q['excess'][1]:+.0f} N, {q['p']:.2f}, run {r[1]['distance']:.0f} m, "
              f"lift-off {r[1]['speed']:.0f} m/s, fuel {r[-1]['total']:.2f} kg, start {v.af.mass} kg")
    print("  Hotter burner behind a 90 mm throat, 1800 K:")
    v = load(throat=.090)
    for lab, dT in (("standard day", 0), ("15 K warm", 15), ("15 K cold", -15)):
        x, t, _ = excess(e, v, d, 1.05, T7=1800, dT=dT)
        q, r = monte_carlo(v, n, 1800, dT), sortie(e, v, T7=1800, dT=dT)
        print(f"    {lab:<13} thrust {t['net']:.0f}, spare {x:+.0f} N, worst P10/50/90 " + "/".join(f"{y:+.0f}" for y in q["excess"])
              + f", closing {q['p']:.2f}, run {r[1]['distance']:.0f} m, fuel {r[-1]['total']:.2f} kg")
    for lip in (.076, .078, .080, .082, .084):
        w = replace(lay, af=replace(af, inlet_d=lip))
        print(f"  lip {1e3*lip:.0f} mm: spare at M1.05 {excess(e, w, d, 1.05)[0]:+.0f} N, lip Mach static {lip_mach(e, lip):.2f}, "
              f"with 5% more air {lip_mach(e, lip, 1.05):.2f}")
    for fl in (1.0, 1.05, 1.15):
        for li in (.5, .6):
            r = sortie(e, lay, flow_limit=fl, light=li)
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
