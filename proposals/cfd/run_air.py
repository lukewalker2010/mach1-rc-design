"""3-D Euler run of the layout. usage: run_air.py NAME F MACH [iters] [cfl] [--more]

NAME is full, body, bodywing or bodytail, then any of
  +f  add the stabiliser hubs and the drogue housing
  +s  smooth body with no dip (comparison shape, ignores the engine envelope)
  +g  let cells grow slowly away from the skin; needed for a trustworthy answer (49)
  +G  slower still, for a bigger machine
F scales every surface cell: 1.41 coarse, 1 medium, 0.71 fine. MACH 0 builds the mesh only.
--more carries on from the last solution; near Mach 1 the drag needs far more iterations to settle."""

import sys, os, time
from aircraft import *
from mesh3d import build
from su2cfg import config, run
from budget import budget

WHICH = dict(full=("wing", "stab", "fin"), body=(), bodywing=("wing",), bodytail=("stab", "fin"))
if __name__ == "__main__":
    more = "--more" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--more"]
    name, f, M = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    it = int(sys.argv[4]) if len(sys.argv) > 4 else 500
    cfl = float(sys.argv[5]) if len(sys.argv) > 5 else 40
    g = f"runs/amesh_{name}_{f:g}"
    os.makedirs(g, exist_ok=True)
    if not os.path.exists(g + "/mesh.su2"):
        build(
            case(
                f,
                WHICH[name.split("+")[0]],
                fairings="+f" in name,
                radius=smooth_radius if "+s" in name else BODY.radius,
                growth=0.04 if "+G" in name else 0.06 if "+g" in name else 0.12,
            ),
            g + "/mesh.su2",
        )
    if M > 0:
        d = f"runs/air_{name}_{f:g}_M{M}"
        os.makedirs(d, exist_ok=True)
        t = time.time()
        if not os.path.lexists(d + "/mesh.su2"):
            os.symlink(os.path.abspath(g + "/mesh.su2"), d + "/mesh.su2")
        rc = two_stage(run, config, d, M, sym="sym", Aref=0.5, iters=it, cfl=cfl, start=0 if more else 150)
        print(d, "rc", rc, "%.0fs" % (time.time() - t))
        os.system(f"grep -E '\\| +[0-9]+\\|' {d}/log.txt | tail -2")
        budget(d, M, radius=smooth_radius if "+s" in name else BODY.radius)
