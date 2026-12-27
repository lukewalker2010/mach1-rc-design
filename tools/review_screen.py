#!/usr/bin/env python3
"""Independent first-order screens behind doc 39 (prize-rules design review).

Run: python3 tools/review_screen.py

Covers: turbojet flight thrust with the nozzle pressure term, flow capacity of
the exhaust bores, thermal choking in the afterburner duct, intake pre-entry
drag, slender-body yaw balance, and a level-acceleration energy check.
These are hand-calculation models, not an engine deck, CFD or test evidence.
"""
import contextlib
import importlib.util
import io
import math
from pathlib import Path

R = 287.0
GA, GG = 1.4, 1.333          # air, exhaust gas
CPA, CPG = 1005.0, 1150.0
P0, T0 = 101325.0, 288.15
G0 = 9.81
ROOT = Path(__file__).resolve().parent.parent

# JetCat P550-PRO: thrust, air flow, fuel limit from the datasheet V1.1;
# pressure ratio 3.8 and exhaust 2129 km/h from the JetCat PRO 2024 catalogue.
F_SLS, M_SLS, PR_SLS = 550.0, 0.93, 3.8
FUEL_SLS = 550 * 0.144 / 3600  # kg/s


def isa(h):
    t = T0 - 0.0065 * h
    p = P0 * (t / T0) ** 5.2561
    return t, p


def flow_factor(g):
    """Choked mass flow = P A flow_factor / sqrt(T)."""
    return math.sqrt(g / R) * (2 / (g + 1)) ** ((g + 1) / (2 * (g - 1)))


def area_ratio(mach, g):
    return (1 / mach) * ((2 / (g + 1)) * (1 + (g - 1) / 2 * mach ** 2)) ** (
        (g + 1) / (2 * (g - 1)))


def subsonic_mach(ratio, g):
    if ratio < 1:
        raise ValueError("duct is smaller than the sonic area")
    lo, hi = 1e-4, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if area_ratio(mid, g) > ratio else (lo, mid)
    return lo


def nozzle(mdot, tt, pt, pa, cv=0.98):
    """Convergent nozzle: gross thrust, exit area, pressure thrust (N, m2, N)."""
    crit = ((GG + 1) / 2) ** (GG / (GG - 1))
    if pt / pa > crit:
        v = math.sqrt(GG * R * 2 * tt / (GG + 1))
        area = mdot * math.sqrt(tt) / (pt * flow_factor(GG))
        pressure = (pt / crit - pa) * area
    else:
        cp = GG * R / (GG - 1)
        v = math.sqrt(2 * cp * tt * (1 - (pa / pt) ** ((GG - 1) / GG)))
        area = mdot * R * (tt - v * v / (2 * cp)) / (pa * v)
        pressure = 0.0
    return cv * (mdot * v + pressure), area, pressure


def static_exhaust_ratio(t5):
    """Exhaust total/ambient pressure that reproduces 550 N static."""
    lo, hi = 1.05, 4.0
    for _ in range(80):
        mid = (lo + hi) / 2
        thrust = nozzle(M_SLS + FUEL_SLS, t5, mid * P0, P0)[0]
        lo, hi = (mid, hi) if thrust < F_SLS else (lo, mid)
    return lo


def dry_thrust(mach, h=3048.0, t5=1000.0, pr=PR_SLS, eta=0.74, recovery=0.97):
    """Fixed-geometry turbojet at maximum physical rpm.

    Constant rpm keeps compressor temperature rise constant; the choked
    turbine keeps its expansion ratio, so air flow and exhaust pressure scale
    with compressor delivery pressure.
    """
    ta, pa = isa(h)
    rise = T0 * (pr ** (1 / 3.5) - 1) / eta
    tt = ta * (1 + 0.2 * mach ** 2)
    pt = pa * (1 + 0.2 * mach ** 2) ** 3.5 * recovery
    pr_flight = (1 + eta * rise / tt) ** 3.5
    scale = pt * pr_flight / (P0 * pr)
    air = M_SLS * scale
    p5 = static_exhaust_ratio(t5) * P0 * scale
    gross, area, pressure = nozzle(air * (1 + FUEL_SLS / M_SLS), t5, p5, pa)
    ram = air * mach * math.sqrt(GA * R * ta)

    def burner_rise(inlet):
        return t5 + rise * CPA / CPG - inlet - rise
    fuel = FUEL_SLS * scale * burner_rise(tt) / burner_rise(T0)
    return dict(net=gross - ram, gross=gross, ram=ram, pressure=pressure,
                air=air, p5=p5, t5=t5, npr=p5 / pa, fuel=fuel,
                throat_mm=2000 * math.sqrt(area / math.pi))


