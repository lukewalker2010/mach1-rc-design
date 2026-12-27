"""Half-model tetrahedral Euler meshes with gmsh/OpenCASCADE.

A case is a dict: body profile, panels (wing, stabiliser, fin) and sizes in m.
Domain is a half cylinder, y >= 0, symmetry plane y = 0. Markers: far, sym, wall, face (engine
side of the duct) and jet. All solid skin is one marker on purpose: with one per part, SU2
forces a stagnation point where two parts meet."""

import math
import gmsh

occ = gmsh.model.occ


def biconvex(n=24, xm=0.5):
    """Half-thickness/(t/c) of a parabolic (xm=0.5) or two-arc section, cosine spacing."""
    out = []
    for i in range(n + 1):
        u = 0.5 * (1 - math.cos(math.pi * i / n))
        s = (u - xm) / (xm if u < xm else 1 - xm)
        out.append((u, 0.5 * (1 - s * s)))
    return out


def section(xle, c, y, z, tc, xm, vertical):
    up, lo = [], []
    prof = biconvex(xm=xm)
    for u, t in prof:
        for lst, s in ((up, 1), (lo, -1)):
            if s < 0 and u in (prof[0][0], prof[-1][0]):
                continue
            h = s * t * tc * c
            lst.append(occ.addPoint(xle + u * c, h, z) if vertical else occ.addPoint(xle + u * c, y, z + h))
    curves = []
    lo = [up[0]] + lo + [up[-1]]
    if xm == 0.5:
        curves = [occ.addSpline(up), -occ.addSpline(lo)]
    else:  # curvature jump at the crest: split there
        k = min(range(len(prof)), key=lambda i: abs(prof[i][0] - xm))
        curves = [
            occ.addSpline(up[: k + 1]),
            occ.addSpline(up[k:]),
            -occ.addSpline(lo[k:]),
            -occ.addSpline(lo[: k + 1]),
        ]
    return occ.addCurveLoop(curves)


def panel(p):
    """p: xle0, c0 at span station s0; xle1, c1 at s1. Horizontal panels span y at
    height z; vertical panels span z on the symmetry plane."""
    v, xm = p.get("vertical", False), p.get("xm", 0.5)
    if v:
        a = section(p["xle0"], p["c0"], 0, p["s0"], p["tc"], xm, True)
        b = section(p["xle1"], p["c1"], 0, p["s1"], p["tc"], xm, True)
    else:
        a = section(p["xle0"], p["c0"], p["s0"], p["z"], p["tc"], xm, False)
        b = section(p["xle1"], p["c1"], p["s1"], p["z"], p["tc"], xm, False)
    return [t for t in occ.addThruSections([a, b], makeSolid=True, makeRuled=True) if t[0] == 3]


