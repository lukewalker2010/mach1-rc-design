"""Tail drive, fuselage bending, trim and nose-boom screens for doc 41.

Reads the layout from tools/integrated_layout.py. Closed-form screening only:
material values and load coefficients marked ASSUMED need evidence. Loads are
limit values; ULT is the 1.5 factor between INTERFACES s3's 4g and 6g.

    python3 tools/airframe_loads.py
"""
import math

if __package__:
    from . import integrated_layout as il
else:
    import integrated_layout as il

G = 9.81
N_LIMIT, ULT = 4.0, 1.5
Q_MAX = 0.7 * il.isa(3048)[1] * 1.10 ** 2
CN_TAIL = 0.26        # 5 deg at 3 per rad, ASSUMED
E_TI, E_CFRP = 110e9, 45e9          # ASSUMED; quasi-isotropic laminate
A_TI, A_CFRP = 8.6e-6, 3.0e-6       # expansion per K, ASSUMED
T_FWD, T_AFT = 0.0007, 0.0004       # skins used in the mass table
ROD = dict(od=0.005, wall=0.0005, guide=0.20, horn=0.025)


def tail_drive(c):
    """Per-side stabilator: hinge moment, servo margin, spindle and rod."""
    st = c["stab"]
    load = Q_MAX * CN_TAIL * st["area"] / 2
    mac = il.stab_mac(c)
    # lift centre 0.25c subsonic, 0.45c supersonic; spindle at 0.35c
    hinge = 0.10 * mac * load
    arm = st["semi"] * (1 + 2 * il.TAIL_TAPER) / (3 * (1 + il.TAIL_TAPER)) + (il.HUB["width"] + il.HUB["sunk"]) / 2
    root = load * arm
    d = il.HUB["spindle"]
    od, idia = ROD["od"], ROD["od"] - 2 * ROD["wall"]
    area, inertia = math.pi / 4 * (od ** 2 - idia ** 2), math.pi / 64 * (od ** 4 - idia ** 4)
    length = il.hinge_x(c) - c["box_x"]
    force = hinge / ROD["horn"]
    twist = E_TI * area / length * ROD["horn"] ** 2           # N m/rad at the tail
    kg = 0.10 * st["area"] / 0.01543 / 2
    polar = kg * (0.29 * mac) ** 2                            # near-uniform plate plus offset, ASSUMED
    # titanium rod 80 K warmer beside the burner (doc 48: about 360 K in flight), 50 K warmer
    # beside the engine; carbon skin forward, titanium skin 50 K warmer aft. ASSUMED
    split = il.TI_FROM - c["box_x"]
    growth = A_TI * (50 * split + 80 * (length - split)) - 50 * (A_CFRP * split + A_TI * (length - split))
    return dict(side_load_n=load, hinge_nm=hinge, servo_stall_ratio=il.SERVO["stall_nm"] / hinge,
                root_moment_nm=root, spindle_ult_mpa=ULT * root * 32 / (math.pi * d ** 3) / 1e6,
                bearing_n=root / il.HUB["bearing_span"], rod_force_n=force,
                rod_buckling_ratio=math.pi ** 2 * E_TI * inertia / ROD["guide"] ** 2 / force,
                rod_mode_hz=math.sqrt(twist / polar) / (2 * math.pi),
                thermal_offset_deg=math.degrees(growth / ROD["horn"]))


def rudder(c, deg=5.0):
    """Two-dimensional linear supersonic flap pressure at M1.1: an upper bound."""
    f = c["fin"]
    area = c["rudder_frac"] * f["area"]
    chord = area / f["height"]
    dcp = 4 * math.radians(deg) / math.sqrt(1.1 ** 2 - 1)
    hinge = Q_MAX * dcp * area * chord / 2
    return dict(hinge_nm=hinge, servo_stall_ratio=il.SERVO["stall_nm"] / hinge)


