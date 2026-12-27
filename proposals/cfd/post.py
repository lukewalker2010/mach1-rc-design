"""Integrate surface pressure from SU2 SURFACE_CSV of axisymmetric runs."""

import csv, numpy as np


def surf(path):
    rows = list(csv.reader(open(path)))
    h = [k.strip().strip('"') for k in rows[0]]
    a = np.array([[float(v) for v in r] for r in rows[1:]])
    return {k: a[:, i] for i, k in enumerate(h)}


def cp(s, M, p=69692.0, g=1.4):
    ke = sum(s[k] ** 2 for k in ("Momentum_x", "Momentum_y", "Momentum_z") if k in s) / 2 / s["Density"]
    return ((g - 1) * (s["Energy"] - ke) - p) / (0.5 * g * p * M * M)
