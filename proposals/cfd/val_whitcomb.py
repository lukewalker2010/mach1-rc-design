"""NACA Report 1273 unswept-wing models, inches to metres."""

import sys, os
from mesh3d import build

s = 0.0254
NOSE = [
    (0, 0),
    (0.225, 0.104),
    (0.338, 0.134),
    (0.563, 0.193),
    (1.125, 0.325),
    (2.25, 0.542),
    (3.375, 0.726),
    (4.5, 0.887),
    (6.75, 1.167),
    (9, 1.391),
    (11.25, 1.559),
    (13.5, 1.683),
    (15.75, 1.770),
    (18, 1.828),
    (20.25, 1.864),
    (22.5, 1.875),
]
IND = [
    (24, 1.875),
    (24.5, 1.857),
    (25, 1.807),
    (25.5, 1.720),
    (26, 1.622),
    (26.5, 1.521),
    (27, 1.476),
    (27.5, 1.470),
    (28, 1.487),
    (28.5, 1.533),
    (29, 1.580),
    (29.5, 1.642),
    (30, 1.664),
    (30.5, 1.710),
    (31, 1.743),
    (31.5, 1.773),
    (32, 1.812),
    (32.5, 1.837),
    (33, 1.856),
    (33.5, 1.868),
    (34, 1.875),
]


def case(kind, f):
    pts = NOSE + (IND if kind == "indent" else []) + [(43, 1.875)]
    br = [len(NOSE) - 1] + ([len(NOSE) + len(IND) - 1] if kind == "indent" else [])
    if kind == "indent":
        br = [len(NOSE) - 1, len(NOSE), len(NOSE) + len(IND) - 1]
    b = dict(x=[p[0] * s for p in pts], r=[p[1] * s for p in pts], breaks=br)
    y1 = 11.7
    pan = [
        dict(
            name="wing",
            s0=0.0,
            s1=y1 * s,
            xle0=23.5 * s,
            c0=12 * s,
            xle1=(26.5 - 0.25 * 12 * (1 - y1 / 12)) * s,
            c1=12 * (1 - y1 / 12) * s,
            z=0.0,
            tc=0.04,
            xm=0.4,
        )
    ]
    return dict(
        body=b,
        panels=pan if kind != "body" else [],
        far=10.0,
        size=dict(body=0.006 * f, wing=0.004 * f, edge=0.0022 * f, nose=0.002 * f, growth=0.12),
    )


if __name__ == "__main__":
    kind, f = sys.argv[1], float(sys.argv[2])
    d = f"runs/whit_{kind}_{f:g}"
    os.makedirs(d, exist_ok=True)
    build(case(kind, f), d + "/mesh.su2")
