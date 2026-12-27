"""Pressure-drag bookkeeping. Drag here is what must be compared with NET thrust
(gross thrust minus ram drag): external skin + lip + base + additive (pre-entry) drag,
the last found by momentum balance from the duct plane back to the lip."""

from itertools import islice
import numpy as np
from aircraft import *
from post import surf
import os


def skin_friction(d, X):
    """x skin-friction coefficient at the CSV surface points, from surface.vtu (viscous runs)."""
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy as V
    from scipy.spatial import cKDTree

    r = vtk.vtkXMLUnstructuredGridReader()
    r.SetFileName(d + "/surface.vtu")
    r.Update()
    g = r.GetOutput()
    a = g.GetPointData().GetArray("Skin_Friction_Coefficient")
    return None if a is None else V(a)[cKDTree(V(g.GetPoints().GetData())[:, :2]).query(X[:, :2])[1], 0]


def read_marks(mesh, axi):
    out, k = {}, None
    with open(mesh) as f:
        for l in f:
            if l.startswith("MARKER_TAG"):
                k = l.split("=")[1].strip()
                n = int(next(f).split("=")[1])
                w = 2 if axi else 3
                out[k] = np.array([next(f).split()[1 : 1 + w] for _ in range(n)], int)
    return out


def outward(mesh, tri):
    """+1 where a wall triangle's normal points into the flow, else -1, from the tetrahedron behind it."""
    with open(mesh) as f:
        next(f)
        n = int(next(f).split("=")[1])
        tets = np.array(" ".join(islice(f, n)).split(), int).reshape(n, -1)[:, 1:5]
        n = int(next(f).split("=")[1].split()[0])
        pts = np.array(" ".join(islice(f, n)).split(), float).reshape(n, -1)[:, :3]
    on_wall = np.zeros(len(pts), bool)
    on_wall[tri] = True
    tets = tets[on_wall[tets].sum(1) >= 3]
    owner = {}
    for drop in range(4):
        faces = np.sort(np.delete(tets, drop, axis=1), axis=1)
        keep = on_wall[faces].all(1)
        owner.update(zip(map(tuple, faces[keep].tolist()), tets[keep, drop].tolist()))
    # a tetrahedron with all four nodes on the skin can also expose a face that is not skin; unused keys are harmless
    apex = pts[[owner[t] for t in map(tuple, np.sort(tri, axis=1).tolist())]]
    a, b, c = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
    return np.sign((np.cross(b - a, c - a) * (apex - a)).sum(1))


def budget(d, M, axi=False, radius=BODY.radius, quiet=False):
    s = surf(d + "/surface.csv")
    q = 0.7 * P0 * M * M
    V0 = M * np.sqrt(G * R * T0)
    ids = s["PointID"].astype(int)
    lut = -np.ones(ids.max() + 1, int)
    lut[ids] = np.arange(len(ids))
    mk = read_marks(d + "/mesh.su2", axi)
    mom = [s["Momentum_x"], s["Momentum_y"]] + ([] if axi else [s["Momentum_z"]])
    p = 0.4 * (s["Energy"] - sum(m * m for m in mom) / 2 / s["Density"])
    X = np.c_[s["x"], s["y"]] if axi else np.c_[s["x"], s["y"], s["z"]]

    def area_x(e):
        if axi:
            return np.pi * (X[e[:, 1], 1] ** 2 - X[e[:, 0], 1] ** 2)
        a, b, c = X[e[:, 0]], X[e[:, 1]], X[e[:, 2]]
        return 2 * 0.5 * np.cross(b - a, c - a)[:, 0]  # both halves

    w = lut[mk["wall"]]
    ax = area_x(w)
    c = X[w].mean(1)
    pm = p[w].mean(1) - P0
    rr = c[:, 1] if axi else np.hypot(c[:, 1], c[:, 2])
    rb = np.array([radius(min(max(t, 0), L)) for t in c[:, 0]])
    lip = c[:, 0] < 1e-7
    base = c[:, 0] > L - 1e-7
    duct = ~lip & (c[:, 0] < DUCT_LEN) & (rr < rb - 4e-4) & (rr < 0.0455)
    # Marker faces come in either orientation. In 2-D the edges run with increasing x or r.
    if axi:
        ax = np.where(base | duct, -ax, ax)
    group = np.full(len(w), "body", object)
    group[lip] = "lip"
    group[base] = "base"
    group[duct] = "duct"
    if not axi:
        off = ~(lip | base | duct) & (rr > rb + 1.5e-3)
        nrm = np.cross(X[w[:, 1]] - X[w[:, 0]], X[w[:, 2]] - X[w[:, 0]])
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        side = ~(lip | base | duct) & (np.abs(nrm[:, 1] * c[:, 1] + nrm[:, 2] * c[:, 2]) / rr < 0.5)
        off |= side
        group[off & (c[:, 0] < 1.6)] = "wing"
        group[off & (c[:, 0] >= 1.6)] = "stab"
        group[off & (c[:, 0] >= 1.6) & (c[:, 1] < 0.02) & (c[:, 2] > 0.05)] = "fin"
    if not axi:  # drag = -p n_x with n pointing out of the solid
        ax = -ax * outward(d + "/mesh.su2", mk["wall"])
    F = {g: float((pm * ax)[group == g].sum()) for g in ("body", "lip", "base", "duct", "wing", "stab", "fin")}
    fric = {}
    cfx = skin_friction(d, X) if axi and os.path.exists(d + "/surface.vtu") else None
    if cfx is not None and axi:
        ds = np.hypot(*(X[w[:, 1]] - X[w[:, 0]]).T)
        tau = q * cfx[w].mean(1) * 2 * np.pi * rr * ds
        fric = {"fric_" + g: float(tau[group == g].sum()) for g in ("body", "lip", "base", "duct")}
        F["duct"] += fric["fric_duct"]
    f = lut[mk["face"]]
    af = abs(area_x(f))
    fm = lambda v: v[f].mean(1)
    ru, rho = fm(s["Momentum_x"]), fm(s["Density"])
    mdot = float((ru * af).sum())
    phi = float(((fm(p) - P0 + ru * ru / rho) * af).sum())
    F["additive"] = float(phi + F["duct"] - mdot * V0)
    out = {k: v for k, v in F.items() if k != "duct"}
    out["pressure_total_excl_base"] = sum(v for k, v in out.items() if k != "base")
    out.update({k: v for k, v in fric.items()})
    out["mdot"] = mdot
    out["base_cp"] = F["base"] / (q * float(ax[group == "base"].sum())) if (group == "base").any() else 0
    out["closure_area_cm2"] = 1e4 * float(ax[group != "duct"].sum())  # frontal closure: exit disc minus lip disc
    out["pt_face"] = float(
        (fm(p) * (1 + 0.2 * (ru / rho) ** 2 / (1.4 * fm(p) / rho)) ** 3.5 * af).sum()
        / af.sum()
        / (P0 * (1 + 0.2 * M * M) ** 3.5)
    )
    if not quiet:
        print(
            "  N:", {k: round(v, 4 if k in ("mdot", "base_cp", "pt_face") else 1) for k, v in out.items()}, flush=True
        )
    return out