def fuselage_bending(c):
    """Inertia bending about the wing box at limit load, plus the tail load aft.
    Wall treated as a thin tube; hatches, joints and local loads not covered."""
    body, s = il.Body(c["knots"]), il.stations(c)
    rows = il.mass_rows(c)
    fuel = (c["fuel_kg"], il.cg_sweep(c)["fuel_x"])
    items = [(m, x) for m, x, *_ in rows.values()] + [fuel]
    tail = 2 * tail_drive(c)["side_load_n"]
    out = {}
    for name, x, t, e, aft in (("ahead of box", s["box_front"], T_FWD, E_CFRP, False),
                               ("behind box", s["box_aft"], T_FWD, E_CFRP, True),
                               ("carbon to titanium skin joint", il.TI_FROM, T_AFT, E_TI, True)):
        m = N_LIMIT * G * sum(k * abs(xi - x) for k, xi in items if (xi > x) == aft)
        if aft:
            m += tail * (il.hinge_x(c) - x)
        r = body.radius(x)
        knock = 1 - 0.901 * (1 - math.exp(-math.sqrt(r / t) / 16)) if r / t > 0 else 1  # NASA SP-8007, axial
        out[name] = dict(limit_nm=m, ult_mpa=ULT * m / (math.pi * r * r * t) / 1e6,
                         buckling_mpa=0.6 * knock * e * t / r / 1e6)
    return out


def landing_trim(c, cl=1.0):
    """Stabilator lift coefficient that holds wing CL at the aft CG, low speed."""
    g = il.cg_sweep(c)
    np_ = il.neutral_point(c, 0.15)["np"]
    st = c["stab"]
    d = 2 * il.Body(c["knots"]).radius(c["stab_x"])
    carry = (1 + d / (d + 2 * st["semi"])) ** 2
    moment = cl * (np_ - min(g["empty_cg"], g["full_cg"]))
    return moment * il.S_W / (carry * 0.95 * st["area"] * (c["stab_x"] - g["empty_cg"]))


def manoeuvre_tail(c, n=N_LIMIT, mach=1.05, np_x=1.333):
    """Stabilator lift coefficient and moment share to hold n g at the forward CG.
    np_x is the simulated neutral point at Mach 1.05 (doc 49 s6)."""
    g, st = il.cg_sweep(c), c["stab"]
    q = 0.7 * il.isa(3048)[1] * mach ** 2
    lift = n * g["full_kg"] * G
    force = lift * (np_x - g["full_cg"]) / (c["stab_x"] - g["full_cg"])
    return dict(tail_n=force, tail_cl=force / (q * st["area"]), wing_cl=lift / (q * il.S_W))


def ground_attitude(c, cl=1.0):
    """Nose-up angle needed for CL, and the angle at which each part would touch.
    Straight line from the rear belly pad to the lowest point behind it."""
    body, pad = il.Body(c["knots"]), il.PADS[1]
    a = math.degrees(cl / il.neutral_point(c, 0.15)["cl_alpha"])
    z0 = body.radius(pad["x"]) + pad["height"]
    xs = [pad["x"] + 0.2 + (c["length"] - pad["x"] - 0.2) * i / 40 for i in range(41)]
    tail = min(math.degrees(math.atan((z0 - body.radius(x)) / (x - pad["x"]))) for x in xs)
    low = -il.box_z(c) + 0.004
    return dict(alpha_deg=a, tail_strike_deg=tail, wing_tip_roll_deg=math.degrees(math.atan((z0 - low) / (il.B / 2))))


def boom_mode(e=120e9, rho=1600.0, wall=0.001):
    """First bending mode of the nose boom as a plain cantilever tube."""
    od = il.BOOM["od"]
    idia = od - 2 * wall
    ei = e * math.pi / 64 * (od ** 4 - idia ** 4)
    m = rho * math.pi / 4 * (od ** 2 - idia ** 2) + 0.015 / il.BOOM["ahead"]  # 15 g tip head spread out
    return 0.5596 * math.sqrt(ei / (m * il.BOOM["ahead"] ** 4))


def main():
    c = il.candidate()
    for title, d in (("Stabilator drive, each side, M1.1 3048 m", tail_drive(c)), ("Rudder, 5 deg at M1.1", rudder(c))):
        print(title)
        for k, v in d.items():
            print(f"  {k:24s} {v:9.2f}")
    print("Fuselage bending, 4g limit and tail load, ultimate stress against shell buckling")
    for k, v in fuselage_bending(c).items():
        print(f"  {k:28s} {v['limit_nm']:6.0f} N m  {v['ult_mpa']:6.1f} MPa of {v['buckling_mpa']:6.1f} MPa")
    print(f"Stabilator CL to hold wing CL 1.0 at landing: {landing_trim(c):.2f}")
    print("4g at Mach 1.05", {k: round(v, 2) for k, v in manoeuvre_tail(c).items()})
    print("Ground attitude", {k: round(v, 1) for k, v in ground_attitude(c).items()})
    print(f"Nose boom first mode: {boom_mode():.0f} Hz")


if __name__ == "__main__":
    main()
