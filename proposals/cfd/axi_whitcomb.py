"""Axisymmetric Euler reference for Report 1273 bodies: basic body and the body of
revolution with the same area distribution as unswept wing + body (its table II)."""

import sys, os
from axi_mesh import *
from su2cfg import *
from post import *
from val_whitcomb import NOSE, s

EQ = [
    (23.5, 1.875),
    (24.5, 1.892),
    (25, 1.939),
    (25.5, 2.012),
    (26, 2.087),
    (26.5, 2.155),
    (27, 2.182),
    (27.5, 2.185),
    (28, 2.174),
    (28.5, 2.145),
    (29, 2.113),
    (29.5, 2.086),
    (30, 2.054),
    (30.5, 2.019),
    (31, 1.992),
    (31.5, 1.968),
    (32, 1.934),
    (32.5, 1.911),
    (33, 1.894),
    (33.5, 1.882),
    (34, 1.875),
]
from scipy.interpolate import CubicSpline


def shape(kind):
    n = np.array(NOSE)
    A = CubicSpline(np.sqrt(n[:, 0]), n[:, 1])
    e = np.array(EQ)
    E = CubicSpline(e[:, 0], e[:, 1], bc_type="clamped")

    def r(x):
        if x <= 22.5:
            return float(A(np.sqrt(max(x, 0))))
        if kind == "equiv" and 23.5 < x < 34:
            return float(E(x))
        return 1.875

    return r


if __name__ == "__main__":
    kind, M, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    r = shape(kind)
    d = f"runs/axw_{kind}_n{n}_M{M}"
    os.makedirs(d, exist_ok=True)
    L = 43 * s
    closed_nose(d + "/mesh.su2", np.array([0, L]), lambda t: r(t / s) * s, L, nbody=n, nrad=int(n * 0.6))
    run(d, config("mesh.su2", M, bcs="MARKER_FAR= ( far, out )\n", L=L, Aref=0.09290304, iters=700))
    q = surf(d + "/surface.csv")
    o = np.argsort(q["x"])
    x, y, c = q["x"][o], q["y"][o], cp(q, M)[o]
    print(d, "CD(1ft2) %.5f" % (np.sum((c[1:] + c[:-1]) / 2 * np.diff(np.pi * y**2)) / 0.09290304))
    os.system(f"grep -E '\\| +[0-9]+\\|' {d}/log.txt | tail -1")