def build(case, path, view=False):
    gmsh.initialize()
    gmsh.option.setNumber("General.Verbosity", 2)
    gmsh.option.setNumber("General.NumThreads", 4)
    gmsh.option.setNumber("Geometry.OCCUnionUnify", 0)  # keep jet and base as separate faces
    gmsh.model.add("m")
    b, h, far = case["body"], case["size"], case.get("far", 25.0)
    L = b["x"][-1]
    pts = [occ.addPoint(x, 0, r) for x, r in zip(b["x"], b["r"])]
    segs, br = [], [0] + [i for i in b.get("breaks", [])] + [len(pts) - 1]
    for i, j in zip(br[:-1], br[1:]):
        segs.append(occ.addSpline(pts[i : j + 1]) if j - i > 1 else occ.addLine(pts[i], pts[j]))
    if b.get("open"):
        ri, xd, rd, rn = b["lip_ri"], b["duct_len"], b["duct_r"], b["noz_r"]
        e = [
            occ.addPoint(L, 0, rn),
            occ.addPoint(L, 0, 0),
            occ.addPoint(xd, 0, 0),
            occ.addPoint(xd, 0, rd),
            occ.addPoint(0, 0, ri),
        ]
        chain = segs + [
            occ.addLine(pts[-1], e[0]),
            occ.addLine(e[0], e[1]),
            occ.addLine(e[1], e[2]),
            occ.addLine(e[2], e[3]),
            occ.addLine(e[3], e[4]),
            occ.addLine(e[4], pts[0]),
        ]
    else:  # pointed nose, constant-radius sting through the outflow plane
        s1, s0 = occ.addPoint(far + 5, 0, b["r"][-1]), occ.addPoint(far + 5, 0, 0)
        chain = segs + [occ.addLine(pts[-1], s1), occ.addLine(s1, s0), occ.addLine(s0, pts[0])]
    face = occ.addPlaneSurface([occ.addCurveLoop(chain)])
    # revolve in two quarter-turns so no seam lies on a wing
    q1 = occ.revolve([(2, face)], 0, 0, 0, 1, 0, 0, math.pi)
    q2 = occ.revolve([(2, face)], 0, 0, 0, 1, 0, 0, -math.pi)
    tools = [t for t in q1 + q2 if t[0] == 3]
    for p in case.get("panels", []):
        tools += panel(p)
    for lf in case.get("lofts", []):  # faired bumps: elliptic sections along x
        w = []
        for x, cy, cz, ry, rz in lf:
            e = occ.addEllipse(
                x, cy, cz, max(ry, rz), min(ry, rz), zAxis=[1, 0, 0], xAxis=[0, 1, 0] if ry >= rz else [0, 0, 1]
            )
            w.append(occ.addCurveLoop([e]))
        tools += [t for t in occ.addThruSections(w, makeSolid=True) if t[0] == 3]
    tools, _ = occ.fuse(tools[:1], tools[1:], removeObject=True, removeTool=True)
    cyl = occ.addCylinder(-far, 0, 0, 2 * far, 0, 0, far)
    box = occ.addBox(-far - 1, 0, -far - 1, 2 * far + 2, far + 1, 2 * far + 2)
    dom, _ = occ.intersect([(3, cyl)], [(3, box)])
    dom, _ = occ.cut(dom, tools)
    occ.synchronize()
    vols = gmsh.model.getEntities(3)
    if len(vols) != 1:  # keep the outer flow volume only
        big = max(vols, key=lambda v: occ.getMass(*v))
        gmsh.model.removeEntities([v for v in vols if v != big], True)
        vols = [big]
    import numpy as np

    bx, brr = np.array(b["x"]), np.array(b["r"])
    groups = {}

    def name(tag):
        # sample one interior point of the surface
        lo, hi = gmsh.model.getParametrizationBounds(2, tag)
        for fu in (0.5, 0.37, 0.63, 0.21, 0.79, 0.1, 0.9, 0.05, 0.95, 0.02, 0.98):
            for fv in (0.5, 0.41, 0.59, 0.23, 0.77, 0.1, 0.9, 0.05, 0.95, 0.02, 0.98):
                uv = [lo[0] + fu * (hi[0] - lo[0]), lo[1] + fv * (hi[1] - lo[1])]
                if gmsh.model.isInside(2, tag, uv, True):
                    break
            else:
                continue
            break
        else:
            raise RuntimeError(f"no interior point on surface {tag}")
        x, y, z = gmsh.model.getValue(2, tag, uv)
        n = gmsh.model.getNormal(tag, uv)
        r = math.hypot(y, z)
        if abs(y) < 1e-9 and abs(abs(n[1]) - 1) < 1e-6:
            return "sym"
        if abs(x) > far - 1e-6 or r > far - 1e-6:
            return "far"
        if b.get("open"):
            if abs(x) < 1e-7:
                return "lip"
            if abs(x - L) < 1e-7:
                disc = math.pi * b["noz_r"] ** 2 / 2  # told apart by area: half disc or half annulus
                return "jet" if abs(occ.getMass(2, tag) / disc - 1) < 0.02 else "base"
            if abs(x - b["duct_len"]) < 1e-7 and r < b["duct_r"]:
                return "face"
            if x < b["duct_len"] and r < np.interp(x, bx, brr) - 3e-4:
                return "duct"
        rb = np.interp(x, bx, brr)
        if x > 0 and abs(r - rb) < 2e-4 and abs(n[1] * y + n[2] * z) / r > 0.7:
            return "body"
        for p in case["panels"]:
            s = z if p.get("vertical") else y
            xl = p["xle0"] + (s - p["s0"]) / (p["s1"] - p["s0"]) * (p["xle1"] - p["xle0"])
            c = p["c0"] + (s - p["s0"]) / (p["s1"] - p["s0"]) * (p["c1"] - p["c0"])
            if (
                xl - 1e-3 < x < xl + c + 1e-3
                and p["s0"] - 1e-6 < s < p["s1"] + 1e-6
                and (p.get("vertical") or abs(z - p["z"]) < p["tc"] * c)
            ):
                return p["name"]
        for lf in case.get("lofts", []):
            if lf[0][0] - 1e-3 < x < lf[-1][0] + 1e-3 and r > rb - 1e-3:
                return "fairing"
        raise RuntimeError(f"unclassified surface at {x, y, z}")

    for _, t in gmsh.model.getBoundary(vols, oriented=False):
        groups.setdefault(name(t), []).append(t)
    F, fields = gmsh.model.mesh.field, []

    def near(kind, tags, size, growth, flat=0.0):
        d = F.add("Distance")
        F.setNumbers(d, kind, tags)
        F.setNumber(d, "Sampling", 200)
        f = F.add("MathEval")
        F.setString(f, "F", f"{size}+{growth}*Max(0,F{d}-{flat})")
        fields.append(f)

    g = h["growth"]
    if "body" in groups:
        d = F.add("MathEval")  # distance from the body follows analytically and cheaply
        end = L if b.get("open") else L + 0.1
        F.setString(
            d, "F", f"{h['body']}+{g}*Max(0,Sqrt((Max(0,Max(-x,x-{end})))^2+(Max(0,Sqrt(y^2+z^2)-{max(b['r'])}))^2))"
        )
        fields.append(d)
        if not b.get("open"):  # keep the sting round all the way to the outflow
            d = F.add("MathEval")
            F.setString(d, "F", f"{0.35 * b['r'][-1]}+{g}*Max(0,Sqrt(y^2+z^2)-{b['r'][-1]})+{g}*Max(0,-x)")
            fields.append(d)
    edges = lambda names: sorted(
        {
            abs(c[1])
            for n_ in names
            if n_ in groups
            for c in gmsh.model.getBoundary([(2, t) for t in groups[n_]], combined=False, oriented=False)
        }
    )
    for p in case.get("panels", []):
        s = p.get("h", h["wing"])
        # analytic distance-free zone: surface distance for the panel, tighter at its edges
        near("SurfacesList", groups[p["name"]], s, g)
        near("CurvesList", edges([p["name"]]), p.get("hedge", h["edge"]), g)
    if "fairing" in groups:
        near("SurfacesList", groups["fairing"], h["fairing"], g)
    if "lip" in groups:
        near("CurvesList", edges(["lip"]), h["lip"], h.get("lip_growth", g))
        near("CurvesList", edges(["base"]), h["tail"], g)
    elif "nose" in h:
        near(
            "PointsList",
            [
                t
                for _, t in gmsh.model.getBoundary([(2, t) for t in groups["body"]], recursive=True)
                if abs(gmsh.model.getValue(0, t, [])[0]) < 1e-9
            ],
            h["nose"],
            g,
        )
    m = F.add("Min")
    F.setNumbers(m, "FieldsList", fields)
    F.setAsBackgroundMesh(m)
    for o in ("Mesh.MeshSizeExtendFromBoundary", "Mesh.MeshSizeFromPoints", "Mesh.MeshSizeFromCurvature"):
        gmsh.option.setNumber(o, 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", far / 6)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.option.setNumber("Mesh.Optimize", 1)
    gmsh.model.addPhysicalGroup(3, [v[1] for v in vols], name="fluid")
    # one marker for all solid walls: SU2 treats nodes shared by two wall markers as corners
    solid = [t for k, v in groups.items() if k not in ("far", "sym", "face", "jet") for t in v]
    for k, v in [(k, v) for k, v in groups.items() if k in ("far", "sym", "face", "jet")] + [("wall", solid)]:
        gmsh.model.addPhysicalGroup(2, v, name=k)
    gmsh.model.mesh.generate(3)
    q = gmsh.model.mesh.getElementQualities(gmsh.model.mesh.getElementsByType(4)[0], "gamma")
    n = len(gmsh.model.mesh.getNodes()[0])
    print(
        path,
        "nodes",
        n,
        "tets",
        len(q),
        "min/1pc quality %.3g %.3g" % (q.min(), np.percentile(q, 1)),
        {k: sum(len(e) for t in v for e in gmsh.model.mesh.getElements(2, t)[1]) for k, v in groups.items()},
        flush=True,
    )
    gmsh.write(path)
    gmsh.finalize()
    return n
