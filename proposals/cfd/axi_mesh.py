"""Structured multi-block H-grids for axisymmetric SU2 runs (x axial, y radius).

Two radial blocks share one set of x stations. The solid sits between r_a(x)
and r_b(x). Ahead of and behind the solid the gap r_a..r_b is meshed too, so a
blunt lip, an annular base, a duct and a jet are all represented."""

import numpy as np


def stretch(n, first, total):
    """n cells growing geometrically from `first` to sum to `total`."""
    if first * n >= total:
        return np.linspace(0, total, n + 1)
    lo, hi = 1.0 + 1e-9, 5.0
    for _ in range(200):
        g = (lo + hi) / 2
        lo, hi = (g, hi) if first * (g**n - 1) / (g - 1) < total else (lo, g)
    x = first * (g ** np.arange(n + 1) - 1) / (g - 1)
    return x / x[-1] * total


def two_sided(n, a, b, total):
    """n cells with end spacings about a and b (Vinokur tanh)."""
    A, B = np.sqrt(b / a), total / (n * np.sqrt(a * b))
    if B <= 1.0001:
        u = np.linspace(0, 1, n + 1)
        s = u
    else:
        lo, hi = 1e-6, 50.0
        for _ in range(200):
            d = (lo + hi) / 2
            lo, hi = (d, hi) if np.sinh(d) / d < B else (lo, d)
        xi = np.arange(n + 1) / n - 0.5
        s = 0.5 * (1 + np.tanh(d * xi) / np.tanh(d / 2))
    return total * s / (A + (1 - A) * s)


def fan(x, s):
    """Spread the x stations towards even spacing with distance from the body,
    so far cells are not slivers (slivers stall the implicit solver)."""
    u = np.linspace(x[0], x[-1], len(x))
    w = (s / s[-1])[None, :]
    return x[:, None] * (1 - w) + u[:, None] * w


class Mesh:
    def __init__(self):
        self.p, self.q, self.b, self.key = [], [], {}, {}

    def node(self, x, y):
        k = (round(x * 1e8), round(y * 1e8))
        if k not in self.key:
            self.key[k] = len(self.p)
            self.p.append((x, y))
        return self.key[k]

    def block(self, X, Y):
        """X, Y of shape (ni, nj); returns node ids. Collapsed cells become triangles."""
        ids = np.array([[self.node(X[i, j], Y[i, j]) for j in range(X.shape[1])] for i in range(X.shape[0])])
        for i in range(ids.shape[0] - 1):
            for j in range(ids.shape[1] - 1):
                c = [ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]]
                u = [c[k] for k in range(4) if c[k] != c[k - 1]]
                if len(u) >= 3:
                    self.q.append(u)
        return ids

    def edge(self, name, line):
        self.b.setdefault(name, []).extend((a, b) for a, b in zip(line[:-1], line[1:]) if a != b)

    def write(self, path):
        with open(path, "w") as f:
            f.write(f"NDIME= 2\nNELEM= {len(self.q)}\n")
            for i, q in enumerate(self.q):
                f.write(f"{9 if len(q) == 4 else 5} {' '.join(map(str, q))} {i}\n")
            f.write(f"NPOIN= {len(self.p)}\n")
            for i, (x, y) in enumerate(self.p):
                f.write(f"{x:.15g} {y:.15g} {i}\n")
            f.write(f"NMARK= {len(self.b)}\n")
            for k, v in self.b.items():
                f.write(f"MARKER_TAG= {k}\nMARKER_ELEMS= {len(v)}\n")
                f.writelines(f"3 {a} {b}\n" for a, b in v)
        return len(self.p)


