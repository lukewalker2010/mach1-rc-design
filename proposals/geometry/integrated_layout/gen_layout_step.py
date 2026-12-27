"""Envelope CAD and pairwise interference check for the integrated layout.

Everything is read from tools/integrated_layout.py, so CAD and numbers cannot
drift. These are ENVELOPES for packaging, not parts: engine and afterburner are
their enclosing cylinders, no fasteners, frames or plumbing are modelled.

Run from the repository root with the pinned CadQuery env (AGENTS s5):
    python3 proposals/geometry/integrated_layout/gen_layout_step.py
Exits 1 if any pair overlaps by more than 1 mm3 or any part is not one solid.
"""
import itertools
import math
import sys
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools import integrated_layout as il  # noqa: E402

HERE = Path(__file__).resolve().parent
C = il.candidate()
S = il.stations(C)
BODY = il.Body(C["knots"])
MM = 1000.0


def revolve(profile):
    """Solid of revolution about X from [(x, r_out)] and [(x, r_in)] in mm."""
    outer, inner = profile
    wp = cq.Workplane("XY").moveTo(*inner[0]).lineTo(*outer[0]).spline(outer[1:], includeCurrent=True)
    wp = wp.lineTo(*inner[-1])
    wp = wp.spline(list(reversed(inner))[1:], includeCurrent=True) if len(inner) > 2 else wp.lineTo(*inner[0])
    return wp.close().revolve(360, (0, 0, 0), (1, 0, 0))


def tube(x0, x1, r_in, r_out):
    base = cq.Workplane("YZ").workplane(offset=x0).circle(r_out)
    return (base.circle(r_in) if r_in else base).extrude(x1 - x0)


def grid(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def skin():
    xs = grid(0, C["length"], 52)
    out = [(x * MM, BODY.radius(x) * MM) for x in xs]
    # the lip closes to the duct wall over the first 50 mm; elsewhere a constant skin
    inn = [(x * MM, (BODY.radius(x) - C["skin"]) * MM) for x in xs]
    inn[0] = (0.0, (il.duct_ro(C, 0) + 0.0001) * MM)
    return revolve((out, inn))


def duct():
    x_end = S["engine_front"] - 0.015
    xs = sorted(set(grid(0, 0.35, 7) + [x_end]))
    out = [(x * MM, il.duct_ro(C, x) * MM) for x in xs]
    pts = out + [(x, r - C["duct_wall"] * MM) for x, r in reversed(out)]
    return cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (1, 0, 0))


def sector(x0, x1, r_in, r_of_x, half_deg):
    """Upper-side annular sector, half_deg each side of +Z."""
    xs = grid(x0, x1, 8)
    out = [(x * MM, r_of_x(x) * MM) for x in xs]
    pts = [(x0 * MM, r_in * MM)] + out + [(x1 * MM, r_in * MM)]
    return (cq.Workplane("XZ").polyline(pts).close()
            .revolve(2 * half_deg, (0, 0, 0), (1, 0, 0))
            .rotate((0, 0, 0), (1, 0, 0), -half_deg))


def outside(x0, x1, height, width, angle, n=12, half=None):
    """Faired strip on the skin from x0 to x1, `width` across, turned `angle` deg
    from +Z about the body axis. `half` gives a parabolic pad; else constant height."""
    xs = grid(x0, x1, n)
    low = [(x * MM, BODY.radius(x) * MM + 0.3) for x in xs]
    lift = lambda x: height * (1 - ((2 * x - x0 - x1) / (x1 - x0)) ** 2) if half else height
    top = [(x * MM, BODY.radius(x) * MM + 0.4 + lift(x) * MM) for x in xs]
    return (cq.Workplane("XZ").polyline(low + top[::-1]).close().extrude(width / 2 * MM, both=True)
            .rotate((0, 0, 0), (1, 0, 0), angle))


def inside(x0, x1, gap, height, width, angle, n=16):
    """Strip that follows the inner skin at `gap`, `height` deep, `width` across."""
    xs = grid(x0, x1, n)
    r = [(BODY.radius(x) - C["skin"] - gap) * MM for x in xs]
    pts = [(x * MM, v) for x, v in zip(xs, r)] + [(x * MM, v - height * MM) for x, v in list(zip(xs, r))[::-1]]
    return (cq.Workplane("XZ").polyline(pts).close().extrude(width / 2 * MM, both=True)
            .rotate((0, 0, 0), (1, 0, 0), angle))


