import sys, os, time
from val_whitcomb import *
from su2cfg import *
from post3d import *

kind, f, M = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
it = int(sys.argv[4]) if len(sys.argv) > 4 else 400
g = f"runs/mesh_{kind}_{f:g}"
os.makedirs(g, exist_ok=True)
if not os.path.exists(g + "/mesh.su2"):
    build(case(kind, f), g + "/mesh.su2")
d = f"runs/whit_{kind}_{f:g}_M{M}"
os.makedirs(d, exist_ok=True)
if not os.path.lexists(d + "/mesh.su2"):
    os.symlink(os.path.abspath(g + "/mesh.su2"), d + "/mesh.su2")
t = time.time()
rc = run(
    d,
    config(
        "mesh.su2",
        M,
        axi=False,
        bcs="MARKER_FAR= ( far )\n",
        sym="sym",
        L=43 * s,
        Aref=0.09290304 / 2,
        iters=it,
        extra="",
    ),
)
r = drag_area(d, M)
print(
    d,
    "rc",
    rc,
    "%.0fs" % (time.time() - t),
    "CD(1ft2) %.5f" % (r["cda"][r["c"][:, 0] < 43 * 0.0254].sum() / 0.09290304),
)
os.system(f"grep '|' {d}/log.txt | grep -E '\\| +[0-9]+\\|' | tail -2")
