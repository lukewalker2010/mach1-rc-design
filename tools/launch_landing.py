"""Launch/landing concept sizing against the Boom prize rules. See doc 51.

Screening only. Every aerodynamic, friction and brake value is an explicit
assumption; none is a measured property of this aircraft.
"""
import math

if __package__:
    from .loads_recovery import (G, isa_density, kinetic_energy, required_cl,
                                 stall_speed, wheel_rev_per_s)
else:
    from loads_recovery import (G, isa_density, kinetic_energy, required_cl,
                                stall_speed, wheel_rev_per_s)

# Speed ratios: conventional light-aircraft practice, planning assumptions.
LIFTOFF_RATIO, APPROACH_RATIO, TOUCHDOWN_RATIO = 1.15, 1.30, 1.15
FIELD_ALT_M = 1500.0          # representative high-desert field, assumption
CX_FLAT_CIRCULAR = 1.7        # infinite-mass opening coefficient, Knacke via
CX_CROSS = 1.2                # nakka-rocketry.net Appendix K
CHUTE_CDS_M2 = 0.75 * 0.283   # legacy 08 §3.2 canopy
HARDPOINT_N = 1000.0          # 18 §5.4 design reference, not a rating


def speeds(mass_kg, clmax, area=0.14, rho=None):
    vs = stall_speed(mass_kg, clmax, isa_density(FIELD_ALT_M) if rho is None else rho, area)
    return {"stall": vs, "liftoff": LIFTOFF_RATIO * vs,
            "approach": APPROACH_RATIO * vs, "touchdown": TOUCHDOWN_RATIO * vs}


def takeoff_roll(mass_kg, v_m_s, thrust_n, mu=0.05):
    """Constant net force; ignores aerodynamic drag and thrust lapse."""
    a = thrust_n / mass_kg - mu * G
    if a <= 0:
        raise ValueError("no net acceleration")
    return v_m_s**2 / (2 * a)


def stop_distance(mass_kg, v_m_s, mu, rho, cds=0.0, delay_s=1.0, lift_fraction=0.0):
    """Coast at speed for delay_s, then friction plus v^2 chute drag to rest."""
    if min(mass_kg, v_m_s, mu, rho) <= 0 or cds < 0 or delay_s < 0 or not 0 <= lift_fraction < 1:
        raise ValueError("invalid stopping inputs")
    a = mu * G * (1 - lift_fraction)
    k = rho * cds / (2 * mass_kg)
    roll = v_m_s**2 / (2 * a) if k == 0 else math.log1p(k * v_m_s**2 / a) / (2 * k)
    return v_m_s * delay_s + roll


def accelerate_stop(mass_kg, v_abort, thrust_n, mu_brake, rho, delay_s=1.0):
    return takeoff_roll(mass_kg, v_abort, thrust_n) + stop_distance(
        mass_kg, v_abort, mu_brake, rho, delay_s=delay_s)


def chute_peak_load(q_pa, cds=CHUTE_CDS_M2, cx=CX_FLAT_CIRCULAR):
    """Infinite-mass opening load F = q CdS Cx (conservative for a drogue)."""
    if q_pa < 0 or cds <= 0 or cx < 1:
        raise ValueError("invalid chute inputs")
    return q_pa * cds * cx


def chute_max_speed(load_n, rho, cds=CHUTE_CDS_M2, cx=CX_FLAT_CIRCULAR):
    return math.sqrt(2 * load_n / (rho * cds * cx))


def support_check(cg_stations_m, support_stations_m):
    """Smallest distance from any CG state to the ends of the support base.
    Negative means the aircraft tips off its supports."""
    lo, hi = min(support_stations_m), max(support_stations_m)
    return min(min(cg - lo, hi - cg) for cg in cg_stations_m)


def nose_slap_speed(sink_m_s, contact_offset_m, length_m=2.6, nose_arm_m=1.0):
    """Nose speed just after a plastic touchdown at one point behind the CG.
    Uniform-rod inertia; gravity adds more before the nose lands."""
    k2 = length_m**2 / 12
    omega = sink_m_s * contact_offset_m / (k2 + contact_offset_m**2)
    return omega * (contact_offset_m + nose_arm_m)


def tail_first_slap(sink_m_s, pitch_deg, lift_fraction, cg_m=1.233, tail_m=2.53,
                    front_m=1.065, length_m=2.6):
    """Vertical speeds of the front pad and nose when a tail-first landing
    pitches flat about the tail contact. Uniform-rod inertia about the CG, no
    bounce or aerodynamic damping, constant residual lift at the CG."""
    if sink_m_s < 0 or pitch_deg < 0 or not 0 <= lift_fraction <= 1:
        raise ValueError("invalid touchdown state")
    d = tail_m - cg_m
    i = length_m**2 / 12 + d**2
    omega = math.sqrt((sink_m_s * d / i)**2
                      + 2 * G * (1 - lift_fraction) * d * math.sin(math.radians(pitch_deg)) / i)
    return {"front_pad_m_s": omega * (tail_m - front_m), "nose_m_s": omega * tail_m}