def box_on_duct(x, d, angle, lift=0.0):
    """Flat box standing on the duct, height radial, turned `angle` deg from +Z."""
    z0 = il.duct_ro(C, 1.0) + d.get("pad", 0.001) + lift
    return (cq.Workplane("XY").box(d["length"] * MM, d["width"] * MM, d["height"] * MM, centered=(True, True, False))
            .translate((x * MM, 0, z0 * MM)).rotate((0, 0, 0), (1, 0, 0), angle))


def section_wire(x_le, chord, y, z, tc):
    n = 16
    up = [(x_le + chord * i / n, y, z + 2 * tc * chord * (i / n) * (1 - i / n)) for i in range(n + 1)]
    lo = [(x, y, 2 * z - zz) for x, _, zz in up]
    v = lambda ps: [cq.Vector(*p) for p in ps]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(v(up)), cq.Edge.makeSpline(v(list(reversed(lo))))])


def panel(x_le, y0, y1, c0, c1, sweep, tc, z):
    """Lofted panel; chord c0 and leading edge x_le apply at y0."""
    dx = abs(y1 - y0) * math.tan(sweep)
    return cq.Workplane(cq.Solid.makeLoft([
        section_wire(x_le * MM, c0 * MM, y0 * MM, z * MM, tc),
        section_wire((x_le + dx) * MM, c1 * MM, y1 * MM, z * MM, tc)], True))


def build():
    p, env = {}, {}
    p["skin"] = skin()
    p["intake duct"] = duct()
    p["engine envelope 175 mm"] = tube(S["engine_front"] * MM, S["engine_aft"] * MM, 0, il.ENGINE["od"] / 2 * MM)
    burn_end = S["exit"] - il.AB["cone"]
    r0, r1 = il.AB["clear_od"] / 2 * MM, il.AB["exit_od"] / 2 * MM
    prof = [(S["ab_front"] * MM, 0), (S["ab_front"] * MM, r0), (burn_end * MM, r0),
            ((burn_end + 0.130) * MM, r1), (S["exit"] * MM, r1), (S["exit"] * MM, 0)]
    p["afterburner envelope"] = cq.Workplane("XY").polyline(prof).close().revolve(360, (0, 0, 0), (1, 0, 0))
    ro = il.duct_ro(C, 1.0)
    p["fuel tank"] = sector(S["tank_front"], S["tank_aft"], ro + 0.005,
                            lambda x: BODY.radius(x) - C["skin"] - 0.005, 180 * C["tank_sector"])
    a = C["avionics_x"]
    p["autopilot stack"] = box_on_duct(C["autopilot_x"], il.AUTOPILOT, 0)
    p["6S pack"] = box_on_duct(a, il.PACK_6S, 100)
    p["2S packs, receiver, converters"] = sector(a - 0.055, a + 0.055, ro + 0.002, lambda x: ro + 0.030, 40).rotate(
        (0, 0, 0), (1, 0, 0), -110)
    p["afterburner pump and fuel system bay"] = sector(C["pump_x"] - 0.06, C["pump_x"] + 0.06, ro + 0.002,
                                                       lambda x: ro + 0.028, 120)
    p["nose ballast"] = tube(105, 180, (il.duct_ro(C, 0.180) + 0.0003) * MM, 51.2)  # 3.0 kg at 17.6 g/cc
    servo = dict(length=il.SERVO["length"], width=il.SERVO["thick"], height=il.SERVO["height"])
    for name, ang in (("rudder servo", 0), ("stabilator servo left", 90), ("stabilator servo right", -90)):
        p[name] = box_on_duct(C["box_x"], servo, ang)
    z = il.box_z(C)
    h = 0.003
    p["wing spar box, straight through"] = cq.Workplane("XY").box(
        C["box_w"] * MM, 0.190 * MM, 2 * h * MM).translate((C["box_x"] * MM, 0, z * MM))
    ch = lambda y: il.WING_ROOT_CHORD_M + (il.WING_TIP_CHORD_M - il.WING_ROOT_CHORD_M) * y / (il.B / 2)
    y0 = 0.0955                       # panels start just outside the spar stub
    for side in (1, -1):
        p[f"wing panel {'right' if side > 0 else 'left'}"] = panel(
            S["root_le"] + y0 * math.tan(il.SWEEP), side * y0, side * il.B / 2, ch(y0), ch(il.B / 2), il.SWEEP, il.TC, z)
    # rods lie in the ring round the afterburner, with blisters only beside the engine
    hx, hub, rod, dr = il.hinge_x(C), il.HUB, il.SPINE, il.DROGUE
    st, fn = C["stab"], C["fin"]
    for name, area, height, xm, tc in (("stabilator", st["area"] / 2, st["semi"], C["stab_x"], il.STAB_TC),
                                       ("dorsal fin", fn["area"], fn["height"], C["fin_x"], il.FIN_TC)):
        c0 = 2 * area / (height * (1 + il.TAIL_TAPER))
        le = xm - 0.25 * area / height - 0.45 * height * math.tan(il.TAIL_SWEEP)
        if name == "dorsal fin":
            p["rudder rod"] = inside(S["ab_front"] + 0.03, C["fin_x"], 0.0015, 0.006, 0.006, 0)
            p["rudder rod blister"] = outside(rod["x0"], rod["x1"], rod["height"], rod["width"], 0, half=True)
        rb = max(BODY.radius(min(max(x, 0), C["length"])) for x in grid(le, min(le + c0, C["length"]), 10)) + 0.0005
        if name == "stabilator":  # the exposed panel starts outboard of the hub
            rb = max(rb, max(BODY.radius(x) for x in grid(max(le, hx - hub["half_len"]), hx, 10)) + hub["width"] + 0.001)
        s = panel(le, rb, rb + height, c0, il.TAIL_TAPER * c0, il.TAIL_SWEEP, tc, 0)
        if name == "stabilator":
            p["stabilator right"] = s
            p["stabilator left"] = s.mirror("XZ")
        else:
            p[name] = s.rotate((0, 0, 0), (1, 0, 0), 90)
            tail = le + c0 + 0.045  # behind the fin root, clear of the swept tip
            p["drogue housing"] = outside(tail, dr["x1"], dr["height"], dr["width"], 0)
    for side, ang in (("left", 90), ("right", -90)):
        p[f"stabilator rod {side}"] = inside(S["ab_front"] + 0.03, hx - hub["half_len"], 0.0015, 0.006, 0.006, ang)
        p[f"stabilator rod blister {side}"] = outside(rod["x0"], rod["x1"], rod["height"], rod["width"], ang, half=True)
        p[f"stabilator hub inner boss {side}"] = inside(hx - 0.015, hx + 0.015, 0.0020, hub["sunk"] - 0.0020, hub["height"], ang)
        p[f"stabilator hub {side}"] = outside(hx - hub["half_len"], min(hx + hub["half_len"], C["length"]),
                                              hub["width"], hub["height"], ang, half=True)
    for pad, name in zip(il.PADS, ("front belly pad", "rear belly pad", "tail shoe")):
        p[name] = outside(pad["x"] - pad["half_len"], pad["x"] + pad["half_len"], pad["height"], pad["width"], 180, half=True)
    k = il.SKID_BAY
    p["landing skid bay"] = (cq.Workplane("XY").box((k["x1"] - k["x0"]) * MM, k["width"] * MM, k["depth"] * MM, centered=(False, True, False))
                             .translate((k["x0"] * MM, 0, -(ro + 0.002 + k["depth"]) * MM)))
    # three recessed lugs that carry the rear of the burner on links (doc 48)
    for ang in (35, 125, 205):
        p[f"burner link lug {ang}"] = inside(2.270, 2.290, 0.0005, 0.004, 0.014, ang)
    b = il.BOOM
    zb = (BODY.radius(0.0) + b["od"] / 2 + 0.0135) * MM  # clears the swelling nose skin
    p["static boom"] = (cq.Workplane("YZ").workplane(offset=-b["ahead"] * MM).center(0, zb)
                        .circle(b["od"] / 2 * MM).extrude((b["ahead"] + 0.10) * MM))
    return p


