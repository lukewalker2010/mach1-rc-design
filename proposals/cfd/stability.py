"""Lift, balance point and yaw stiffness from inviscid runs at a small angle.

usage: stability.py NAME F MACH AOA BETA [iters]   run one case and print its loads
       stability.py --table                        rebuild stability.csv from runs/stab_*

NAME is as in run_air.py. A run with sideslip uses the half mesh mirrored to full width. Loads are the
pressure on all the skin and the duct wall back to the engine-side plane, so they include the
force that turns the captured air. Axes: x aft, z up, moments about the nose."""

import csv
import glob
import os
import re
import sys
import time
from itertools import islice

import numpy as np
from aircraft import BODY, G, L, P0, case, two_stage
from budget import outward, read_marks
from mesh3d import build
from post import surf
from run_air import WHICH
from su2cfg import config, run
import integrated_layout as il


def mirror(src, dst):
    """Half mesh plus its reflection in y = 0, sharing the nodes on that plane."""
    with open(src) as f:
        next(f)
        n = int(next(f).split("=")[1])
        tets = np.array(" ".join(islice(f, n)).split(), int).reshape(n, 6)[:, 1:5]
        n = int(next(f).split("=")[1].split()[0])
        pts = np.array(" ".join(islice(f, n)).split(), float).reshape(n, -1)[:, :3]
    marks = read_marks(src, False)
    on_plane = np.zeros(n, bool)
    on_plane[marks["sym"]] = True
    pts[on_plane, 1] = 0.0
    twin = np.arange(n)
    twin[~on_plane] = n + np.arange((~on_plane).sum())
    allp = np.vstack([pts, pts[~on_plane] * [1, -1, 1]])
    allt = np.vstack([tets, twin[tets][:, [0, 2, 1, 3]]])
    with open(dst, "w") as f:
        f.write(f"NDIME= 3\nNELEM= {len(allt)}\n")
        np.savetxt(f, np.c_[np.full(len(allt), 10), allt], fmt="%d")
        f.write(f"NPOIN= {len(allp)}\n")
        np.savetxt(f, allp, fmt="%.12g")
        f.write(f"NMARK= {len(marks) - 1}\n")
        for k, tri in marks.items():
            if k != "sym":
                both = np.vstack([tri, twin[tri][:, ::-1]])
                f.write(f"MARKER_TAG= {k}\nMARKER_ELEMS= {len(both)}\n")
                np.savetxt(f, np.c_[np.full(len(both), 5), both], fmt="%d")


def loads(d, full):
    """Force coefficients on S and moments about the nose, on S times MAC (pitch) and S times span (yaw).
    Returns {part: (CZ, Cm, CY, Cn)}; parts are split by position on the aircraft."""
    M = float(re.search(r"_M([\d.]+)", d).group(1))
    s = surf(d + "/surface.csv")
    ids = s["PointID"].astype(int)
    lut = -np.ones(ids.max() + 1, int)
    lut[ids] = np.arange(len(ids))
    tri = read_marks(d + "/mesh.su2", False)["wall"]
    w = lut[tri]
    X = np.c_[s["x"], s["y"], s["z"]]
    p = 0.4 * (s["Energy"] - sum(s["Momentum_" + k] ** 2 for k in "xyz") / 2 / s["Density"]) - P0
    a, b, c = X[w[:, 0]], X[w[:, 1]], X[w[:, 2]]
    dF = -0.5 * np.cross(b - a, c - a) * (outward(d + "/mesh.su2", tri) * p[w].mean(1))[:, None]
    m = (a + b + c) / 3
    q = 0.5 * G * P0 * M * M * il.S_W
    k = 1 if full else 2
    pitch = -(m[:, 0] * dF[:, 2] - m[:, 2] * dF[:, 0]) * k / (q * il.WING_MAC_M)
    yaw = -(m[:, 0] * dF[:, 1] - m[:, 1] * dF[:, 0]) * k / (q * il.B)
    if not full:
        dF[:, 1], yaw = 0, 0 * yaw
    rr = np.hypot(m[:, 1], m[:, 2])
    out = rr > np.array([BODY.radius(min(max(t, 0), L)) for t in m[:, 0]]) + 1.5e-3
    part = np.where(~out, "body", np.where(m[:, 0] < 1.6, "wing", np.where(abs(m[:, 1]) < 0.02, "fin", "stab")))
    table = np.c_[dF[:, 2] * k / q, pitch, dF[:, 1] * k / q, yaw]
    r = {g: table[part == g].sum(0) for g in ("body", "wing", "stab", "fin")}
    r["all"] = table.sum(0)
    return r