def closed_nose(path, xs, rs, L_ref, nbody=160, nrad=100, first=None, far=20.0, sting=True):
    """Pointed body followed by a constant-radius sting to the outflow."""
    m = Mesh()
    L = xs[-1]
    first = first or L / nbody / 10
    dx = L / nbody
    xb = two_sided(nbody, dx / 40, dx / 2, L)
    up = -stretch(nbody // 3, dx / 40, far * L_ref)[::-1]
    dn = L + stretch(nbody // 2, dx / 2, far * L_ref)
    x = np.concatenate([up[:-1], xb, dn[1:]])
    rb = np.where(x <= 0, 0.0, np.interp(x, xs, rs) if not callable(rs) else 0)
    if callable(rs):
        rb = np.array([0.0 if t <= 0 else rs(min(t, L)) for t in x])
    s = stretch(nrad, first, far * L_ref)
    Y = rb[:, None] + s[None, :] * ((far * L_ref - rb[:, None]) / (far * L_ref))
    ids = m.block(fan(x, s), Y)
    i0 = len(up) - 1
    m.edge("axis", ids[: i0 + 1, 0])
    m.edge("wall", ids[i0:, 0])
    m.edge("far", ids[0, :])
    m.edge("far", ids[:, -1])
    m.edge("out", ids[-1, :])
    return m.write(path)


def open_body(
    path,
    r_out,
    L,
    lip_ri,
    duct_ri,
    duct_len,
    noz_r,
    base_r,
    n=200,
    nrad=110,
    first=None,
    first_in=None,
    far=20.0,
    lip_n=4,
    base_n=12,
    core_n=30,
    dlip=None,
    dtail=None,
    spread=8.0,
):
    """Open nose with a duct of length duct_len ending at an engine-face plane, and a
    jet of radius noz_r leaving the base plane x = L. r_out is radius(x)."""
    m = Mesh()
    dx = L / n
    dlip, dtail = dlip or dx / 8, dtail or dx / 4
    first = first or dx / 2
    first_in = first_in or (lip_ri / core_n)
    nd = int(n * 0.30)
    xb1 = two_sided(nd, dlip, dx * duct_len / L * n / nd, duct_len)
    d1 = xb1[-1] - xb1[-2]
    nb = int(n * 0.85)
    xb2 = duct_len + two_sided(nb, d1, dtail, L - duct_len)
    up = -stretch(n // 3, dlip, far * L)[::-1]
    dn = L + stretch(n // 2, dtail, far * L)
    x = np.concatenate([up[:-1], xb1, xb2[1:], dn[1:]])
    iL, iD, iT = len(up) - 1, len(up) - 1 + nd, len(up) - 1 + nd + nb
    # radial lines fan out ahead of the lip and behind the base, or far cells become slivers
    grow = 1 + spread * np.maximum(0, np.maximum(-x, 0.4 * (x - L)))
    rb = np.array([r_out(min(max(t, 0), L)) for t in x]) * grow
    s = stretch(nrad, first, far * L)
    Yo = rb[:, None] + s[None, :] * ((far * L - rb[:, None]) / (far * L))
    top = m.block(fan(x, s), Yo)
    # core: 0..r_a, clustered towards r_a; ahead of the lip and in the duct
    ra = np.array([lip_ri if t <= 0 else duct_ri(min(t, duct_len)) for t in x[: iD + 1]])
    sc = 1 - stretch(core_n, first_in, lip_ri)[::-1] / lip_ri
    sc = 1 - (stretch(core_n, first_in, lip_ri) / lip_ri)[::-1]
    ra = ra * grow[: iD + 1]
    core = m.block(np.repeat(x[: iD + 1, None], core_n + 1, 1), ra[:, None] * sc[None, :])
    # gap ahead of the lip face
    gap = rb[0] - lip_ri
    t = two_sided(lip_n, min(first, gap / lip_n), min(first, gap / lip_n), gap) / gap
    g = m.block(
        np.repeat(x[: iL + 1, None], lip_n + 1, 1),
        ra[: iL + 1, None] + (rb[: iL + 1] - ra[: iL + 1])[:, None] * t[None, :],
    )
    # jet core and base annulus downstream
    sj = 1 - (stretch(core_n, min(first_in, noz_r / core_n), noz_r) / noz_r)[::-1]
    jet = m.block(np.repeat(x[iT:, None], core_n + 1, 1), noz_r * grow[iT:, None] * sj[None, :])
    fb = min(first, (base_r - noz_r) / base_n)
    tb = two_sided(base_n, fb, fb, base_r - noz_r)
    bs = m.block(np.repeat(x[iT:, None], base_n + 1, 1), (noz_r + tb[None, :]) * grow[iT:, None])
    m.edge("axis", core[:, 0])
    m.edge("axis", jet[:, 0])
    m.edge("wall", top[iL : iT + 1, 0])
    m.edge("wall", g[-1, :])
    m.edge("wall", core[iL:, -1])
    m.edge("face", core[-1, :])
    m.edge("jet", jet[0, :])
    m.edge("wall", bs[0, :])
    m.edge("far", np.concatenate([core[0, :], g[0, 1:], top[0, 1:]]))
    m.edge("far", top[:, -1])
    m.edge("out", np.concatenate([jet[-1, :], bs[-1, 1:], top[-1, 1:]]))
    return m.write(path)
