#!/usr/bin/env python3
"""Sizing screen for a re-matched afterburner (proposal, 45). Stdlib only.

Compares the documented 80 mm unit with a 110 mm bore unit: duct Mach,
gas residence time, nozzle sizes, mass and bench-stand targets. Masses marked
"allowance" are placeholders, not supplier data.
Run: python3 tools/ab_rematch.py
"""
import math

if __package__:
    from .flight_performance import CycleParams, Engine, GW, R
else:
    from flight_performance import CycleParams, Engine, GW, R

INCO, SS = 8440.0, 7930.0            # kg/m3, Inconel 625 / 304-321
BORE, BURNER_LEN, D_ENGINE = .110, .55, .075


def cone(d1, d2, length, t, rho):
    return math.pi * (d1 + d2) / 2 * math.hypot(length, (d2 - d1) / 2) * t * rho


def diffuser_length(half_angle_deg=8.0):
    return (BORE - D_ENGINE) / 2 / math.tan(math.radians(half_angle_deg))


def masses():
    ld = diffuser_length()
    return [
        ("diffuser 75-110 mm, 0.5 mm Inconel", cone(D_ENGINE, BORE, ld, .0005, INCO)),
        ("liner 0.4 mm Inconel", cone(BORE, BORE, BURNER_LEN, .0004, INCO)),
        ("outer shell 121 mm, 0.4 mm stainless", cone(.121, .121, BURNER_LEN, .0004, SS)),
        ("spray ring and gutters (allowance)", .18),
        ("two-position nozzle and actuator (allowance)", .40),
        ("pump, valves, igniter, lines (allowance)", .40),
        ("flanges, sliding joint, blanket (allowance)", .30),
    ]


def residence_ms(w, length=BURNER_LEN):
    """Mean of lit and unlit gas speed; ignores the gutter wake."""
    T7 = w["T7"]
    V7 = w["M7"] * math.sqrt(GW * R * T7 / (1 + (GW - 1) / 2 * w["M7"] ** 2))
    return 1e3 * length / ((w["V6"] + V7) / 2)


def main():
    e = Engine()
    old, new = e.wet(1.05, 3048, 1800, .080), e.wet(1.05, 3048, 1700, BORE)
    print("AFTERBURNER RE-MATCH - proposal screen, not a released design (45)")
    for name, w, length in (("documented 80 x 200 mm, asked for 1800 K", old, .20),
                            ("proposed 110 x 550 mm, asked for 1700 K", new, BURNER_LEN)):
        print(f"  {name}: inlet M{w['M6']:.2f} / {w['V6']:.0f} m/s, reaches {w['T7']:.0f} K, "
              f"net {w['net']:.0f} N at M1.05, throat {1e3*w['d8']:.0f} mm, residence {residence_ms(w, length):.1f} ms, "
              f"duct {e.core(1.05, 3048)['p5']/1e5:.2f} bar abs")
    print(f"  flow path: diffuser {1e3*diffuser_length():.0f} mm + burner {1e3*BURNER_LEN:.0f} mm + nozzle/closure ~200 mm")
    total = 0
    for k, m in masses():
        total += m
        print(f"    {k:<46} {m:.2f} kg")
    print(f"    {'TOTAL':<46} {total:.2f} kg (18 sec 3.4 carries 0.83 kg)")
    print("  Fuel for the burner alone against combustion efficiency, 1700 K:")
    print("    " + "; ".join(f"{eta:.2f}: {1e3*e.wet(1.05, 3048, 1700, BORE, eta)['ab_fuel']:.0f} g/s" for eta in (.6, .7, .8, .9)))
    print("  Stand targets, sea level ISA, installed intake (thrust N / throat mm):")
    d = e.dry(0, 0, ab_hardware=True)
    print(f"    unlit, matched throat: {d['net']:.0f} / {1e3*d['d8']:.0f}")
    for T7 in (1500, 1700):
        w = e.wet(0, 0, T7, BORE)
        print(f"    lit {T7} K: {w['net']:.0f} / {1e3*w['d8']:.0f}")
    print("  Same stand reading, different flight thrust (why static thrust alone cannot pass R07):")
    for rec in (.92, .96):
        f = Engine(c=CycleParams(recovery=rec)).wet(1.05, 3048, 1700, BORE)
        print(f"    flight intake recovery {rec:.2f}: {f['net']:.0f} N at M1.05")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
