"""The integrated layout (doc 41, PR 4) as a mesh case. Geometry comes from tools/integrated_layout.py.
Set LAYOUT to a checkout that has it; the default is this repository. Runs in 49 used commit 47a41a1."""

import math, sys, os

LAYOUT = os.environ.get("LAYOUT", os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.path.insert(0, LAYOUT + "/tools")
import integrated_layout as il

C = il.candidate()
S = il.stations(C)
BODY = il.Body(C["knots"])
L = C["length"]
P0, T0, G, R = 69680.5, 268.338, 1.4, 287.058
DUCT_LEN, NOZ_R = 0.15, il.AB["throat"] / 2
MDOT = {0.6: 0.7846, 0.9: 0.9542, 0.85: 0.91, 0.95: 0.9940, 1.0: 1.0351, 1.05: 1.0795, 1.1: 1.1265}  # kg/s, doc 47 engine with 1700 K reheat
NPR = {0.6: 1.92, 0.9: 2.50, 0.85: 2.41, 0.95: 2.59, 1.0: 2.69, 1.05: 2.81, 1.1: 2.93}  # nozzle total / ambient, doc 47 model


def duct_r(x):
    return il.duct_ro(C, x) - C["duct_wall"]


def tail_panel(area, height, x_mid, r0, inner, **kw):
    """The layout's tail_cut panel: chord c0 at the body radius r0, extended inward to `inner`."""
    c0 = 2 * area / (height * (1 + il.TAIL_TAPER))
    c1 = il.TAIL_TAPER * c0
    le = x_mid - 0.25 * area / height - 0.45 * height * math.tan(il.TAIL_SWEEP)
    k = (inner - r0) / height
    return dict(
        xle0=le + k * height * math.tan(il.TAIL_SWEEP),
        c0=c0 + k * (c1 - c0),
        s0=inner,
        xle1=le + height * math.tan(il.TAIL_SWEEP),
        c1=c1,
        s1=r0 + height,
        **kw,
    )


def smooth_radius(x, r0=0.0408, rm=0.0963, r1=0.0522, xm=0.55 * L, n=1.8, m=1.8):
    """One smooth maximum, no dip: the doc 44 body law with this layout's end and maximum radii.
    It ignores the engine and afterburner envelopes, so it is a comparison shape only."""
    x = min(max(x, 0.0), L)
    return rm - (rm - r0) * (1 - x / xm) ** n if x < xm else rm - (rm - r1) * ((x - xm) / (L - xm)) ** m


def panels(which=("wing", "stab", "fin")):
    b2 = il.B / 2
    st, fn = C["stab"], C["fin"]
    allp = [
        dict(
            name="wing",
            s0=0.0,
            s1=b2,
            xle0=S["root_le"],
            c0=il.WING_ROOT_CHORD_M,
            xle1=S["root_le"] + b2 * math.tan(il.SWEEP),
            c1=il.WING_TIP_CHORD_M,
            z=il.box_z(C),
            tc=il.TC,
        ),
        tail_panel(
            st["area"] / 2,
            st["semi"],
            C["stab_x"],
            BODY.radius(C["stab_x"] - 0.03),
            0.03,
            name="stab",
            z=0.0,
            tc=il.STAB_TC,
        ),
        tail_panel(
            fn["area"],
            fn["height"],
            C["fin_x"],
            BODY.radius(C["fin_x"]),
            0.05,
            name="fin",
            vertical=True,
            tc=il.FIN_TC,
        ),
    ]
    return [p for p in allp if p["name"] in which]


def lofts():
    """Stabilator hub and drogue housing with the layout's cross-section areas, as elliptic
    fairings on the skin. The 4.5 mm blisters, 3 mm pads and nose boom are left out."""
    h, d, hx = il.HUB, il.DROGUE, il.hinge_x(C)
    out = []
    hw = h["width"]
    xs = [hx + h["half_len"] * t for t in (-0.985, -0.85, -0.6, -0.3, 0, 0.3, 0.6, 0.85, 0.985)]
    # half an ellipse stands proud, so height = width/4*area terms match pi/4*w*h per side
    k = lambda x: max(1e-3, 1 - ((x - hx) / h["half_len"]) ** 2)
    out.append([(x, BODY.radius(x), 0.0, hw * k(x), h["height"] / 2 * max(0.12, k(x) ** 0.5)) for x in xs])
    xs = [d["x0"] + 0.004, 2.23, 2.27, 2.31, 2.36, 2.42, 2.48, 2.54, 2.575, L]
    b = lambda x: il._bump(x, d["x0"], d["x1"], 0.15, 0.04, d["end"])
    sec = lambda x, v: (
        x,
        0.0,
        BODY.radius(x) + 0.4 * v**0.5 * d["height"],
        0.6 * d["width"] * v**0.5,
        0.6 * v**0.5 * d["height"],
    )
    out.append([sec(x, max(0.01, b(x))) for x in xs])  # sits on the skin, clear of the nozzle bore
    return out


def case(f=1.0, which=("wing", "stab", "fin"), radius=BODY.radius, fairings=False, growth=0.12):
    x = [L * i / 130 for i in range(131)]
    body = dict(
        x=x,
        r=[radius(t) for t in x],
        open=True,
        lip_ri=C["lip_d"] / 2,
        duct_len=DUCT_LEN,
        duct_r=duct_r(DUCT_LEN),
        noz_r=NOZ_R,
    )
    return dict(
        body=body,
        panels=panels(which),
        far=26.0,
        lofts=lofts() if fairings else [],
        size=dict(
            body=0.009 * f,
            wing=0.005 * f,
            edge=0.0022 * f,
            lip=0.0012 * f,
            tail=0.003 * f,
            fairing=0.003 * f,
            growth=growth,
        ),
    )


def face_pressure(M, loss=0.0):
    """Static pressure at the duct plane that passes the engine's airflow."""
    Tt = T0 * (1 + 0.2 * M * M)
    pt = P0 * (1 + 0.2 * M * M) ** 3.5 * il.shock_recovery(M) * (1 - loss)
    k = MDOT[M] * math.sqrt(R * Tt / G) / (math.pi * duct_r(DUCT_LEN) ** 2 * pt)
    lo, hi = 0.0, 1.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if m / (1 + 0.2 * m * m) ** 3 < k else (lo, m)
    return pt / (1 + 0.2 * m * m) ** 3.5


def bcs(M, axi=False):
    pj = P0 * NPR[M] / 1.2**3.5
    Tj = 1700 / 1.2
    mj = 1.01
    vj = mj * math.sqrt(G * R * Tj)
    v = f"{vj}, 0.0, 0.0"
    return f"MARKER_FAR= ( far{', out' if axi else ''} )\nMARKER_OUTLET= ( face, {face_pressure(M)} )\nMARKER_SUPERSONIC_INLET= ( jet, {Tj}, {pj}, {v} )\n"


def two_stage(run, config, d, M, start=150, axi=False, **kw):
    """Start at Mach 0.85 so the duct fills subsonically, then restart at M. Started
    directly at M > 1 the duct can lock into an unphysical supersonic branch."""
    fix = lambda t: t.replace("MARKER_PLOTTING= ( wall )", "MARKER_PLOTTING= ( wall, face )").replace(
        "SURFACE_CSV )", "SURFACE_CSV, SURFACE_PARAVIEW )" if kw.get("visc") else "SURFACE_CSV )"
    )
    k = dict(kw, axi=axi, p=P0, T=T0, L=L)
    if start:
        run(d, fix(config("mesh.su2", 0.85, bcs=bcs(0.85, axi), **dict(k, iters=start))))
        os.replace(d + "/log.txt", d + "/log_start.txt")
    return run(d, fix(config("mesh.su2", M, bcs=bcs(M, axi), restart=True, **k)))


if __name__ == "__main__":
    print(S)
    print([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()} for p in panels()])
    print({M: face_pressure(M) for M in MDOT}, NPR)
