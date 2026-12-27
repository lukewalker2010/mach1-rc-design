# 49. Transonic flow simulation of the integrated layout (R07)

**2026-12-27 · SIMULATION and ESTIMATE, not test data. No controlled value is changed. R07 stays open.**
Stabiliser 5% and fin 4% thick, as in the layout tool.
Scripts, solver patch and all run results: [`proposals/cfd`](proposals/cfd/README.md). The shape is the layout of
doc 41 at commit 47a41a1 (PR 4). Thrust and the friction terms are doc 47's (PR 6, commit 2d0b36c).

## 1. Result

At Mach 1.05 and 3048 m, wings level, burner at 1700 K behind the 88 mm throat:

| | Drag N | Thrust N | Spare N |
|---|---|---|---|
| Doc 47, area rule, 60% cancellation | 585 (533–664) | 650 | +64 |
| **This document** | **510 N** (455–589) | 650 | **+140** |

**The simulation says the drag is lower than doc 47 assumed. Best-guess thrust exceeds drag over the whole range.** That does
not hold for a weak engine: with losses sampled, doc 47's median thrust is about 586 N, just under the high end. Doc 47's rerun
with this drag closes in 94% of draws at 1700 K, assuming the burner works. The range is judgement built from the checks in §3 and §4. It is not a probability.

## 2. How the total is built

The simulation has no friction, so it replaces only the terms of doc 47 that come from pressure.

| Term at Mach 1.05 | Doc 47 N | Here N |
|---|---|---|
| Wave drag of body, wing, tail, junctions and outside parts, less cancellation | 247.7 | |
| Spill at the intake | 15.7 | |
| **All of the above, from the simulation** | 263.4 | **187.9** |
| Friction on body, wing, tail | 169.6 + 43.5 + 27.5 | same |
| Friction on outside parts | 7.9 | same |
| Base of the body, base of the drogue housing | 20.0 + 6.6 | same |
| Gaps and probes, scoop, induced | 38.1 + 8.5 + 0.4 | same |
| **Total** | **585.5** | **510** |

**Spill is already inside the simulated pressure drag (about 66 N of it). Do not add it again.** Part of it is won
back as suction on the nose, which the simulation also contains. All drags are to be compared with net thrust.

Friction uses doc 47's 169.6 N for the body, which includes a 10% allowance for a rough surface. The
simulation with friction gave 144–152 N for a smooth body, and doc 41's formula gives 154 N. Base drag
from that run is 16 N, against the 20 N kept here.

Other speeds, by the same method (`python3 proposals/cfd/drag_total.py`). The hubs and housing were simulated only at
Mach 1.05, so their 8 N saving is assumed to be the same elsewhere:

| Mach | Thrust N | Simulated pressure drag N | Total N | Range N | Spare N |
|---|---|---|---|---|---|
| 0.95 | 599 | 20 | 292 | 262–324 | +307 |
| 1.00 | 623 | 110 | 407 | 364–464 | +216 |
| 1.05 | 650 | 188 | 510 | 455–589 | +140 |
| 1.10 | 677 | 234 | 582 | 519–675 | +95 |

The Mach 0.95 run had not fully settled: residual 10⁻⁶·⁰, with the drag still moving by about 1 N per 100 steps.

## 3. Does the solver get known cases right?

**NASA TN D-3163**, a body 13 diameters long with a cut-off tail (wave drag coefficient on frontal area):

| Mach | Tunnel | Simulation | Difference |
|---|---|---|---|
| 1.03 | ~0.039 | 0.030 | −23% |
| 1.20 | ~0.034 | 0.032 | −6% |
| 1.61 | ~0.029 | 0.031 | +6% |

Slender-body theory gives about 0.034 at Mach 1.03, and NASA TN D-7331 reports strong wall interference in tunnel tests close to
Mach 1, so the first row does not show which of the two is wrong. It is the reason the range is wider upward.

