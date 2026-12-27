"""Drag total of doc 49: doc 47's drag sum with its wave, junction and spill terms replaced by
the pressure drag from the flow simulation. Standard library only.

usage: python3 drag_total.py"""

import csv
from pathlib import Path

RESULTS = Path(__file__).with_name("results.csv")
RUN = "air_full+f+g_1.41_M{}"  # whole aircraft with hubs and drogue housing

# tools/integrated_performance.py (doc 47, commit 2d0b36c), 3048 m, 1700 K, 60% cancellation, newtons
DOC47 = {
    0.95: dict(thrust=598.5, body_friction=143.2, wing_friction=36.8, tail_friction=23.3, fairing_friction=6.7,
               base=16.4, drogue_base=5.4, scoop=7.7, gaps_and_probes=31.7, induced=0.5, replaced=36.7),
    1.00: dict(thrust=623.1, body_friction=156.2, wing_friction=40.1, tail_friction=25.4, fairing_friction=7.3,
               base=18.1, drogue_base=6.0, scoop=8.1, gaps_and_probes=34.8, induced=0.5, replaced=139.6),
    1.05: dict(thrust=649.5, body_friction=169.6, wing_friction=43.5, tail_friction=27.5, fairing_friction=7.9,
               base=20.0, drogue_base=6.6, scoop=8.5, gaps_and_probes=38.1, induced=0.4, replaced=263.4),
    1.10: dict(thrust=677.1, body_friction=183.3, wing_friction=46.9, tail_friction=29.7, fairing_friction=8.5,
               base=21.9, drogue_base=7.2, scoop=8.9, gaps_and_probes=41.4, induced=0.4, replaced=285.1),
}
KEPT = ("body_friction", "wing_friction", "tail_friction", "fairing_friction", "base", "drogue_base", "scoop",
        "gaps_and_probes", "induced")
# (multiplier on simulated pressure drag, multiplier on everything kept from doc 47). JUDGEMENT, see 49 section 4
LOW, HIGH = (0.88, 0.90), (1.25, 1.10)


def simulated(path=RESULTS):
    """run name -> pressure drag in newtons, spill included, base excluded."""
    with open(path) as f:
        return {r["run"]: float(r["pressure_total_excl_base"]) for r in csv.DictReader(f)}


def total(mach, pressure, scale=(1.0, 1.0)):
    return scale[0] * pressure + scale[1] * sum(DOC47[mach][k] for k in KEPT)


def pressure_at(mach, runs):
    """The run with fairings where there is one; elsewhere the run without, plus the fairing
    increment found at Mach 1.05."""
    if RUN.format(mach) in runs:
        return runs[RUN.format(mach)]
    plain = "air_full+g_1.41_M{}"
    return runs[plain.format(mach)] + runs[RUN.format(1.05)] - runs[plain.format(1.05)]


if __name__ == "__main__":
    runs = simulated()
    print("Mach  thrust  pressure  kept  total   low  high  spare  doc 47 total")
    for m, d in DOC47.items():
        try:
            p = pressure_at(m, runs)
        except KeyError:
            continue
        kept = total(m, 0.0)
        t = total(m, p)
        print(f"{m:.2f} {d['thrust']:7.0f} {p:9.0f} {kept:5.0f} {t:6.0f} {total(m, p, LOW):5.0f} "
              f"{total(m, p, HIGH):5.0f} {d['thrust'] - t:+6.0f} {kept + d['replaced']:7.0f}")
