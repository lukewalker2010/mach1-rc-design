"""CAD for the 110 mm afterburner candidate (46). PROPOSAL, not a release.

All dimensions come from tools/ab_candidate.Geometry, so CAD and analysis
cannot drift. Writes one STEP per part and a multi-solid assembly compound
(parts are NOT fused, so real interferences stay visible), then checks solid
validity, extents, pairwise interference and mass.
Run in the pinned CadQuery env (AGENTS 5):
  python proposals/propulsion/ab_candidate/gen_ab_step.py
"""
import math
import sys
from itertools import combinations
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tools.ab_candidate import G as g  # noqa: E402

RHO = 8440e-9        # kg/mm3, Inconel 625 for every hot part
N_BOLT, BOLT_D = 12, 3.2
CAD_ROWS = 2         # cooling rows modelled; abc_cooling_holes.csv lists them all
RI = g.shell_id / 2
RO = g.shell_od / 2
LI = g.bore / 2
LO = LI + g.liner_t
ZB, ZN, ZL = g.burner_end, g.neck_z, g.total_len
RP = g.pipe_d / 2              # straight tailpipe behind the cone
RS = g.exit_od / 2             # shell outside radius there
ZR = ZL - g.ring_len          # throat ring starts here
FL_R = RI + 4.6               # flange outer radius, inside the 133 mm envelope


def rev(pts):
    """Solid of revolution from (r, z) points about the z axis."""
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))


def polar(n, r, d, z0, h, start=0.0):
    """n axial holes as one cutter."""
    return (cq.Workplane("XY").workplane(offset=z0)
            .polarArray(r, start, 360, n).circle(d / 2).extrude(h))


def radial(d, r0, r1, z, ang):
    return (cq.Workplane("YZ").workplane(offset=r0).center(0, z).circle(d / 2)
            .extrude(r1 - r0).rotate((0, 0, 0), (0, 0, 1), ang))


def diffuser():
    ri0, t, L = g.inlet_d / 2, .5, g.diffuser_len
    body = rev([(ri0, 0), (RI, L), (RI + t, L), (ri0 + t, 0)])
    body = body.union(rev([(ri0, 0), (ri0 + 8, 0), (ri0 + 8, 2), (ri0, 2)]))
    body = body.union(rev([(RI, L - 1.5), (FL_R, L - 1.5), (FL_R, L), (RI, L)]))
    body = body.cut(polar(N_BOLT, ri0 + 5, BOLT_D, -1, 4))
    # spray-bar and gutter-arm sockets
    for i in range(g.bars):
        body = body.cut(radial(g.bar_od + .1, 30, 80, g.spray_z, 360 / g.bars * i))
    for i in range(g.arms):
        body = body.cut(radial(3.1, 50, 80, g.gutter_z - 14, 45 + 360 / g.arms * i))
    return body


def spray():
    """Manifold ring outside the duct with bars and tangential orifices."""
    rd = g.diffuser_d(g.spray_z) / 2
    rm = rd + 6.0
    def square(h):        # square-section ring: two machined halves, brazed
        z = g.spray_z
        return rev([(rm - h, z - h), (rm + h, z - h), (rm + h, z + h), (rm - h, z + h)])
    ring, bore = square(2.5), square(1.9)
    tip = 15.0
    for i in range(g.bars):
        ring = ring.union(radial(g.bar_od, tip, rm, g.spray_z, 360 / g.bars * i))
    inner = bore
    for i in range(g.bars):
        a = 360 / g.bars * i
        inner = inner.union(radial(1.5, tip + 1, rm, g.spray_z, a))
    ring = ring.cut(inner)
    for i in range(g.bars):
        a = 360 / g.bars * i
        for r in (24.0, 31.0, 38.0)[:g.holes_per_bar]:
            h = (cq.Workplane("XZ", origin=(r, 0, g.spray_z)).circle(g.hole_d / 2).extrude(2.0)
                 .rotate((0, 0, 0), (0, 0, 1), a))
            ring = ring.cut(h)
    feed = radial(4.0, rm + 1.5, rm + 7, g.spray_z, 30).cut(radial(2.6, rm + 1, rm + 8, g.spray_z, 30))
    return ring.union(feed).cut(radial(2.6, rm, rm + 8, g.spray_z, 30))


def gutter():
    L, w, t, r, z1 = g.gutter_len, g.gutter_w, g.gutter_t, g.gutter_r, g.gutter_z
    ti = t / math.cos(math.radians(g.gutter_deg / 2))
    apex_in = z1 - (w / 2 - ti) / math.tan(math.radians(g.gutter_deg / 2))
    body = rev([(r, z1 - L), (r + w / 2, z1), (r + w / 2 - ti, z1), (r, apex_in), (r - w / 2 + ti, z1), (r - w / 2, z1)])
    for i in range(g.arms):
        a = 45 + 360 / g.arms * i
        z = z1 - 14
        r0, r1 = r + 2.6, g.diffuser_d(z) / 2 - .8        # .8 mm radial growth gap
        arm = cq.Workplane("XY").box(r1 - r0, g.arm_w, 9, centered=(False, True, True)).translate((r0, 0, z))
        arm = arm.rotate((0, 0, 0), (0, 0, 1), a)
        pin = radial(3.0, r1 - 6, RI + 6, z, a)
        body = body.union(arm).union(pin)
    return body