**NACA Report 1273**, Whitcomb's body with a 4% thick unswept wing, plain and with a waisted body. Rise in drag
coefficient (on 1 ft²) from Mach 0.85; tunnel values were read off figure 10 by eye:

| Mach | Body alone, tunnel / simulation | With wing | With wing and waist |
|---|---|---|---|
| 0.95 | not read | 0.0032 to 0.0035 / 0.0032 | not read |
| 1.00 | 0.0004 / 0.0006 | 0.0093 / 0.0098 | 0.0040 / 0.0055 |
| 1.05 | 0.0031 / 0.0028 | 0.0105 / 0.0119 | 0.0085 / 0.0096 |
| 1.10 | 0.0016 / 0.0028 | 0.0104 / 0.0121 | 0.0084 / 0.0128 |

At Mach 1.05 the simulation reads about 13% high with a wing, and the saving from the waist matches. **At Mach 1.10 it
reads 50% high for the waisted body** and high for the plain body too. A likely reason is that friction fills in
so deep a waist, which was not tested. Our body has a much shallower dip, but trust the Mach 1.05 result more than the Mach 1.10 one. These meshes used the faster
cell growth that §4 found to read high.

## 4. Mesh, convergence and what is left out

Pressure drag at Mach 1.05, base left out, whole aircraft unless stated:

| Mesh | Points | Drag N |
|---|---|---|
| Fast cell growth, four skin sizes, coarse to fine | 87k, 127k, 193k, 309k | 209, 209, 207, 205 |
| **Slow growth, second-coarsest skin** | 461k | **196** |
| Same slow growth, medium skin | 644k | 195 |
| Slower growth still, second-coarsest skin | 1,065k | 197 |
| Slow growth, smooth body with no dip | 463k | 214 |
| **Same as the 196 N case, with stabiliser hubs and drogue housing (used)** | 468k | **188** |
| Body alone, fast growth, same four skins | 43k–159k | 117, 117, 116, 115 |
| Body alone, slow growth | 236k | 104 |
| Body alone, separate two-dimensional solver set-up, three meshes | 15k, 33k, 70k | 100, 102, 103 |

Once growth is slow, neither a finer skin nor still slower growth moves the drag by more than 1 N.
Refining the skin alone looked converged at 205–209 N but was not: cells away from the skin were too coarse and
added about 12 N. The two-dimensional runs exposed it. With slow growth the two methods agree within 1 N on the body.

The three-dimensional runs ended with the density residual at 10⁻⁸, except the ones with hubs and housing and with 1,065k points. Both reached 10⁻⁶·⁸
with the drag steady to four figures. The two-dimensional runs stalled earlier, after falling 2 to 4.5 orders, with
total force moving by up to 2.5 N. Base drag does not converge without friction (7 to 46 N across the meshes), so the
simulated base drag is not used.

**Friction runs.** These are the body alone. Their residuals stalled, falling 1.8 to 4 orders, while the drag held steady within 1%.
They are used as a cross-check and not in the total. Pressure drag was 104–109 N, against 103 N without friction,
so friction does not upset the flow on the body at zero lift. A finer friction mesh diverged and is discarded.

**The range.** Low end: 12% off the simulated pressure drag, for the high reading in Report 1273, and 10% off the rest,
for a smooth surface. High end: 25% on the pressure drag, for the low reading in TN D-3163, and 10% on
the rest. These are judgement.

**Left out of the drag:** lift and trim, friction and possible separation where wing and tail meet the body, control
deflection, the 4.5 mm blisters, pads, nose boom and cooling scoop (their friction or allowance stays in the total), and
the hot jet, which is modelled as cold-gas air at the right pressure and temperature. The drag runs are at exactly zero
angle of attack.

## 5. What it says about the shape

- **The body costs far less than the area rule said:** 104 N including spill, against 191 N in doc 47. This is
  where nearly all of the difference comes from.
