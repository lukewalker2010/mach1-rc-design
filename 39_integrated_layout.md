# 39. Integrated airframe layout (R01–R05 together)

**2026-12-27 · PROPOSED. No controlled value is changed. R01–R05 stay open.**
Numbers: `tools/integrated_layout.py`. Trade tables: `tools/integrated_layout_search.py`.
CAD and drawing: `proposals/geometry/integrated_layout/`. Wing stiffness: [40](40_wing_stiffness.md).

![Side and plan view](proposals/geometry/integrated_layout/integrated_layout.png)

## Result

The layout in 18 and INTERFACES cannot be assembled around the real engine. One
layout that does fit was found. It keeps the 2.60 m length, the wing planform and
the engine. It changes the body shape, intake, tank, tail and most stations, moves the
CG target from 975 mm to about 1258 mm, and starts at about **20.2 kg, not 13.6 kg**.

## Why the present layout cannot close

| Fact | Consequence |
|---|---|
| JetCat lists the engine at [419 mm long, 175 mm diameter, 5.40 kg, pressure ratio 3.8 (P550-PRO-S)](https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/Professionell/P550%20PRO-S). The [2024 catalogue](https://www.jetcat.de/jetcat/2024/2025/JetCat%20PROEngines%202024.pdf) gives 416–419 mm and 178.6 mm for the GL and GH versions. | The design allots 190 mm (1200–1390) and 4.90 kg. With its rear at 1390 mm the engine reaches forward to 971 mm, **179 mm into the wing box**. |
| The waist is 172 mm at 1050 mm. | The engine is 2.5 mm too large in radius there. |
| The afterburner exit is at 1800 mm in a 2600 mm body. | The jet would discharge into 800 mm of tailcone. |
| Moving the engine and afterburner aft of the box | Dry CG goes to 1145 mm. Holding 995 mm then takes 2.1 kg more nose ballast, on the old, too-light mass table. |
| The ventral fin is 0.0089 m². | The model gives negative yaw stiffness, −0.16 per rad: the aircraft would swap ends. This was not in R01–R16. |

## Proposed layout

Stations in mm from the intake lip.

| Item | Now | Proposed |
|---|---|---|
| Body | 2600 long, 185 max diameter, 172 waist | 2600 long, **195 max diameter**, dip to 189 at the wing, no pinch; table in `body_stations.csv` |
| Intake lip (inside) | 105 | **82**, at the nose |
| Duct | 103 | **88**, straight on the axis |
| Avionics and batteries | 100–300 | 690–810, above the duct |
| Fuel | 2.0 L at 350–600 | **3.5 L at 827–1231**, upper 55% of the ring around the duct |
| Wing box | 950–1150 | **1155–1235**, straight through under the duct |
| Wing root leading edge | not defined | 1090 at the centreline |
| Engine | 1200–1390 | **1246–1665** |
| Afterburner | 1390–1775 | **1675–2600**, 130 mm clear diameter, exit at the tail |
| Stabilator | 0.0154 m² | **0.038 m²**, mid-chord 2430, swept 45° |
| Fin | 0.0089 m² ventral | **0.025 m² dorsal**, mid-chord 2410; no ventral fin |
| Nose ballast | 1.00 kg | 1.47 kg at 120 |

The spar is the piece that unlocks the rest. The duct is slim enough for a one-piece
spar to pass beneath it, so no ring frame has to carry wing bending around an engine.

## Checks

| Check | Result |
|---|---|
| Fit: 15 CAD envelopes, every pair intersected | Pass. Tightest gaps are 0.2 mm at the nozzle, 0.5 mm beyond the 5.5 mm engine allowance, 1 mm at the spar |
| Tank holds 3.5 L plus 8% | Pass, 3.79 L |
| CG, full to empty | 1240 to 1275 mm. 35 mm of travel fits the 40 mm band, barely |
| Static margin ≥ 12% MAC, nominal | Pass: 38% at low speed, **16% at Mach 0.9**, 45% at Mach 1.1 |
| Static margin, worst build tolerance and worst aft-body lift together | **Fail, −8%** |
| CG with every tolerance stacked the wrong way | **Fail**, 1194–1326 mm |
| Yaw stiffness | Pass, +0.13 per rad against an assumed 0.10 target |
| Aft body slope | Pass, 7.7° |
| Drag at Mach 1.05, 3048 m | 479 N, above the **430 N contract** in 18 §2.3. **Fail** |

The CG failure is a weighing problem. One kilogram at the ballast station moves
the CG 66 mm, so the stacked error needs about ±0.8 kg of ballast adjustment
after weighing. The static-margin failure needs a tunnel or CFD neutral point.

The 430 N contract came from a drag sum that used 0.78 m² of body skin. The present
body has 1.16 m², and the proposed one 1.32 m². Whether 479 N is acceptable depends on
thrust, in the propulsion work (docs 44 and 45, PR 3), not on that contract.

| Drag at Mach 1.05 | N |
|---|---|
| Wave (body, wing and tail together) | 167 |
| Body skin friction | 152 |
| Intake spill | 66 |
| Wing friction 40, tail friction 25 | 65 |
| Base, gaps, lift | 28 |

The method has no validated error bound. Spill ignores lip suction, so it is likely high.

## Where the mass went

| | 18 §3.4 | Now | Reason |
|---|---|---|---|
| Engine | 4.90 | 5.40 | Current version sold |
| Afterburner with pump | 0.83 | 2.70 | Propulsion rework; 1.3 kg is allowance |
| Fuel | 1.62 | 2.84 | Sortie needs about 2.6 kg |
| Landing gear and skids | 0.35 | 1.55 | A dropped dolly breaks the rules (systems work, doc 51) |
| Intake duct | none | 0.37 | Was missing |
| Fuselage and hot tail skin | 2.50 | 3.04 | Scaled by surface area |
| Nose ballast | 1.00 | 1.47 | |
| Everything else | 2.40 | 2.85 | Bigger tail, 6S battery, thicker wing skin |
| **Start mass** | **13.60** | **20.22** | Limit is 25 kg |

Only the engine and afterburner figures trace to a supplier or a component
estimate. The rest are allowances to be replaced by weighed parts.

## Alternatives tried

| Change from the proposed layout | Drag N | Start kg | Ballast kg | Aft CG mm |
|---|---|---|---|---|
| Proposed | 476 | 20.2 | 1.44 | 1277 |
| Nozzle closure 155 mm instead of 250 | 588 | 20.0 | 1.10 | 1363 |
| Nozzle closure 350 mm | 487 | 20.5 | 1.82 | 1190 |
| Body 2.30 m | 506 | 21.0 | 2.60 | 987 |
| Body 3.00 m | 502 | 19.9 | 0.53 | 1657 |
| Stabilator 0.0154 m² as now | 463 | 20.9 | 2.31 | 1212 |
| Stabilator 0.050 m² | 476 | 19.9 | 1.09 | 1307 |
| Afterburner hot section 1.2 kg, not 2.1 | 476 | 18.6 | 0.77 | 1277 |

Differences under about 15 N are within the scatter of the search.
A 2.30 m body is the way to stay near the old 975 mm CG. It costs about 1.2 kg of
ballast and 30 N, so moving the CG target is the better trade.
Each kilogram off the afterburner hot section saves about 1.75 kg overall.

## What still does not work

1. **Tail servos have no home.** Between skin and afterburner there is about 1 mm
   at the stabilator. They need root pods outside the skin or a long linkage
   from ahead of the engine. Hinge loads are not sized.
2. **Landing gear is only partly placed.** Two 80 × 30 mm wheels fit under the duct.
   Legs, pivots, doors and the nose leg are not modelled. The gear set in doc 51 is
   rated to 17 kg, below the 20.2 kg start mass.
3. **Engine mounting has 5.5 mm of radius.** JetCat's mounting drawing is needed.
   The 45 mm bolt circle in I-01 and I-03 has no supplier source.
4. **Drogue door (I-11) and rear skid (I-10)** now sit beside the afterburner.
5. **Static ports** need a boom about 315 mm ahead of the nose (systems work).
6. **Trim, control power and rotation at take-off** are not checked.
7. **Fuselage bending** with 8 kg behind the wing box is not checked.

## Interface changes this would need

None is made. Under INTERFACES §4 these need Luke's approval.

| Interface | Change |
|---|---|
| 18 §3.1 | Max diameter 195 mm; new body table; no waist |
| 18 §3.4, §6 | New mass table; CG target 1258 ± 20 mm |
| I-01 | Engine 1246–1665 mm; real mount pattern from JetCat |
| I-02 | Lip 82 mm at station 0, duct 88 mm |
| I-03 | Afterburner 1675–2600 mm, 130 mm clear |
| I-04 | Spar 1155–1235 mm, one piece, 51 mm below the axis |
| I-05 | Stabilator 0.038 m² at 2430 mm; dorsal fin added |
| I-06, I-07 | Tank 827–1231 mm; avionics 690–810 mm |
| I-09, I-10, I-11 | Follow the launch and landing decision |

## Evidence that would close it

JetCat installation drawing and weighed engine; weighed parts and a trimmed CG;
tunnel or CFD neutral point and yaw stiffness at Mach 0.3, 0.9 and 1.1; detailed
assembly CAD with frames, gear and servos; 40's stiffness tests.