# The spar stub passes through a slot in the skin by design.
ALLOWED = {frozenset(("skin", "wing spar box, straight through"))}


def main():
    parts, bad = build(), []
    for k, v in parts.items():
        n, bb = len(v.val().Solids()) if v.val().ShapeType() != "Solid" else 1, v.val().BoundingBox()
        print(f"{k:34s} solids={n} x {bb.xmin:7.1f}..{bb.xmax:7.1f}  y {bb.ymin:6.1f}..{bb.ymax:6.1f}  z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
        if n != 1 or not v.val().isValid():
            bad.append(f"{k}: not one valid solid")
    for (a, pa), (b, pb) in itertools.combinations(parts.items(), 2):
        vol = pa.intersect(pb).val().Volume() if pa.intersect(pb).vals() else 0.0
        if vol > 1.0:
            ok = frozenset((a, b)) in ALLOWED
            print(f"{'slot' if ok else 'CLASH'}: {a} / {b}: {vol:.0f} mm3")
            if not ok:
                bad.append(f"{a} / {b}")
    assy = cq.Assembly(name="integrated_layout_envelopes")
    for k, v in parts.items():
        assy.add(v, name=k.replace(" ", "_").replace(",", ""))
    assy.export(str(HERE / "integrated_layout.step"))
    print("FAIL: " + "; ".join(bad) if bad else f"PASS: {len(parts)} envelopes, no unintended overlap")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
