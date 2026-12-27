"""Swing-down front skid with a slipping friction hinge: loads, fit, mass. Doc 55.

Rigid aircraft in heave and pitch, starting as the tail shoe touches the ground.
Screening only: contact stiffness, friction and sink speed are assumptions, and
only the drop test in doc 55 can validate the result. Layout and masses follow
doc 41 on the airframe branch (b530fde). SI units; x runs aft from the intake lip.
"""
import math

G = 9.81
RHO_FIELD, WING_AREA = 1.058, 0.14           # 1500 m elevation

# (kg, x, length it is spread over), dry aircraft. Lengths are estimates.
DRY_ITEMS = (
    (5.40, 1.405, 0.42), (0.60, 1.216, 0.15), (0.25, 2.430, 0.15), (0.15, 2.150, 0.17),
    (0.93, 0.774, 1.40), (1.31, 1.944, 1.20), (0.55, 1.450, 2.30), (0.24, 2.414, 0.32),
    (0.22, 1.870, 1.20), (0.26, 1.145, 0.08), (0.17, 2.473, 0.25), (0.06, -0.158, 0.32),
    (0.35, 0.598, 1.20), (0.50, 0.580, 0.12), (1.10, 0.745, 0.12), (0.81, 0.930, 0.25),
    (0.45, 1.707, 1.50), (0.30, 1.105, 1.50), (3.02, 0.130, 0.10), (2.60, 2.088, 0.98),
    (0.60, 0.580, 0.12), (0.20, 1.950, 0.90))
FUEL_X, FUEL_LEN = 0.960, 0.281

BAY = dict(start=0.842, length=0.254, width=0.044, depth=0.040)
SKIN_AT_PIVOT = 0.0932                       # body axis to skin at the pivot
SHOE_X, SHOE_FACE = 1.065, 0.0990            # shoe closed: 3 mm proud of the skin
PIVOT_X, PIVOT_UP = 0.842 + 0.021, 0.020     # pivot axis above the outside skin
TRAVEL = 0.100                               # shoe drop below the closed position

# Fixed pads: x, contact face distance from the body axis (3 mm proud).
PADS = {"front pad": (0.775, 0.0942), "rear pad": (1.750, 0.0956), "tail shoe": (2.530, 0.0566)}

# Friction hinge: steel discs keyed to the arm hub between plates keyed to the frame.
PACK = dict(r_out=0.018, r_in=0.010, faces=18, plate=0.0015, mu=0.30, slip_nm=100.0)
STICK_RATE = 0.05        # rad/s; friction ramps up to here, to avoid numerical chatter
RAIL = dict(thick=0.004, height=0.022)


def mass_state(fuel_kg=0.3):
    """Mass, CG and pitch inertia about the CG."""
    if fuel_kg < 0:
        raise ValueError("fuel must not be negative")
    rows = [*DRY_ITEMS, (fuel_kg, FUEL_X, FUEL_LEN)]
    m = sum(r[0] for r in rows)
    cg = sum(r[0] * r[1] for r in rows) / m
    return m, cg, sum(kg * ((x - cg)**2 + length**2 / 12) for kg, x, length in rows)


def linkage():
    """Arm radius from pivot to shoe point, its closed angle, and the swing for TRAVEL."""
    run, drop = SHOE_X - PIVOT_X, SHOE_FACE - (SKIN_AT_PIVOT - PIVOT_UP)
    reach, closed = math.hypot(run, drop), math.atan2(drop, run)
    return reach, closed, math.asin((drop + TRAVEL) / reach) - closed


def damper_hinge(turned, turn_rate, swing, me=357.0, stroke=0.025, lever=(0.079, 0.017)):
    """Rejected alternative: a 25 mm self-compensating damper (ACE MC600 size) laid in
    the bay. Its lever about the pivot shrinks as the arm closes. me is the mass (kg)
    for which its orifices give a constant force; moment about the pivot returned."""
    arm = lever[0] + (lever[1] - lever[0]) * turned / swing
    used = (lever[0] + arm) / 2 * turned
    return me * (arm * turn_rate)**2 / (2 * max(stroke - used, 0.0015)) * arm