def bore_capacity(d_mm, tt, pt):
    return pt * math.pi * (d_mm / 1000) ** 2 / 4 * flow_factor(GG) / math.sqrt(tt)


def thermal_choke(d_mm, point):
    """Burner-inlet Mach number and maximum total temperature (Rayleigh)."""
    sonic = point["air"] * (1 + FUEL_SLS / M_SLS) * math.sqrt(point["t5"]) / (
        point["p5"] * flow_factor(GG))
    m = subsonic_mach(math.pi * (d_mm / 1000) ** 2 / 4 / sonic, GG)
    ratio = (2 * (GG + 1) * m * m * (1 + (GG - 1) / 2 * m * m)
             / (1 + GG * m * m) ** 2)
    return m, point["t5"] / ratio


def pre_entry_drag(lip_mm, air, h=3048.0):
    """Additive drag at Mach 1 before any lip suction is credited (N)."""
    ta, pa = isa(h)
    tt, pt = 1.2 * ta, pa * 1.2 ** 3.5
    v0 = math.sqrt(GA * R * ta)
    a = math.pi * (lip_mm / 1000) ** 2 / 4
    m = subsonic_mach(a / (air * math.sqrt(tt) / (pt * flow_factor(GA))), GA)
    t = tt / (1 + 0.2 * m * m)
    p = pt / (1 + 0.2 * m * m) ** 3.5
    return air * (m * math.sqrt(GA * R * t) - v0) + (p - pa) * a


def body_integrals():
    rows = []
    path = ROOT / "proposals/geometry/fuselage_stations_v3.csv"
    for line in path.read_text().splitlines()[1:]:
        x, r = line.split(",")[:2]
        rows.append((float(x) / 1000, float(r) / 1000))
    wet = vol = 0.0
    for (x0, r0), (x1, r1) in zip(rows, rows[1:]):
        wet += math.pi * (r0 + r1) * math.hypot(x1 - x0, r1 - r0)
        vol += math.pi * ((r0 + r1) / 2) ** 2 * (x1 - x0)
    return wet, vol


def yaw_balance(fin_area, slope=2.03, arm=2.30 - 0.975, k=0.95):
    """Yaw moment slope / q (m3/rad). Positive means weathercock stable.

    slope: lift slope for an assumed aspect ratio 1.5 fin at low speed.
    Body term is slender-body theory, 2 k V. Wing and duct terms are omitted.
    """
    return fin_area * slope * arm - 2 * k * body_integrals()[1]


def neutral_point(mach, root_le=0.95):
    """Rough neutral point (m aft of nose) for 18 s3 planform, 06/38 tail.

    root_le is an assumption: the wing station is not controlled (29 R03).
    DATCOM-form lift slopes, 0.6 tail effectiveness, slender-body fuselage.
    """
    def slope(ar, sweep):
        b = math.sqrt(1 - mach ** 2)
        return 2 * math.pi * ar / (2 + math.sqrt(
            4 + (ar * b) ** 2 * (1 + math.tan(sweep) ** 2 / b ** 2)))
    s, span, mac = 0.14, 0.95, 0.1564
    tail = 0.24 * (0.09 + 0.03857) / 2
    y_mac = span / 6 * 1.8 / 1.4
    x_wing = root_le + y_mac * math.tan(math.radians(30)) + 0.25 * mac
    wing = s * slope(span ** 2 / s, math.radians(25))
    stab = 0.6 * tail * slope(0.24 ** 2 / tail, 0.4)
    body = 2 * 0.95 * body_integrals()[1]
    return (wing * x_wing + stab * 2.33 - body) / (wing + stab)


