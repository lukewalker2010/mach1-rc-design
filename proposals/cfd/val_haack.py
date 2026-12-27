import sys, numpy as np
from axi_mesh import *
from su2cfg import *

# NASA TN D-3163 table I(a), l/dmax 13, Abase/Amax .532 (inches)
T = """0 0 .1 .042 .2 .071 .3 .097 .4 .12 .5 .142 .6 .163 .7 .182 .8 .201 .9 .219 1 .237 1.5 .318 2 .391 3 .519 4 .631 5 .731 6 .82 7 .901 8 .974 9 1.039 10 1.099 11 1.151 12 1.197 13 1.238 14 1.274 15 1.305 16 1.33 17 1.35 18 1.366 19 1.377 20 1.383 21 1.385 22 1.382 23 1.375 24 1.363 25 1.348 26 1.328 27 1.304 28 1.277 29 1.246 30 1.212 31 1.176 32 1.138 33 1.099 33.5 1.08 34 1.062 34.5 1.045 35 1.03 35.5 1.017 36 1.01""".split()
x, r = np.array(T[::2], float), np.array(T[1::2], float)

# fit the smooth area law rather than 3-decimal ordinates: slender-body Haack form a*theta-terms by least squares
L = 36.0
th = np.arccos(1 - 2 * x / L)
A = np.pi * r**2
B = np.stack([th - np.sin(2 * th) / 2, np.sin(th) ** 3, np.sin(th) ** 3 * np.cos(th)], 1)  # base area + volume terms
c, *_ = np.linalg.lstsq(B, A, rcond=None)
fit = np.sqrt(np.maximum(B @ c, 0) / np.pi)
if __name__ == "__main__":
    print("fit max err in", abs(fit - r).max())


def R(t):
    a = np.arccos(np.clip(1 - 2 * t / L, -1, 1))
    return float(
        np.sqrt(
            max(c[0] * (a - np.sin(2 * a) / 2) + c[1] * np.sin(a) ** 3 + c[2] * np.sin(a) ** 3 * np.cos(a), 0) / np.pi
        )
    )


if __name__ == "__main__":
    M = float(sys.argv[1])
    n = int(sys.argv[2])
    far = float(sys.argv[3]) if len(sys.argv) > 3 else 20
    d = f"runs/haack_M{M}_n{n}_f{far:g}"
    import os

    os.makedirs(d, exist_ok=True)
    s = 0.0254
    N = closed_nose(d + "/mesh.su2", x * s, lambda t: R(t / s) * s, L * s, nbody=n, nrad=int(n * 0.6), far=far)
    bc = "MARKER_FAR= ( far, out )\n"
    rc = run(
        d,
        config(
            "mesh.su2",
            M,
            bcs=bc,
            L=L * s,
            Aref=np.pi * (1.385 * s) ** 2,
            iters=int(sys.argv[4]) if len(sys.argv) > 4 else 800,
        ),
    )
    print(d, N, rc)
    import compare_haack as h

    print("CDw", h.cd(*h.load(d, M)))
    os.system(f"grep '|' {d}/log.txt | tail -5 | head -2")
