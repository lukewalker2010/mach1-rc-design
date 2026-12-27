"""Integrate 3-D surface pressure from the SU2 mesh and SURFACE_CSV, split by a
user function of triangle centroid. Drag/q for the full aircraft (2 x half model)."""

import numpy as np
from post import surf, cp


def walls(mesh, marks=("wall",)):
    out = {}
    with open(mesh) as f:
        for l in f:
            if l.startswith("MARKER_TAG"):
                k = l.split("=")[1].strip()
                n = int(next(f).split("=")[1])
                if k in marks:
                    out[k] = np.array([next(f).split()[1:4] for _ in range(n)], int)
                else:
                    for _ in range(n):
                        next(f)
    return out


def drag_area(run, M, split=None, p=69692.0, marks=("wall",)):
    s = surf(run + "/surface.csv")
    ids = s["PointID"].astype(int)
    lut = np.zeros(ids.max() + 1, int)
    lut[ids] = np.arange(len(ids))
    t = np.concatenate([lut[v] for v in walls(run + "/mesh.su2", marks).values()])
    X = np.c_[s["x"], s["y"], s["z"]]
    c = cp(s, M, p)
    a, b, d = X[t[:, 0]], X[t[:, 1]], X[t[:, 2]]
    n = 0.5 * np.cross(b - a, d - a)  # orientation fixed below
    f = c[t].mean(1)
    m = (a + b + d) / 3
    # marker faces come in either orientation: point them out of the solid. Wing is horizontal at z = 0
    u = n / np.linalg.norm(n, axis=1)[:, None]
    rr = np.hypot(m[:, 1], m[:, 2])
    radial = (u[:, 1] * m[:, 1] + u[:, 2] * m[:, 2]) / rr
    ref = np.where(np.abs(radial) > 0.5, radial, u[:, 2] * np.sign(m[:, 2]))
    n = n * np.sign(ref)[:, None]
    return dict(cda=-2 * f * n[:, 0], n=n, c=m, X=X, cp=c, t=t, split=None if split is None else split(m, n))