def liner():
    z0 = g.diffuser_len + 1.0
    zt = ZR + g.engage          # slides inside the socket of the throat ring
    t = g.liner_t
    body = rev([(LI, z0), (LI, ZB), (RP, ZN), (RP, zt), (RP + t, zt), (RP + t, ZN), (LO, ZB), (LO, z0)])
    # three rows of stand-off pads; they do not touch the shell when cold
    pads = None
    for z in (z0 + 40, (z0 + ZB) / 2, ZB - 40):
        for i in range(6):
            p = radial(5, LI + .1, RI - .3, z, 60 * i + 15)
            pads = p if pads is None else pads.add(p)
    body = body.union(pads.combine())
    # one fixed point: tabs on the front edge, captured by the shell joint
    for i in range(6):
        tab = (cq.Workplane("XY").box(RI - LI - .4, 6, 1.0, centered=(False, True, False))
               .translate((LI + .1, 0, z0)).rotate((0, 0, 0), (0, 0, 1), 60 * i + 45))
        body = body.union(tab)
    tools = []
    step = (ZB - 25 - (z0 + 12)) / (g.cool_rows - 1)
    for k in range(CAD_ROWS):
        z = z0 + 12 + k * step
        for i in range(g.cool_per_row // 2):     # through-cuts make two holes
            a = 360 / g.cool_per_row * (i + .5 * (k % 2))
            c = cq.Workplane("YZ").workplane(offset=-LO - 2).center(0, z).circle(g.cool_d / 2).extrude(2 * LO + 4)
            tools.append(c.rotate((0, 0, 0), (0, 0, 1), a).val())
    body = cq.Workplane(obj=body.val().cut(*tools))
    # igniter access just behind the gutter
    return body.cut(radial(13, 40, 70, g.gutter_z + 22, 0))


def shell():
    z0, t = g.diffuser_len, g.shell_t
    body = rev([(RI, z0), (RI, ZB), (RS - t, ZN), (RS - t, ZR), (RS, ZR), (RS, ZN), (RI + t, ZB), (RI + t, z0)])
    body = body.union(rev([(RI, z0), (FL_R, z0), (FL_R, z0 + 1.5), (RI, z0 + 1.5)]))
    # six radial screws hold the throat ring; no room for a flange inside the tail
    for i in range(6):
        body = body.cut(radial(2.1, RS - 2, RS + 2, ZR - 4, 60 * i))
    for ang in LINK_ANG:         # pin lugs for the rear support links
        lug = cq.Workplane("XY").box(2.1, 6, 6, centered=(False, True, True)).translate((RO - .2, 0, LINK_Z))
        pin = cq.Workplane("YZ").workplane(offset=RO + 1.5).center(0, LINK_Z).circle(.95).extrude(4.0)
        body = body.union(lug.union(pin).rotate((0, 0, 0), (0, 0, 1), ang))
    boss = radial(16, RI - .2, RI + 5, g.gutter_z + 22, 0)
    body = body.union(boss.cut(cq.Workplane("XY").circle(RI).extrude(ZL)))
    return body.cut(radial(10, 40, 80, g.gutter_z + 22, 0))


def throat_ring(d=None):
    """One piece: sleeve over the shell end, parallel socket for the sliding
    liner, then the convergent throat. Annulus gas leaves through the slip gap."""
    d = d or g.throat_d
    t = .6
    ri = RP + g.liner_t + g.slip_gap
    zs = ZR + g.socket_len
    ring = rev([(ri, ZR), (ri, zs), (d / 2, ZL - 4), (d / 2, ZL), (d / 2 + t, ZL), (d / 2 + t, ZL - 4), (ri + t, zs), (ri + t, ZR)])
    so = RS + .5
    ring = ring.union(rev([(ri, ZR), (so, ZR), (so, ZR + 1.0), (ri, ZR + 1.0)]))
    ring = ring.union(rev([(RS + .05, ZR - 8), (so, ZR - 8), (so, ZR + 1.0), (RS + .05, ZR + 1.0)]))
    for i in range(6):
        ring = ring.cut(radial(2.1, RS - 2, RS + 2, ZR - 4, 60 * i))
    return ring


INS_T = 3.0                    # microporous insulation, 48
LINK_Z, LINK_L, LINK_D = 655.0, 36.0, 2.2
LINK_R = RO + 3.6              # pin radius on the shell lugs
LINK_ANG = (35, 125, 205)      # clear of the control rods at 0, 90 and 270 deg


def insulation():
    """Slatted microporous wrap with its outer foil, drawn as one solid."""
    z0, z1, t = g.diffuser_len + 3.0, ZR - 10.0, INS_T
    a = rev([(RO + .1, z0), (RO + .1, ZB), (RS + .1, ZN), (RS + .1, z1), (RS + .1 + t, z1), (RS + .1 + t, ZN), (RO + .1 + t, ZB), (RO + .1 + t, z0)])
    a = a.cut(radial(18, 40, 80, g.gutter_z + 22, 0))
    for ang in LINK_ANG:         # clearance windows for the lugs
        a = a.cut(cq.Workplane("XY").box(20, 24, 13, centered=(False, False, True)).translate((RO - 4, -4.5, LINK_Z + 1)).rotate((0, 0, 0), (0, 0, 1), ang))
    return a


def links():
    """Three tangential rods from shell lugs to lugs on the frame at station
    2280. Drawn cold, leaning aft by half of the axial growth there."""
    out = None
    half = 5.0
    for ang in LINK_ANG:
        v = cq.Vector(0, LINK_L, half)
        rod = cq.Workplane(obj=cq.Solid.makeCylinder(LINK_D / 2, v.Length, cq.Vector(LINK_R, 0, LINK_Z), v))
        eye = lambda y, z: cq.Workplane("YZ").workplane(offset=LINK_R - 1.25).center(y, z).circle(3).extrude(2.5)          # 2.5 mm flat eye, drilled for a 1.9 mm pin
        one = rod.union(eye(0, LINK_Z)).union(eye(LINK_L, LINK_Z + half)).cut(
            cq.Workplane("YZ").workplane(offset=LINK_R - 3).center(0, LINK_Z).circle(1).extrude(6)).cut(
            cq.Workplane("YZ").workplane(offset=LINK_R - 3).center(LINK_L, LINK_Z + half).circle(1).extrude(6))
        one = one.rotate((0, 0, 0), (0, 0, 1), ang)
        out = one if out is None else out.add(one)
    return out


def write_hole_table():
    z0 = g.diffuser_len + 1.0
    step = (ZB - 25 - (z0 + 12)) / (g.cool_rows - 1)
    rows = ["row,z_mm,holes,hole_d_mm,first_hole_deg,pitch_deg"]
    for k in range(g.cool_rows):
        p = 360 / g.cool_per_row
        rows.append(f"{k+1},{z0+12+k*step:.2f},{g.cool_per_row},{g.cool_d},{90+p*.5*(k%2):.2f},{p:.2f}")
    for k in range(g.pipe_rows):      # film rows along the straight tailpipe
        z = g.neck_z + 5 + k * (ZR - 25 - g.neck_z) / (g.pipe_rows - 1)
        rows.append(f"{g.cool_rows+k+1},{z:.2f},{g.cool_per_row},{g.pipe_hole_d},{90+p*.5*(k%2):.2f},{p:.2f}")
    (HERE / "abc_cooling_holes.csv").write_text("\n".join(rows) + "\n")


PARTS = {"diffuser": diffuser, "spray_ring": spray, "gutter": gutter,
         "liner": liner, "shell": shell, "throat_ring_88": throat_ring, "insulation": insulation, "links": links}
COUNT = {"links": 3}
RHO_OF = {"insulation": 240e-9 + 8440e-9 * .05 / INS_T}   # slatted panel plus 0.05 mm foil


def main():
    built, ok, total = {}, True, 0.0
    write_hole_table()
    for name, fn in PARTS.items():
        w = fn()
        shape = cq.Compound.makeCompound(w.vals()) if name in COUNT else w.combine().val() if len(w.vals()) > 1 else w.val()
        solids = shape.Solids()
        bb = shape.BoundingBox()
        m = shape.Volume() * RHO_OF.get(name, RHO)
        total += m
        good = len(solids) == COUNT.get(name, 1) and shape.isValid() and shape.Volume() > 1
        ok &= good
        cq.exporters.export(cq.Workplane(obj=shape), str(HERE / f"abc_{name}.step"))
        built[name] = shape
        print(f"{'PASS' if good else 'FAIL'} {name:15s} solids={len(solids)} valid={shape.isValid()} "
              f"z={bb.zmin:.1f}..{bb.zmax:.1f} rmax={max(bb.xmax, bb.ymax):.1f} mass={m:.3f} kg", flush=True)
    for a, b in combinations(built, 2):
        v = sum(s.Volume() for s in built[a].intersect(built[b]).Solids())
        if v > .5:
            ok = False
            print(f"FAIL interference {a} / {b}: {v:.1f} mm3")
    cq.exporters.export(cq.Workplane(obj=cq.Compound.makeCompound(list(built.values()))), str(HERE / "abc_assembly.step"))
    w = {k: s.Volume() * RHO_OF.get(k, RHO) for k, s in built.items()}
    zc = sum(w[k] * s.Center().z for k, s in built.items()) / sum(w.values())
    print(f"total {total:.3f} kg (no fasteners, igniter, lines), centroid z {zc:.0f} mm")
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
