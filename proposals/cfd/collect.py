"""Rebuild results.csv from the aircraft runs in runs/: pressure drag in newtons for the
whole aircraft, the last density residual (log10) and how far it fell."""
import csv
import glob
import os
import re

from aircraft import BODY, smooth_radius
from budget import budget

COLUMNS = ("run mach nodes residual residual_drop body lip additive wing stab fin pressure_total_excl_base "
           "base base_cp fric_body mdot").split()


def residuals(path):
    rows = list(csv.reader(open(path)))
    i = [h.strip(' "') for h in rows[0]].index("rms[Rho]")
    v = [float(r[i]) for r in rows[1:]]
    return v[-1], max(v[:50]) - v[-1]


def nodes(mesh):
    with open(mesh) as f:
        for line in f:
            if line.startswith("NPOIN"):
                return int(line.split("=")[1].split()[0])


if __name__ == "__main__":
    with open("results.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(COLUMNS)
        for d in sorted(glob.glob("runs/air_*") + glob.glob("runs/axi_*")):
            if not os.path.exists(d + "/surface.csv"):
                continue
            mach = float(re.search(r"_M([\d.]+)", d).group(1))
            smooth = "+s" in d or d.endswith("_smooth")
            b = budget(d, mach, axi="axi_" in d, radius=smooth_radius if smooth else BODY.radius, quiet=True)
            last, drop = residuals(d + "/history.csv")
            row = dict(b, run=os.path.basename(d), mach=mach, nodes=nodes(d + "/mesh.su2"), residual=last, residual_drop=drop)
            out.writerow([f"{row[c]:.4g}" if isinstance(row.get(c), float) else row.get(c, "") for c in COLUMNS])