def front_skid_loads(mass_kg, front_pad_m_s, travel_m=0.10, efficiency=0.6, arm_m=0.23,
                     swing_deg=26.0, damper_arm_m=0.04, cg_m=1.233, tail_m=2.53,
                     front_m=1.065, length_m=2.6):
    """Shoe force to stop the slap-down in `travel_m`, with full weight share.
    efficiency = mean/peak damper force (assumed). Rigid airframe, no side load."""
    if min(mass_kg, travel_m, arm_m, damper_arm_m) <= 0 or front_pad_m_s < 0 or not 0 < efficiency <= 1:
        raise ValueError("invalid skid inputs")
    d, r = tail_m - cg_m, tail_m - front_m
    effective = mass_kg * (length_m**2 / 12 + d**2) / r**2
    weight = mass_kg * G * d / r
    force = (0.5 * effective * front_pad_m_s**2 / travel_m + weight) / efficiency
    moment = force * arm_m * math.cos(math.radians(swing_deg))
    return {"shoe_n": force, "arm_moment_nm": moment, "damper_n": moment / damper_arm_m}


def pitchover_mu(front_m, cg_m, cg_height_m):
    """Friction coefficient at which braking tips the aircraft over its front
    support: weight moment m g x equals drag moment mu m g h."""
    if cg_height_m <= 0:
        raise ValueError("CG height must be positive")
    return (cg_m - front_m) / cg_height_m


def exposed_wheel_drag(q_pa, dia_m=0.08, width_m=0.025, count=3, cd=1.0):
    return q_pa * cd * dia_m * width_m * count


def main():
    rho = isa_density(FIELD_ALT_M)
    print(f"Field density {rho:.3f} kg/m3 at {FIELD_ALT_M:.0f} m; S=0.14 m2")
    for mass in (13.6, 17.0, 19.45, 22.15):
        for clmax in (0.8, 1.0, 1.2):
            s = speeds(mass, clmax)
            v = s["touchdown"]
            print(f"m={mass:5.2f} CLmax={clmax:.1f} Vs={s['stall']:.1f} LOF={s['liftoff']:.1f} "
                  f"app={s['approach']:.1f} TD={v:.1f} m/s KE={kinetic_energy(mass, v)/1e3:.1f} kJ "
                  f"roll@300N={takeoff_roll(mass, s['liftoff'], 300):.0f} m "
                  f"stop mu.3={stop_distance(mass, v, .3, rho):.0f} "
                  f"+chute={stop_distance(mass, v, .3, rho, CHUTE_CDS_M2):.0f} m "
                  f"accel-stop mu.3={accelerate_stop(mass, s['liftoff'], 300, .3, rho):.0f} m "
                  f"80mm wheel={60*wheel_rev_per_s(s['liftoff'], .08):.0f} rpm")
    print(f"CL needed at 30 m/s, 12 kg: {required_cl(12, 30, rho):.2f}")
    for name, cx in (("flat circular", CX_FLAT_CIRCULAR), ("cross", CX_CROSS)):
        print(f"Chute {name}: max opening speed for {HARDPOINT_N:.0f} N = "
              f"{chute_max_speed(HARDPOINT_N, rho, cx=cx):.1f} m/s (field), "
              f"{chute_max_speed(HARDPOINT_N, 1.225, cx=cx):.1f} m/s (sea level)")
    q = 0.5 * 1.4 * 69682 * 1.05**2
    print(f"Inadvertent opening at M1.05/10 kft: {chute_peak_load(q)/1e3:.1f} kN")
    print(f"Three exposed 80x25 mm wheels at M1.05: {exposed_wheel_drag(q):.0f} N")
    print(f"I-09 dolly points 0.60/0.90 m, CG 0.975-1.046 m: margin "
          f"{1e3*support_check((0.9748, 1.0458), (0.60, 0.90)):.0f} mm")
    print(f"I-10 skid centre 2.025 m, 1 m/s sink: nose speed {nose_slap_speed(1, 2.025-1.046):.2f} m/s")

    for sink in (0.5, 1.0):
        for lift in (0.0, 0.5):
            r = tail_first_slap(sink, 10, lift)
            print(f"Tail-first from 10 deg, sink {sink} m/s, residual lift {lift:.0%}: "
                  f"front pad {r['front_pad_m_s']:.2f} m/s, nose {r['nose_m_s']:.2f} m/s")

    for v in (tail_first_slap(1.0, 10, k)["front_pad_m_s"] for k in (0.5, 0.0)):
        f = front_skid_loads(19.45, v)
        print(f"Front skid at {v:.2f} m/s: shoe {f['shoe_n']:.0f} N, arm {f['arm_moment_nm']:.0f} N m, "
              f"damper {f['damper_n']/1e3:.1f} kN on a 40 mm lever")

    for name, h in (("extended", 0.20), ("closed", 0.10)):
        print(f"Skid {name}: tips forward above friction {pitchover_mu(1.065, 1.196, h):.2f} "
              f"(full, assumed CG height {h:.2f} m)")


if __name__ == "__main__":
    main()