def folder(name, f, M, aoa, beta):
    return f"runs/stab_{name}_{f:g}_M{M}_a{aoa:g}_b{beta:g}"


def slopes(name, f, M, aoa, beta):
    """Per radian: lift slope and neutral point, or side force and yaw stiffness."""
    if beta:
        r, zero = loads(folder(name, f, M, 0, beta), True), None
        t = np.radians(beta)
        return {k: (v[2] / t, v[3] / t) for k, v in r.items()}
    r, zero = (loads(folder(name, f, M, a, 0), False) for a in (aoa, 0))
    t = np.radians(aoa)
    return {k: ((r[k][0] - zero[k][0]) / t, (r[k][1] - zero[k][1]) / t) for k in r}


def table():
    rows = []
    for d in sorted(glob.glob("runs/stab_*")):
        name, f, M, a, b = re.match(r"runs/stab_(.+)_([\d.]+)_M([\d.]+)_a([\d.]+)_b([\d.]+)$", d).groups()
        if float(a) == float(b) == 0 or not os.path.exists(d + "/surface.csv"):
            continue
        h = list(csv.reader(open(d + "/history.csv")))
        res = h[-1][[x.strip(' "') for x in h[0]].index("rms[Rho]")].strip()
        for part, (force, moment) in slopes(name, float(f), float(M), float(a), float(b)).items():
            x = -moment / force * (il.B if float(b) else il.WING_MAC_M) if abs(force) > 1e-3 else float("nan")
            rows.append([name, f, M, "yaw" if float(b) else "pitch", part, f"{force:.4f}", f"{moment:.4f}", f"{x:.4f}", f"{float(res):.2f}"])
    with open("stability.csv", "w", newline="") as out:
        c = csv.writer(out, lineterminator="\n")
        c.writerow("name mesh mach axis part force_per_rad moment_per_rad_about_nose centre_x_m residual".split())
        c.writerows(rows)


if __name__ == "__main__":
    if sys.argv[1] == "--table":
        table()
        sys.exit()
    name, f, M, aoa, beta = sys.argv[1], *map(float, sys.argv[2:6])
    it = int(sys.argv[6]) if len(sys.argv) > 6 else 500
    half = f"runs/amesh_{name}_{f:g}/mesh.su2"
    if not os.path.exists(half):
        os.makedirs(os.path.dirname(half), exist_ok=True)
        build(case(f, WHICH[name.split("+")[0]], growth=0.06 if "+g" in name else 0.12), half)
    mesh = half
    if beta:
        mesh = half.replace("amesh_", "amirror_")
        if not os.path.exists(mesh):
            os.makedirs(os.path.dirname(mesh), exist_ok=True)
            mirror(half, mesh)
    d = folder(name, f, M, aoa, beta)
    os.makedirs(d, exist_ok=True)
    if not os.path.lexists(d + "/mesh.su2"):
        os.symlink(os.path.abspath(mesh), d + "/mesh.su2")
    t = time.time()
    kw = dict(sym="NONE" if beta else "sym", Aref=0.5, iters=it, cfl=40, aoa=aoa, beta=beta)
    print(d, "rc", two_stage(run, config, d, M, **kw), f"{time.time() - t:.0f}s")
    print({k: v.round(5).tolist() for k, v in loads(d, bool(beta)).items()}, flush=True)
