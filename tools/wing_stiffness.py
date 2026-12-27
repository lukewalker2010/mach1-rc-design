"""Wing and tail stiffness screen: cap buckling and the TN 4197 flutter criterion.

Doc 37 sizes the spar box for bending stress only. A 4% wing is usually
governed by stiffness, so this adds two checks. Standard library only.

    python3 tools/wing_stiffness.py

Lamina values: Hexcel HexPly 8552 US data sheet, AS4 unidirectional, room
temperature dry (mean values, NOT allowables): E1c 18.6 msi, E2 1.39 msi,
0-deg compression 222 ksi. G12 and Poisson ratio are ASSUMED typical values.
Flutter: Martin, NACA TN 4197 (1958), semi-empirical, for solid thin lifting
surfaces on missiles; not a flutter clearance.
"""
import math

if __package__:
    from .integrated_layout import FIN_TC, STAB_TC, candidate, cg_sweep, isa
    from .loads_recovery import analytic_semispan, wing_planform
    from .wing_box_spar import SIGMA_SENSITIVITY_MPA, SKIN_MM, station_table
else:
    from integrated_layout import FIN_TC, STAB_TC, candidate, cg_sweep, isa
    from loads_recovery import analytic_semispan, wing_planform
    from wing_box_spar import SIGMA_SENSITIVITY_MPA, SKIN_MM, station_table

KSI = 6.894757
E1, E2, G12, NU12 = 18600 * KSI, 1390 * KSI, 5000.0, 0.30  # MPa
F1C_MEAN = 222 * KSI


def shear_modulus_pm45():
    """In-plane shear modulus (MPa) of a balanced +/-45 laminate."""
    k = 1 - NU12 * NU12 * E2 / E1
    return (E1 + E2 - 2 * NU12 * E2) / (4 * k)


def cap_buckling_mpa(t, b):
    """Long simply supported 0-degree plate of width b, thickness t (mm)."""
    k = 1 - NU12 * NU12 * E2 / E1
    d11, d22 = E1 * t ** 3 / 12 / k, E2 * t ** 3 / 12 / k
    d12, d66 = NU12 * d22, G12 * t ** 3 / 12
    return 2 * math.pi ** 2 / (b * b) * (math.sqrt(d11 * d22) + d12 + 2 * d66) / t


def face_wrinkling_mpa(e_core, g_core):
    """Hoff-Mautner with the conservative 0.5 coefficient."""
    return 0.5 * (E1 * e_core * g_core) ** (1 / 3)


def flutter_mach(g_e_mpa, aspect, taper, tc, p_pa):
    """TN 4197: aspect = exposed semispan^2 / panel area. Returns Vf / a."""
    demand_psi = 39.3 * aspect ** 3 / (tc ** 3 * (aspect + 2)) * (taper + 1) / 2 * p_pa / 101325
    return math.sqrt(g_e_mpa * 1000 / KSI / demand_psi)


def effective_modulus(skin, t_max):
    """Solid-section modulus with the same torsional stiffness as a thin-wall
    parabolic section carrying +/-45 skins; solid laminate caps the value."""
    solid = shear_modulus_pm45()
    if 2 * skin >= t_max:
        return solid
    j_solid = 16 / 105 * t_max ** 3          # per unit chord
    j_skin = 8 / 9 * (t_max - skin) ** 2 * skin
    return solid * min(1.0, j_skin / j_solid)


def skin_for_flutter(target, chord_mac, aspect, taper, tc, p_pa):
    """Smallest +/-45 skin (mm) at the mean chord giving Vf/a >= target; None if
    even a solid laminate is short."""
    t = tc * chord_mac
    s = 0.05
    while 2 * s < t:
        if flutter_mach(effective_modulus(s, t), aspect, taper, tc, p_pa) >= target:
            return s
        s += 0.01
    return t / 2 if flutter_mach(shear_modulus_pm45(), aspect, taper, tc, p_pa) >= target else None


def surfaces():
    c = candidate()
    y0 = 0.0762                       # low-wing body side in the candidate
    c0, ct = 0.2105 - (0.2105 - 0.0842) * y0 / 0.475, 0.0842
    semi = 0.475 - y0
    area = semi * (c0 + ct) / 2
    st, fn = c["stab"], c["fin"]
    return {
        "wing": (semi ** 2 / area, ct / c0, 0.04, 1000 * area / semi),
        "stabilator": (st["semi"] ** 2 / (st["area"] / 2), 0.43, STAB_TC, 1000 * st["area"] / 2 / st["semi"]),
        "dorsal fin": (fn["height"] ** 2 / fn["area"], 0.43, FIN_TC, 1000 * fn["area"] / fn["height"]),
    }


TARGET = 1.15 * 1.20  # Mach 1.15 dash limit with 20% speed margin, ASSUMED


def main():
    full = cg_sweep(candidate())["full_kg"]
    pf = wing_planform(root_cut_m=0.0)
    print(f"candidate start mass {full:.2f} kg; centreline moment "
          + ", ".join(f"{n}g {analytic_semispan(full, n, pf, 'chord')['moment_nm']:.0f} N.m" for n in (4, 6, 9)))
    print(f"400 MPa cap stress is {100 * SIGMA_SENSITIVITY_MPA / F1C_MEAN:.0f}% of the data-sheet mean compression strength {F1C_MEAN:.0f} MPa")
    print("\ncap buckling if the box is hollow (doc 37), against 400 MPa applied")
    for r in station_table()[:5]:
        b = r["cavity_width_mm"]
        print(f"  {r['station']}: t {r['cap_thickness_mm']:.2f} mm, free width {b:.1f} mm -> buckles at {cap_buckling_mpa(r['cap_thickness_mm'], b):.0f} MPa")
    for name, e, g in (("70 kg/m3 foam", 92, 29), ("110 kg/m3 foam", 180, 70), ("balsa/laminate fill", 3000, 150)):
        print(f"  bonded core, {name:20s} (E {e}, G {g} MPa ASSUMED): wrinkling {face_wrinkling_mpa(e, g):.0f} MPa")
    p = isa(3048)[1]
    print(f"\nTN 4197 flutter screen at 3048 m, target Vf/a >= {TARGET:.2f}; +/-45 laminate G {shear_modulus_pm45() / 1000:.1f} GPa")
    for name, (ar, tp, tc, ch) in surfaces().items():
        base = flutter_mach(effective_modulus(SKIN_MM, tc * ch), ar, tp, tc, p)
        solid = flutter_mach(shear_modulus_pm45(), ar, tp, tc, p)
        need = skin_for_flutter(TARGET, ch, ar, tp, tc, p)
        need_sl = skin_for_flutter(TARGET, ch, ar, tp, tc, 101325)
        fmt = lambda v: "not reachable" if v is None else f"{v:.2f} mm"
        print(f"  {name:11s} AR {ar:.2f} mean chord {ch:.0f} mm: 0.5 mm skins {base:.2f}, solid {solid:.2f}; skin needed {fmt(need)} (sea level {fmt(need_sl)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
