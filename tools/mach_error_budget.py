"""Mach uncertainty for air data and GNSS methods. See doc 52.

Bounds are inputs. The default sets are sensor data-sheet figures plus stated
assumptions for installation; calibration must replace them.
"""
import math

if __package__:
    from .airdata import GAMMA, R_AIR, mach_from_pressures, pitot_ratio
else:
    from airdata import GAMMA, R_AIR, mach_from_pressures, pitot_ratio

G0 = 9.80665
PSI = 6894.757

# Absolute bounds in Pa; position error as a fraction of impact pressure qc.
SENSOR_SETS = {
    # TE 50 psid +/-0.25% span; Honeywell HSC 15 psia +/-0.25% (BFSL accuracy
    # only, thermal/offset error excluded, so this row is optimistic).
    "low cost": {"static_pa": 0.0025 * 15 * PSI, "impact_pa": 0.0025 * 50 * PSI},
    # Honeywell PPT2 +/-0.075% FS max total error band: 15 psia and 20 psid.
    "precision": {"static_pa": 0.00075 * 15 * PSI, "impact_pa": 0.00075 * 20 * PSI},
}


def air_data_bounds(mach, static_pa, *, static_err, impact_err, position_frac):
    """Worst-case (all errors same direction) true-Mach interval at one
    indicated Mach. Position error alters static; a static error also appears
    in the differential qc because the pitot port is unaffected."""
    if min(mach, static_pa, static_err, impact_err) <= 0 or position_frac < 0:
        raise ValueError("invalid budget input")
    qc = static_pa * (pitot_ratio(mach) - 1)
    pos = position_frac * qc
    out = []
    for sign in (+1, -1):
        p = static_pa + sign * (static_err + pos)
        out.append(mach_from_pressures(p, qc - sign * (impact_err + pos)))
    return {"low": out[0], "high": out[1], "minus": mach - out[0], "plus": out[1] - mach}


def required_indicated(static_pa, *, floor=1.0, **errors):
    lo, hi = floor, 1.5
    if air_data_bounds(hi, static_pa, **errors)["low"] < floor:
        raise ValueError("budget cannot prove the floor below M1.5")
    for _ in range(50):
        mid = (lo + hi) / 2
        if air_data_bounds(mid, static_pa, **errors)["low"] < floor:
            lo = mid
        else:
            hi = mid
    return hi


def gnss_mach_uncertainty(mach, temp_k, *, gnss_m_s, wind_m_s, temp_err_k):
    """Worst-case M = |Vg - W| / a. Wind is the residual along-track error."""
    if min(mach, temp_k) <= 0 or min(gnss_m_s, wind_m_s, temp_err_k) < 0:
        raise ValueError("invalid GNSS input")
    a = math.sqrt(GAMMA * R_AIR * temp_k)
    return (gnss_m_s + wind_m_s) / a + mach * temp_err_k / (2 * temp_k)


def apparent_altitude_error(mach, static_pa, temp_k, position_frac):
    """Pressure-altitude error (m, negative = reads low) from static error."""
    qc = static_pa * (pitot_ratio(mach) - 1)
    return -R_AIR * temp_k / G0 * math.log1p(position_frac * qc / static_pa)


def main():
    p, temp = 69682.0, 268.3   # ISA 10 kft
    print("Position error: O'Bryan et al., NACA Report 1239; 0.040 qc peak near")
    print("M1 at 1.7 diameters ahead. 0.010 after shock passage is an ASSUMPTION.")
    for name, s in SENSOR_SETS.items():
        for pos in (0.0, 0.01, 0.04):
            err = dict(static_err=s["static_pa"], impact_err=s["impact_pa"], position_frac=pos)
            b = air_data_bounds(1.05, p, **err)
            print(f"{name:9} pos {pos:.3f} qc: at M1.05 -{b['minus']:.4f}/+{b['plus']:.4f}; "
                  f"must indicate {required_indicated(p, **err):.4f}")
    for wind, dt in ((1, 0.5), (2, 1), (5, 2)):
        u = gnss_mach_uncertainty(1.05, temp, gnss_m_s=0.05, wind_m_s=wind, temp_err_k=dt)
        print(f"GNSS: residual wind {wind} m/s, temperature {dt} K -> +/-{u:.4f}")
    for m, pos in ((0.9, 0.015), (1.0, 0.040)):
        print(f"Pressure altitude error at M{m}, {pos} qc: "
              f"{apparent_altitude_error(m, p, temp, pos):.0f} m")


if __name__ == "__main__":
    main()