- **The dip in the body works, but it does not cancel 60% of the drag.** A smooth body with the same nose, largest and tail
  radii makes 11 N less drag on its own (91 against 102 N). With wing and tail added it makes 18 N more (214 against 196 N): the
  wing and tail then cost 123 N instead of 92 N. The dip is worth about 18 N, so keep it.
- **Wing and tail do not help each other.** Run separately on the present body they add +60 N and +31 N, which is what
  they cost together (+91 N). Doc 47's 60% cancellation and its high body wave drag were two errors that partly offset each other.
- **The drogue housing and hubs cost about 7 N in all, against 34 N in doc 47.** With them the pressure drag is 8 N lower, because the housing
  sits in the low pressure at stations 2200–2350 and fills it in; doc 41's area rule shows the same 7 N. This is not a mesh effect: ahead of
  station 2150 the two runs agree within 0.4 N over every stretch. The flat aft face of the housing is left out of the
  simulated figure and is counted once, as the 6.6 N base term, and its friction is the 7.9 N term.
- **The tail closure is the place to look for more.** On the body alone, the stretch from 2.15 to 2.40 m makes about 44 N
  of drag, of which about 15 N is won back behind it. A gentler closure there would help.

## 6. Balance and yaw stability

Two degrees nose up, and two degrees of sideslip on a full-width mesh, each compared with zero. All runs are inviscid, on
the coarser fast-growth mesh, without hubs and drogue housing. Every residual reached 10⁻⁷·⁹ or lower.
The slow-growth mesh puts the Mach 1.05 neutral point at 1340 mm, 7 mm from the table. Data: `proposals/cfd/stability.csv`.

| | Mach 0.6 | Mach 0.9 | Mach 1.05 |
|---|---|---|---|
| Neutral point, simulation, mm from nose | **1290** | **1261** | **1333** |
| Neutral point, doc 41 nominal | 1288 | 1259 | 1306 |
| Neutral point without the tail | 1117 | not run | 1157 |
| Lift slope per radian, on 0.14 m² | 5.96 | 7.90 | 7.56 |
| Static margin at the rear CG, 1232 mm | 37% | 18% | 65% |
| Static margin at doc 41's worst built CG, 1298 mm | −5% | **−23%** | +23% |
| Yaw stiffness per radian at 1232 mm, simulation | +0.33 | not run | +0.68 |
| Yaw stiffness, doc 41 method | +0.16 | +0.22 | +0.22 |

- **The nominal balance is confirmed.** Below Mach 1 the neutral point is within 3 mm of doc 41's nominal value.
- **The worst case still fails, and Mach 0.9 sets it, not low speed.** The neutral point is 29 mm further forward at Mach 0.9 than at 0.6.
  Doc 41 checks its worst case only at low speed, where it assumed the narrowing tail could pull the neutral point forward to 1273 mm.
  That did not appear. For the 12% margin at Mach 0.9 the CG has to be at or ahead of 1242 mm, 10 mm behind the present rear CG.
- **Going from Mach 0.9 to 1.05 moves the neutral point back 72 mm.** The aircraft gets much stiffer in pitch, so check that the
  tail has enough travel and servo torque to hold and recover it.
- **The tail does its job.** It moves the neutral point back about 175 mm at both speeds where it was tested.
- **Yaw is more stable than estimated.** The fin alone matches doc 41 (0.69 per radian at Mach 0.6 in both). The body is less
  destabilising, because the fin also puts pressure on the body beside it.

Friction is missing here. It weakens the pull on a narrowing tail, which moves the neutral point back, and it weakens the tail
and fin, which moves it forward. The net effect is not known. Nothing here shows behaviour at high lift.

## 7. Next steps

1. Run `proposals/cfd/run_bigger.sh` on a 32-core machine for the finer mesh, then a run with friction on the whole
   aircraft. The second needs a different mesher.
2. Compare with measured flight drag as soon as there is any.