def simulate(sink=1.0, pitch_deg=10.0, speed=58.0, mu=0.3, fuel_kg=0.3, hinge_nm=None,
             skid=True, damper_me=None, k_pad=2e5, k_tail=2e5, c_pad=600.0, dt=5e-5, t_end=0.8):
    """Peak loads from tail touch until the aircraft settles."""
    if sink < 0 or not 0 < pitch_deg < 20 or speed <= 0 or mu < 0 or min(k_pad, k_tail, dt, t_end) <= 0:
        raise ValueError("invalid landing state")
    hinge = PACK["slip_nm"] if hinge_nm is None else hinge_nm
    m, cg, inertia = mass_state(fuel_kg)
    reach, closed, swing = linkage()
    pitch = pitch0 = math.radians(pitch_deg)
    turn, climb = 0.0, -sink
    x_t, r_t = PADS["tail shoe"]
    z = (x_t - cg) * math.sin(pitch) + r_t * math.cos(pitch)       # CG on the body axis
    lift0 = min(m * G, 0.5 * RHO_FIELD * speed**2 * WING_AREA)     # CL 1.0 at 10 degrees
    phi, touched = swing if skid else 0.0, False
    out = {k: 0.0 for k in ("cg_g", "nose_g", "skid_n", "hinge_nm", "energy_j", "contact_m_s",
                            "closing_m_s", "closed shoe", *PADS)}
    last_rate = 0.0
    for _ in range(int(t_end / dt)):
        sn, cs = math.sin(pitch), math.cos(pitch)
        force = moment = 0.0
        contacts = dict(PADS)
        if phi == 0.0:
            contacts["closed shoe"] = (SHOE_X, SHOE_FACE)
        for name, (x, r) in contacts.items():
            h = z + (cg - x) * sn - r * cs
            if h < 0:
                rate = climb + ((cg - x) * cs + r * sn) * turn
                n = max(0.0, -(k_tail if name == "tail shoe" else k_pad) * h - c_pad * rate)
                force += n
                moment += n * ((cg - x) * cs + r * sn) - mu * n * z
                out[name] = max(out[name], n)
        if phi > 0.0:
            pivot_h = z + (cg - PIVOT_X) * sn - (SKIN_AT_PIVOT - PIVOT_UP) * cs
            ground = math.asin(max(-1.0, min(1.0, pivot_h / reach))) - closed - pitch
            if ground < phi:
                new = max(ground, 0.0)
                rate = (phi - new) / dt if touched else 0.0
                angle = closed + new + pitch
                run = reach * math.cos(angle)
                if not touched:
                    out["contact_m_s"] = -(climb + ((cg - PIVOT_X) * cs + (SKIN_AT_PIVOT - PIVOT_UP) * sn - run) * turn)
                touched = True
                if new == 0.0:
                    out["closing_m_s"] = last_rate * reach
                last_rate, phi = rate, new
                resist = hinge if damper_me is None else damper_hinge(swing - phi, rate, swing, damper_me)
                resist *= max(0.0, min(1.0, rate / STICK_RATE))
                n = resist / (run + mu * pivot_h)          # friction helps to close a trailing arm
                force += n
                moment += n * ((cg - PIVOT_X) * cs + (SKIN_AT_PIVOT - PIVOT_UP) * sn - run) - mu * n * z
                out["skid_n"] = max(out["skid_n"], n)
                out["hinge_nm"] = max(out["hinge_nm"], resist)
                out["energy_j"] += resist * rate * dt
        lift = lift0 * max(0.0, min(1.0, pitch / pitch0))
        az, alpha = (force + lift) / m - G, moment / inertia
        out["cg_g"] = max(out["cg_g"], (force + lift) / (m * G))
        out["nose_g"] = max(out["nose_g"], 1 + (az + alpha * cg) / G)
        climb += az * dt
        turn += alpha * dt
        z += climb * dt
        pitch += turn * dt
    out["travel_used"] = 1 - phi / swing if skid else 0.0
    return out


def pack_design(slip_nm=None):
    """Clamp force and face pressure, uniform wear. Width includes 2 end plates' share."""
    p = PACK
    slip = p["slip_nm"] if slip_nm is None else slip_nm
    clamp = slip / (p["mu"] * p["faces"] * (p["r_out"] + p["r_in"]) / 2)
    area = math.pi * (p["r_out"]**2 - p["r_in"]**2)
    return {"clamp_n": clamp, "pressure_pa": clamp / area, "width_m": (p["faces"] + 1) * p["plate"],
            "kg": (p["faces"] + 1) * p["plate"] * area * 7850 * 1.25}      # 25% for keys and tabs


def rail_stress(hinge_nm):
    """Two solid side rails, worst bending at the hinge."""
    return hinge_nm / (2 * RAIL["thick"] * RAIL["height"]**2 / 6)


def fit():
    """Clearances in the reserved bay, metres. Negative means it does not fit."""
    r = PACK["r_out"]
    return {"front wall to disc pack": PIVOT_X - r - BAY["start"],
            "roof to disc pack": BAY["depth"] - PIVOT_UP - r,
            "skin line to disc pack": PIVOT_UP - r,
            "shoe tail to rear wall": BAY["start"] + BAY["length"] - (SHOE_X + 0.026),
            "total side clearance": BAY["width"] - pack_design()["width_m"] - 0.0035 - 2 * RAIL["thick"]}


def extension(speed=70.0, spring_nm=2.0, arm_kg=0.27, cd=1.2):
    """Opening moment against airload on the fully open arm, and opening time.
    The spring moment is taken as constant and gravity is ignored."""
    reach, _, swing = linkage()
    air = 0.5 * RHO_FIELD * speed**2 * cd * BAY["width"] * TRAVEL * (TRAVEL / 2 + PIVOT_UP)
    inertia = arm_kg * reach**2 / 2
    net = spring_nm - air
    return {"air_nm": air, "margin": spring_nm / air,
            "time_s": math.sqrt(2 * swing * inertia / net) if net > 0 else math.inf,
            "max_speed_m_s": speed * math.sqrt(spring_nm / air)}


