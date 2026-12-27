"""SU2 configuration text and run helper.
Environment: SU2_BIN (folder with SU2_CFD), SU2_MPI (the mpiexec matching the MPI SU2 was built
with; a mismatched one silently starts serial copies), SU2_MPILIB (its library folder), NP (cores)."""

import subprocess, os

SU2 = os.environ.get("SU2_BIN", os.path.expanduser("~/su2/bin"))
MPI = os.environ.get("SU2_MPI", "mpiexec")
MPILIB = os.environ.get("SU2_MPILIB", "")
G = 1.4


def config(
    mesh,
    mach,
    visc=False,
    aoa=0.0,
    beta=0.0,
    axi=True,
    walls=("wall",),
    bcs="",
    T=268.338,
    p=69692.0,
    L=1.0,
    Aref=1.0,
    iters=3000,
    cfl=50,
    conv="ROE",
    muscl=True,
    lim="VENKATAKRISHNAN_WANG",
    venk=0.05,
    restart=False,
    turb="SA",
    sym="axis",
    mon=None,
    extra="",
    re=None,
    tol=-8,
    cauchy=None,
    lin=12,
):
    w = "( " + ", ".join(walls) + " )"
    mon = "( " + ", ".join(mon or walls) + " )"
    vis = (
        f"""SOLVER= RANS
KIND_TURB_MODEL= {turb}
MARKER_HEATFLUX= ( {', '.join(k + ', 0.0' for k in walls)} )
VISCOSITY_MODEL= SUTHERLAND
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
CFL_REDUCTION_TURB= 0.8
"""
        if visc
        else f"SOLVER= EULER\nMARKER_EULER= {w}\n"
    )
    if re:
        vis += f"REYNOLDS_NUMBER= {re}\n"
    init = f"FREESTREAM_OPTION= TEMPERATURE_FS\nINIT_OPTION= {'REYNOLDS' if re else 'TD_CONDITIONS'}\nFREESTREAM_PRESSURE= {p}\nFREESTREAM_TEMPERATURE= {T}\nREYNOLDS_LENGTH= {L}\n"
    return f"""MATH_PROBLEM= DIRECT
RESTART_SOL= {'YES' if restart else 'NO'}
AXISYMMETRIC= {'YES' if axi else 'NO'}
{vis}{init}MACH_NUMBER= {mach}
AOA= {aoa}
SIDESLIP_ANGLE= {beta}
REF_DIMENSIONALIZATION= DIMENSIONAL
REF_LENGTH= {L}
REF_AREA= {Aref}
MARKER_SYM= ( {sym} )
{bcs}MARKER_PLOTTING= {w}
MARKER_MONITORING= {mon}
NUM_METHOD_GRAD= {'GREEN_GAUSS' if visc or axi else 'WEIGHTED_LEAST_SQUARES'}
CONV_NUM_METHOD_FLOW= {conv}
MUSCL_FLOW= {'YES' if muscl else 'NO'}
SLOPE_LIMITER_FLOW= {lim}
VENKAT_LIMITER_COEFF= {venk}
JST_SENSOR_COEFF= ( 0.5, 0.02 )
TIME_DISCRE_FLOW= EULER_IMPLICIT
CFL_NUMBER= {cfl}
CFL_ADAPT= NO
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 0.05
LINEAR_SOLVER_ITER= {lin}
MGLEVEL= 0
ITER= {iters}
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= {tol}
CONV_STARTITER= 50
MESH_FILENAME= {mesh}
MESH_FORMAT= SU2
SOLUTION_FILENAME= restart.dat
RESTART_FILENAME= restart.dat
OUTPUT_FILES= ( RESTART, SURFACE_CSV )
OUTPUT_WRT_FREQ= 500
SCREEN_WRT_FREQ_INNER= 100
SCREEN_OUTPUT= ( INNER_ITER, WALL_TIME, RMS_DENSITY, DRAG, AVG_CFL )
HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF, FLOW_COEFF_SURF, AERO_COEFF_SURF, CFL_NUMBER )
{extra}"""


def run(d, cfg, np_=4, timeout=None):
    os.makedirs(d, exist_ok=True)
    open(f"{d}/run.cfg", "w").write(cfg)
    env = dict(os.environ, OMP_NUM_THREADS="1", **({"LD_LIBRARY_PATH": MPILIB} if MPILIB else {}))
    with open(f"{d}/log.txt", "w") as f:
        return subprocess.run(
            [MPI, "-n", os.environ.get("NP", str(np_)), f"{SU2}/SU2_CFD", "run.cfg"],
            cwd=d,
            stdout=f,
            stderr=subprocess.STDOUT,
            env=env,
            timeout=timeout,
        ).returncode
