# Transonic drag simulation

Scripts behind [49](../../49_transonic_simulation.md). They solve the inviscid flow round the whole
aircraft, and the flow with friction round the body alone, using SU2 v8.3.0 and gmsh.
Meshes and solutions are not kept here; `results.csv` holds the numbers from every aircraft run.

`python3 drag_total.py` rebuilds the drag total in 49 from `results.csv` with the standard library only.

## Set up

1. Python 3.12 with gmsh 5.0.0, numpy, scipy and vtk, plus an MPI. MPICH 4.1.3 was used.
2. Get SU2 v8.3.0, then from its folder:
   ```sh
   git apply /path/to/proposals/cfd/su2_sharp_edges.patch
   CXXFLAGS="-march=native -funroll-loops -ffast-math -fno-finite-math-only" ./meson.py build \
     --prefix=$HOME/su2 -Dwith-mpi=enabled -Denable-mixedprec=true -Denable-cgns=false \
     -Denable-tecio=false -Denable-mlpcpp=false -Denable-pywrapper=false -Denable-autodiff=false
   ./ninja -C build install
   ```
   Without the patch SU2 forces the flow to stop along sharp leading and trailing edges, and the wing
   drag comes out with the wrong sign.
3. Set `SU2_BIN`, `SU2_MPI`, `SU2_MPILIB`, `NP` (cores) and `LAYOUT`, a checkout holding
   `tools/integrated_layout.py` from PR 4. 49 used commit 47a41a1. The `mpiexec` must match the MPI that
   SU2 was built with; a mismatch starts several copies of a serial run without saying so.

Run everything from this folder. Output goes to `runs/`, which git ignores.

## Runs

| Command | What it does |
|---|---|
| `python3 val_haack.py 1.2 240` | Body in NASA TN D-3163 |
| `python3 run_whitcomb.py wing 1.41 1.05` | NACA Report 1273 model: `body`, `wing` or `indent` |
| `python3 run_axi_body.py 1.05 220 euler` | Body alone, inviscid; `SA` or `SST` for friction |
| `python3 run_air.py full+f+g 1.41 1.05` | Whole aircraft with hubs and drogue housing |
| `python3 stability.py full 1.41 0.9 2 0` | Two degrees nose up; the last two numbers are nose-up and sideslip angle |
| `python3 stability.py --table` | Rebuilds `stability.csv` |
| `python3 collect.py` | Rebuilds `results.csv` from `runs/` |
| `NP=32 ./run_bigger.sh` | The next step: finer whole-aircraft runs. Not yet run |

`run_bigger.sh` is still inviscid. Friction in three dimensions needs thin prism layers on the skin, which
`mesh3d.py` cannot make; use a different mesher for that.

## Things that go wrong

- Every aircraft run starts at Mach 0.85 and then restarts at the target speed. Started directly above
  Mach 1, the intake duct can lock into a supersonic flow the engine would never allow.
- Cells must grow slowly away from the skin (`+g`). With the faster growth the body read 12 N too high,
  and refining the skin alone did not show it.