def tip_over_mu(fuel_kg=0.3, extended=True):
    """Ground friction at which the aircraft tips forward over the shoe, CG on the axis."""
    reach, closed, swing = linkage()
    _, cg, _ = mass_state(fuel_kg)
    x = PIVOT_X + reach * math.cos(closed + swing) if extended else SHOE_X
    return (cg - x) / (SHOE_FACE + (TRAVEL if extended else 0.0))


def mass_items():
    _, _, swing = linkage()
    return (("friction plates", pack_design()["kg"]), ("hub, pin, latch plunger", 0.10),
            ("spring washers and nut", 0.04),
            ("two aluminium rails", 2 * RAIL["thick"] * RAIL["height"] * 0.225 * 2800),
            ("cross brace", 0.03), ("steel shoe 40 x 60 x 4 mm", 0.040 * 0.060 * 0.004 * 7850),
            ("opening springs", 0.02), ("up latch, servo, two switches", 0.09),
            ("fairing on the arm", 0.03), ("mounting frame", 0.12))


def drop_rig(sink=1.0, fuel_kg=0.3):
    """Single guided mass that matches the first contact at the shoe: aircraft pivoting
    on its tail shoe, so the mass is inertia about the tail / span squared."""
    m, cg, inertia = mass_state(fuel_kg)
    tail = PADS["tail shoe"][0]
    reach, closed, swing = linkage()
    span = tail - PIVOT_X - reach * math.cos(closed + swing)
    v = simulate(sink, fuel_kg=fuel_kg)["contact_m_s"]
    return {"mass_kg": (inertia + m * (tail - cg)**2) / span**2, "speed_m_s": v, "height_m": v**2 / (2 * G)}


CASES = (
    ("1.0 m/s sink (design)", {}), ("0.5 m/s sink", dict(sink=0.5)), ("1.5 m/s sink", dict(sink=1.5)),
    ("2.0 m/s sink", dict(sink=2.0)), ("full fuel", dict(fuel_kg=3.0, speed=62.0)),
    ("hinge 25% weak", dict(hinge_nm=75.0)), ("hinge 25% strong", dict(hinge_nm=125.0)),
    ("oily hinge, 33 N m", dict(hinge_nm=33.0)), ("ground friction 0.1", dict(mu=0.1)),
    ("ground friction 0.6", dict(mu=0.6)), ("stiffer tail shoe x10", dict(k_tail=2e6, dt=5e-6)),
    ("stiffer pads x5", dict(k_pad=1e6, dt=1e-5)), ("softer pads /4", dict(k_pad=5e4)),
    ("not down, 1.0 m/s", dict(skid=False)), ("not down, 0.5 m/s", dict(skid=False, sink=0.5)),
    ("not down, softer pads", dict(skid=False, k_pad=5e4)),
    ("damper instead", dict(damper_me=357.0)), ("stiff damper instead", dict(damper_me=1130.0)))


def main():
    m, cg, inertia = mass_state()
    reach, _, swing = linkage()
    print(f"Landing {m:.2f} kg, CG {cg*1e3:.0f} mm, pitch inertia {inertia:.2f} kg m2")
    print(f"Arm {reach*1e3:.0f} mm, swing {math.degrees(swing):.1f} deg")
    print(f"{'case':24}{'shoe N':>7}{'used':>6}{'J':>5}{'CG g':>6}{'nose g':>7}{'closed shoe':>12}"
          f"{'front pad':>10}{'rear pad':>9}{'tail N':>7}")
    for name, kw in CASES:
        r = simulate(**kw)
        print(f"{name:24}{r['skid_n']:7.0f}{r['travel_used']:6.0%}{r['energy_j']:5.0f}{r['cg_g']:6.1f}"
              f"{r['nose_g']:7.1f}{r['closed shoe']:12.0f}{r['front pad']:10.0f}{r['rear pad']:9.0f}"
              f"{r['tail shoe']:7.0f}")
    p = pack_design()
    print(f"Pack: clamp {p['clamp_n']:.0f} N, {p['pressure_pa']/1e6:.2f} MPa, {p['width_m']*1e3:.1f} mm wide")
    print("Rail stress MPa at 100/125 N m:", [round(rail_stress(x) / 1e6) for x in (100, 125)])
    print("Clearance mm:", {k: round(v * 1e3, 1) for k, v in fit().items()})
    print("Extension:", {k: round(v, 3) for k, v in extension().items()})
    print(f"Tips over at friction {tip_over_mu():.2f} down, {tip_over_mu(extended=False):.2f} closed; "
          f"full fuel {tip_over_mu(3.0):.2f} down")
    items = mass_items()
    print(f"Mass {sum(k for _, k in items):.2f} kg:", ", ".join(f"{n} {k:.2f}" for n, k in items))
    for s in (0.5, 1.0, 1.5):
        print(f"Drop rig, {s} m/s sink:", {k: round(v, 3) for k, v in drop_rig(s).items()})


if __name__ == "__main__":
    main()
