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
    p["avionics and battery bay"] = sector(a - 0.06, a + 0.06, ro + 0.001,
                                           lambda x: ro + 0.038, 75)
    p["nose ballast"] = tube(102, 147, (il.duct_ro(C, 0.147) + 0.0003) * MM, 51.0)  # 1.83 kg at 17.6 g/cc
    z = il.box_z(C)
    h = 0.003
    p["wing spar box, straight through"] = cq.Workplane("XY").box(
        C["box_w"] * MM, 0.190 * MM, 2 * h * MM).translate((C["box_x"] * MM, 0, z * MM))
    ch = lambda y: il.WING_ROOT_CHORD_M + (il.WING_TIP_CHORD_M - il.WING_ROOT_CHORD_M) * y / (il.B / 2)
    y0 = 0.0955                       # panels start just outside the spar stub
    for side in (1, -1):
        p[f"wing panel {'right' if side > 0 else 'left'}"] = panel(
            S["root_le"] + y0 * math.tan(il.SWEEP), side * y0, side * il.B / 2, ch(y0), ch(il.B / 2), il.SWEEP, il.TC, z)
    # wheels: 80 mm dia x 30 mm, flat under the duct, either side of the centreline
    wz = -(ro + 0.0005 + 0.015)
    p["main wheel, stowed"] = (cq.Workplane("XY").circle(40).extrude(30)
                               .translate((0.93 * MM, 0, (wz - 0.015) * MM)))
    p["second wheel, stowed"] = p["main wheel, stowed"].translate((90, 0, 0))
    st, fn = C["stab"], C["fin"]
    for name, area, height, xm, tc in (("stabilator", st["area"] / 2, st["semi"], C["stab_x"], 0.06),
                                       ("dorsal fin", fn["area"], fn["height"], C["fin_x"], 0.05)):
        c0 = 2 * area / (height * (1 + il.TAIL_TAPER))
        le = xm - 0.25 * area / height - 0.45 * height * math.tan(il.TAIL_SWEEP)
        rb = max(BODY.radius(min(max(x, 0), C["length"])) for x in grid(le, min(le + c0, C["length"]), 10)) + 0.0005
        s = panel(le, rb, rb + height, c0, il.TAIL_TAPER * c0, il.TAIL_SWEEP, tc, 0)
        if name == "stabilator":
            p["stabilator right"] = s
            p["stabilator left"] = s.mirror("XZ")
        else:
            p[name] = s.rotate((0, 0, 0), (1, 0, 0), 90)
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
