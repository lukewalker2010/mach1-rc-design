#!/usr/bin/env python3
"""Copy what drag and thrust need from the airframe layout into layout_snapshot.json.

The airframe layout and this work sit on separate branches until both merge, so
the performance tool reads a snapshot. Refresh it whenever the layout changes:

    python3 proposals/propulsion/snapshot_layout.py --repo <checkout with
        tools/integrated_layout.py> --label <commit>
"""
import argparse
import json
import math
import sys
from pathlib import Path

OUT = Path(__file__).with_name("layout_snapshot.json")
STEP = .010


def case(il, c):
    body, L, st, fn = il.Body(c["knots"]), c["length"], c["stab"], c["fin"]
    xs = [min(i * STEP, L) for i in range(round(L / STEP) + 1)]
    y0 = .8 * body.radius(c["box_x"])
    exposed = il.S_W - 2 * y0 * (il.WING_ROOT_CHORD_M + (il.WING_TIP_CHORD_M - il.WING_ROOT_CHORD_M) * y0 / il.B)
    sp, hub, dr = il.SPINE, il.HUB, il.DROGUE
    # added skin: side walls only, as in the layout tool
    wet = (6 * sp["height"] * (sp["x1"] - sp["x0"]) + 2.8 * hub["half_len"] * hub["width"]
           + 2 * dr["height"] * (dr["x1"] - dr["x0"]) + sum(4 * p["height"] * p["half_len"] for p in il.PADS))
    fair = [il.fairing_area(c, x) + il.pad_area(c, x) for x in xs]
    return dict(length=L, inlet_d=c["lip_d"], radius_m=[round(body.radius(x), 6) for x in xs],
                wing_tail_m2=[round(il.appendage_area(c, x) - f, 8) for x, f in zip(xs, fair)],
                fairings_m2=[round(f, 8) for f in fair],
                fairing_wet_m2=round(wet, 5), drogue_base_m2=round(dr["end"] * dr["width"] * dr["height"], 6),
                wing_s=il.S_W, wing_s_exposed=round(exposed, 5), wing_mac=round(il.WING_MAC_M, 5), wing_span=round(il.B, 5),
                tail_s=round(st["area"] + fn["area"], 5), tail_mac=.13, mass=round(il.cg_sweep(c)["full_kg"], 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.repo) / "tools"))
    import integrated_layout as il
    import integrated_layout_search as search
    cases = dict(layout=case(il, il.candidate()))
    # Trades re-optimised by the airframe search. Compare them with search_base only.
    for name, k in (("search_base", {}), ("wing_018", dict(wing=.18)), ("closure_250", dict(closure=.250))):
        w = k.get("wing", .14)
        c = search.size(**k)["c"]
        keep = {n: getattr(il, n) for n in search.WING_KEYS + ("S_W",)}
        cone = dict(il.AB)
        try:
            for n in search.WING_KEYS:
                setattr(il, n, keep[n] * math.sqrt(w / keep["S_W"]))
            il.S_W = w
            il.AB.update(length=.675 + k.get("closure", .300), cone=k.get("closure", .300))
            cases[name] = case(il, c)
        finally:
            il.AB.clear(); il.AB.update(cone)
            for n, v in keep.items():
                setattr(il, n, v)
    OUT.write_text(json.dumps(dict(source=a.label, step_m=STEP, cases=cases)) + "\n")
    print({n: (c["mass"], c["wing_s_exposed"]) for n, c in cases.items()})


if __name__ == "__main__":
    main()
