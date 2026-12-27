#!/usr/bin/env python3
"""Sonic area-rule wave drag of a body law, optionally with the exposed wing.

Slender-body (von Karman) integral evaluated as a Fourier series of S'(x):
    D/q = (pi/4) * sum(n * a_n^2),  S'(theta) = sum(a_n sin(n theta)).
Checked against the exact Sears-Haack result in tests/test_flight_performance.
It is the M -> 1 slender limit: no viscosity, separation, jet or canopy.
Use it to RANK shapes; 44 applies an uncertainty factor on the magnitude.

Stdlib only. Run: python3 tools/area_rule.py
"""
import math

if __package__:
    from .fuselage_profile import KNOTS
else:
    from fuselage_profile import KNOTS

N_THETA, N_MODES = 400, 40


def smoothstep_law(knots):
    def r(x):
        for (a, ra), (b, rb) in zip(knots, knots[1:]):
            if x <= b:
                t = max(0.0, (x - a) / (b - a))
                return ra + (rb - ra) * (3 * t * t - 2 * t ** 3)
        return knots[-1][1]
    return r


def power_law(length, r_nose, r_max, r_tail, x_max, p_nose, p_tail):
    """Open-nosed body: one maximum, no waist, zero slope at the maximum."""
    def r(x):
        if x <= x_max:
            return r_max - (r_max - r_nose) * ((x_max - x) / x_max) ** p_nose
        return r_max - (r_max - r_tail) * ((x - x_max) / (length - x_max)) ** p_tail
    return r


def wing_section_area(x, x_root_le, span=0.95, c_root=0.2105, c_tip=0.0842,
                      tc=0.04, sweep_deg=30.0, y_body=0.0925, n=60):
    """Cross-section of both exposed biconvex wing panels at station x."""
    half, tan, total = span / 2, math.tan(math.radians(sweep_deg)), 0.0
    dy = (half - y_body) / n
    for i in range(n):
        y = y_body + (i + .5) * dy
        c = c_root - (c_root - c_tip) * y / half
        u = (x - x_root_le - y * tan) / c
        if 0 < u < 1:
            total += 4 * tc * c * u * (1 - u) * dy
    return 2 * total


def wave_drag_area(area, length, n=N_THETA, modes=N_MODES):
    """D/q (m2) of the cross-section area distribution area(x)."""
    th = [(i + .5) * math.pi / n for i in range(n)]
    x = [length / 2 * (1 - math.cos(t)) for t in th]
    h = 1e-4 * length
    ds = [(area(min(length, v + h)) - area(max(0, v - h)))
          / (min(length, v + h) - max(0, v - h)) for v in x]
    total = 0.0
    for k in range(1, modes + 1):
        a = 2 / n * sum(d * math.sin(k * t) for d, t in zip(ds, th))
        total += k * a * a
    return math.pi / 4 * total


def sears_haack(length, r_max):
    """D/q of the minimum-drag body of this length and maximum radius."""
    return 4.5 * math.pi ** 2 * (r_max / length) ** 2 * math.pi * r_max ** 2


def body_factor(law, length, r_max, wing_x=None):
    """Wave drag as a multiple of Sears-Haack."""
    def area(x):
        return math.pi * law(x) ** 2 + (wing_section_area(x, wing_x) if wing_x is not None else 0)
    return wave_drag_area(area, length) / sears_haack(length, r_max)


ENGINE_LEN, ENGINE_R = 0.42, 0.0915   # 178.6 mm engine + 2.2 mm radial allowance


def best_power_law(length=2.60, r_nose=0.043, r_tail=0.047, r_max=0.0945):
    """Coarse grid search that keeps ENGINE_R clear over ENGINE_LEN."""
    best = None
    for xm in [length * f for f in (.45, .50, .55, .60, .65)]:
        for pn in (1.8, 2.0, 2.3, 2.6, 3.0):
            for pt in (1.8, 2.0, 2.3, 2.6, 3.0):
                law = power_law(length, r_nose, r_max, r_tail, xm, pn, pt)
                clear = any(all(law(s + ENGINE_LEN * j / 8) >= ENGINE_R for j in range(9))
                            for s in [xm - ENGINE_LEN * f for f in (.2, .35, .5, .65, .8)])
                if clear:
                    f = body_factor(law, length, r_max)
                    if best is None or f < best[0]:
                        best = (f, xm, pn, pt)
    if best is None:
        raise ValueError("no body law clears the engine")
    return best


def main():
    L, R = 2.60, 0.0925
    no_waist = [k for k in KNOTS if k[0] not in (1.05, 1.39)]
    sh = sears_haack(L, R)
    print("SONIC AREA-RULE SCREEN: wave D/q as a multiple of Sears-Haack")
    print(f"Sears-Haack {L} m x {2e3*R:.0f} mm: D/q {1e4*sh:.2f} cm2 = {sh*53900:.0f} N at M1.05, 3048 m")
    for name, kn in (("29/R01 body law (waist at 1.05 m)", KNOTS), ("same, waist removed", no_waist)):
        law = smoothstep_law(kn)
        print(f"  {name:<38} body {body_factor(law, L, R):.2f}   body+wing (LE 0.90 m) {body_factor(law, L, R, .90):.2f}")
    for length in (2.4, 2.6, 2.8, 3.0):
        f, xm, pn, pt = best_power_law(length)
        law = power_law(length, .043, .0945, .047, xm, pn, pt)
        wing = min((body_factor(law, length, .0945, w), w) for w in (.6, .8, 1.0, 1.2, 1.4))
        D = f * sears_haack(length, .0945) * 53900
        print(f"  open-nose, no waist, L {length:.1f} m            body {f:.2f}   body+wing {wing[0]:.2f} (LE {wing[1]:.1f} m)"
              f"  xmax {xm:.2f}, exponents {pn}/{pt}, body wave {D:.0f} N at M1.05")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