def _aero():
    spec = importlib.util.spec_from_file_location(
        "aero_evaluation", ROOT / "tools/aero_evaluation.py")
    module = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(module)
    return module


AERO = _aero()


def drag(mach, h, extra_area=0.0):
    """Repository drag model, with body friction on the integrated wetted area."""
    d = AERO.drag(mach, h)
    friction = d["D_fric_body"] * (body_integrals()[0] / AERO.SWET_BODY - 1)
    return d["D_total"] + friction + extra_area * d["q"]


def wave_ratio(radius, length=2.6, terms=20, points=2000):
    """Sonic area-rule wave drag relative to a Sears-Haack body.

    Same length and 185 mm maximum diameter. Solid closed nose, no intake flow,
    no wing area. radius: function of station (m) returning radius (m).
    """
    step, slopes = 1e-4, []
    angles = [math.pi * (i + 0.5) / points for i in range(points)]
    for t in angles:
        x = length / 2 * (1 - math.cos(t))
        a, b = max(0.0, x - step), min(length, x + step)
        slopes.append(math.pi * (radius(b) ** 2 - radius(a) ** 2) / (b - a) / length)
    total = 0.0
    for n in range(1, terms + 1):
        coeff = 2 / points * sum(v * math.sin(n * t) for v, t in zip(slopes, angles))
        total += n * coeff ** 2
    drag_area = math.pi * length ** 2 / 4 * total
    r_max = 0.0925
    return drag_area / (4.5 * math.pi ** 3 * r_max ** 4 / length ** 2)


def body_law(waist=True):
    knots = [(0, 0), (0.85, 0.0925), (1.05, 0.086), (1.39, 0.0925),
             (1.80, 0.0925), (2.60, 0.055)]
    if not waist:
        del knots[2:4]

    def radius(x):
        for (a, ra), (b, rb) in zip(knots, knots[1:]):
            if x <= b + 1e-9:
                t = (x - a) / (b - a)
                return ra + (rb - ra) * (3 * t * t - 2 * t ** 3)
        raise ValueError("station is aft of the body")
    return radius


def revised_drag_m105(waist, wing_wave_cd=0.0125, h=3048.0):
    """M1.05 drag with area-rule body wave drag and unclamped wing wave drag.

    wing_wave_cd is the middle of a 0.011-0.014 transonic-similarity estimate
    for a 4% biconvex section, applied to 0.1033 m2 exposed area. The tail is
    25% of the wing, as in the drag tool.
    """
    d = AERO.drag(1.05, h)
    reference = d["D_wave_body"] / d["ft"]
    body = wave_ratio(body_law(waist)) * reference - d["D_wave_body"]
    wing = 1.25 * (wing_wave_cd * 0.1033 * d["q"] - d["D_wave_wing"])
    return drag(1.05, h) + body + wing


def level_dash(thrust_factor=1.0, extra_drag=0.0, mass=13.0, h=3048.0,
               target=1.06, hold=7.0):
    """Level run from Mach 0.8 to target plus hold. extra_drag: N at M1.05."""
    a = math.sqrt(GA * R * isa(h)[0])
    extra = extra_drag / AERO.drag(1.05, h)["q"]
    v, t, x, fuel, held, dt = 0.8 * a, 0.0, 0.0, 0.0, 0.0, 0.05
    least = math.inf
    while held < hold:
        point = dry_thrust(v / a, h, recovery=0.95)
        thrust, need = point["net"] * thrust_factor, drag(v / a, h, extra)
        excess = thrust - need
        least = min(least, excess)
        if v / a < target:
            if excess <= 0.02 * mass:
                return dict(closes=False, stall_mach=v / a)
            v += excess / mass * dt
            flow = point["fuel"]
        else:
            held += dt
            flow = point["fuel"] * min(1.0, need / thrust)
        x += v * dt
        t += dt
        fuel += flow * dt
    return dict(closes=True, time=t, km=x / 1000, fuel=fuel, least_excess=least)


