#!/bin/sh
# Finer inviscid runs of the whole aircraft for a machine with 32+ cores and 64+ GB.
# Set LAYOUT, SU2_BIN, SU2_MPI, SU2_MPILIB and NP first (README.md). Run from this folder.
set -e
: "${NP:?set NP to the number of cores}"
for mach in 1.05 1.0 1.1 0.95; do
    python3 run_air.py full+f+G 0.71 "$mach" 1500
done
python3 run_air.py full+f+G 0.5 1.05 2000
python3 collect.py
