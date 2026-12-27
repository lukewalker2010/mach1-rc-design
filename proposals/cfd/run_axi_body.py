"""Axisymmetric run of the layout body with inlet flow and jet: Euler or SA/SST RANS.
usage: run_axi_body.py MACH N euler|SA|SST [iters] [cfl] [--smooth]"""

import sys, os, time
from aircraft import *
from axi_mesh import open_body
from su2cfg import config, run
from budget import budget


def mesh(path, n, visc, radius=BODY.radius):
    gap = radius(0) - C["lip_d"] / 2
    ln = max(4, n // 40)
    first = 2.5e-6 if visc else gap / ln
    return open_body(
        path,
        radius,
        L,
        C["lip_d"] / 2,
        duct_r,
        DUCT_LEN,
        NOZ_R,
        radius(L),
        n=n,
        nrad=int(n * (0.75 if visc else 0.5)),
        first=first,
        first_in=first,
        core_n=int(n * 0.3),
        base_n=int(n * 0.2),
        lip_n=ln if not visc else n // 6,
        dlip=2e-4 * 200 / n,
        dtail=1e-3 * 200 / n,
    )


if __name__ == "__main__":
    M, n, kind = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    it = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
    cfl = float(sys.argv[5]) if len(sys.argv) > 5 else 30
    visc = kind != "euler"
    d = f"runs/axi_{kind}_n{n}_M{M}" + ("_smooth" if "--smooth" in sys.argv else "")
    os.makedirs(d, exist_ok=True)
    rad = smooth_radius if "--smooth" in sys.argv else BODY.radius
    N = mesh(d + "/mesh.su2", n, visc, rad)
    t = time.time()
    rc = two_stage(
        run,
        config,
        d,
        M,
        axi=True,
        visc=visc,
        turb=kind if visc else "SA",
        Aref=1.0,
        iters=it,
        cfl=cfl,
        start=300 if visc else 150,
        extra="VOLUME_OUTPUT= ( COORDINATES, SOLUTION, PRIMITIVE )\n" if visc else "",
    )
    print(d, N, "rc", rc, "%.0fs" % (time.time() - t))
    os.system(f"grep -E '\\| +[0-9]+\\|' {d}/log.txt | tail -2")
    budget(d, M, axi=True, radius=rad)