def main():
    p = dry_thrust(1.0)
    print("DRY THRUST, 3048 m, uninstalled, 0.97 recovery")
    for m in (0.8, 1.0, 1.05, 1.10):
        q = dry_thrust(m)
        print(f"  M{m:.2f} net {q['net']:.0f} N (pressure term {q['pressure']:.0f}, "
              f"ram {q['ram']:.0f}), air {q['air']:.2f} kg/s, NPR {q['npr']:.2f}, "
              f"fuel {q['fuel'] / FUEL_SLS:.2f}x static; drag {drag(m, 3048):.0f} N")
    nets = [dry_thrust(1.0, t5=t, pr=r, eta=e, recovery=c)["net"]
            for t in (900, 1000, 1023) for r in (3.0, 3.8, 4.2)
            for e in (0.68, 0.74, 0.78) for c in (0.90, 0.97)]
    print(f"  M1.00 sweep {min(nets):.0f}-{max(nets):.0f} N; "
          f"required throat {p['throat_mm']:.0f} mm")
    print(f"EXHAUST BORES at {p['p5'] / 1000:.0f} kPa total, need "
          f"{p['air'] * (1 + FUEL_SLS / M_SLS):.2f} kg/s")
    for name, d, t in (("transition / C-D throat", 35, 1000),
                       ("flameholder open bore", 40, 1000),
                       ("iris dry", 45, 1000), ("iris wet", 55, 1800)):
        print(f"  {name} {d} mm at {t} K: {bore_capacity(d, t, p['p5']):.2f} kg/s")
    print("AFTERBURNER DUCT")
    for d in (80, 110, 130):
        m, t = thermal_choke(d, p)
        print(f"  {d} mm: inlet Mach {m:.2f}, thermal-choke limit {t:.0f} K")
    print("INTAKE pre-entry drag at M1, before lip suction")
    for d in (105, 90, 85, 80, 75):
        print(f"  lip {d} mm: {pre_entry_drag(d, p['air']):.0f} N")
    wet, vol = body_integrals()
    print(f"BODY wetted area {wet:.2f} m2 (drag tool uses {AERO.SWET_BODY}), "
          f"volume {vol * 1000:.1f} L")
    print("YAW balance / q, m3/rad (positive is stable)")
    for s in (0.0089, 0.033, 0.045):
        print(f"  fin {s:.4f} m2: {yaw_balance(s):+.3f}")
    print("PITCH static margin, % MAC, wing root LE assumed at 0.95 m")
    for m in (0.2, 0.8):
        np = neutral_point(m)
        print(f"  M{m}: full {(np - 0.9748) / 0.001564:.0f}, "
              f"empty {(np - 1.0458) / 0.001564:.0f}")
    print("REVISED M1.05 DRAG, before intake spillage and trim")
    for name, waist in (("no waist", False), ("current body law", True)):
        print(f"  {name}: body wave {wave_ratio(body_law(waist)):.1f}x Sears-Haack, "
              f"total {revised_drag_m105(waist):.0f} N")
    print("LEVEL DASH M0.8 to M1.06 plus 7 s, dry")
    for k in (1.0, 0.95, 0.9, 0.85):
        for e in (0, 25, 50, 100):
            r = level_dash(k, e)
            print(f"  thrust x{k:.2f}, extra drag {e:3d} N: " + (
                f"{r['time']:.0f} s, {r['km']:.1f} km, {r['fuel']:.2f} kg, "
                f"least excess {r['least_excess']:.0f} N" if r["closes"]
                else f"does not close, stalls at M{r['stall_mach']:.2f}"))


if __name__ == "__main__":
    main()
