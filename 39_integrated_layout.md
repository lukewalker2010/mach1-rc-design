# 39. Integrated airframe layout (R01–R05 together)

**2026-12-27 · PROPOSED. No controlled value is changed. R01–R05 stay open.**
Numbers: `tools/integrated_layout.py`. Trade tables: `tools/integrated_layout_search.py`.
CAD and drawing: `proposals/geometry/integrated_layout/`. Wing stiffness: [40](40_wing_stiffness.md).

![Side and plan view](proposals/geometry/integrated_layout/integrated_layout.png)

## Result

The layout in 18 and INTERFACES cannot be assembled around the real engine. One
layout that does fit was found. It keeps the 2.60 m length, the wing planform and
the engine. It changes the body shape, intake, tank, tail and most stations, moves the
CG target from 975 mm to about 1259 mm, and starts at about **21.1 kg, not 13.6 kg**.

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
| Body | 2600 long, 185 max diameter, 172 waist | 2600 long, **195 max diameter**, dip to 189 behind the wing box, no pinch; table in `body_stations.csv` |
| Intake lip (inside) | 105 | **82**, at the nose |
| Duct | 103 | **88**, straight on the axis |
| Avionics and batteries | 100–300 | 690–810, above the duct |
| Fuel | 2.0 L at 350–600 | **3.5 L at 829–1231**, upper 55% of the ring around the duct |
| Wing box | 950–1150 | **1155–1235**, straight through under the duct |
| Wing root leading edge | not defined | 1090 at the centreline |
| Engine | 1200–1390 | **1246–1665** |
| Afterburner | 1390–1775 | **1675–2600**, 133 mm clear diameter including 3 mm of ventilated space, exit at the tail |
| Stabilator | 0.0154 m² | **0.038 m²**, mid-chord 2430, swept 45° |
| Fin | 0.0089 m² ventral | **0.025 m² dorsal**, mid-chord 2410; no ventral fin |
| Nose ballast | 1.00 kg | 1.83 kg at 120 |

The spar is the piece that unlocks the rest. The duct is slim enough for a one-piece
spar to pass beneath it, so no ring frame has to carry wing bending around an engine.

## Checks

| Check | Result |
|---|---|
| Fit: 15 CAD envelopes, every pair intersected | Pass. Tightest gaps beyond the allowances are 0.5 mm at the engine and afterburner and 1 mm at the spar |
| Tank holds 3.5 L plus 8% | Pass, 3.83 L |
| CG, full to empty | 1242 to 1275 mm. 33 mm of travel fits the 40 mm band, barely |
| Static margin ≥ 12% MAC, nominal | Pass: 39% at low speed, **16% at Mach 0.9**, 45% at Mach 1.1 |
| Static margin, worst build tolerance and worst aft-body lift together | **Fail, −8%** |
| CG with every tolerance stacked the wrong way | **Fail**, 1197–1325 mm |
| Yaw stiffness | Pass, +0.13 per rad against an assumed 0.10 target |
| Aft body slope | Pass, 7.9° |
| Drag at Mach 1.05, 3048 m | 484 N, above the **430 N contract** in 18 §2.3. **Fail** |

The CG failure is a weighing problem. One kilogram at the ballast station moves
the CG 63 mm, so the stacked error needs about ±0.8 kg of ballast adjustment
after weighing. The static-margin failure needs a tunnel or CFD neutral point.

The 430 N contract came from a drag sum that used 0.78 m² of body skin. The present
body has 1.16 m², and the proposed one 1.32 m². Whether 484 N is acceptable depends on
thrust, in the propulsion work (docs 44 and 45, PR 3), not on that contract.

| Drag at Mach 1.05 | N |
|---|---|
| Wave (body, wing and tail together) | 172 |
| Body skin friction | 153 |
| Intake spill | 66 |
| Wing friction 40, tail friction 25 | 65 |
| Base, gaps, lift | 28 |

The method has no validated error bound. Spill ignores lip suction, so it is likely high.

## Where the mass went

| | 18 §3.4 | Now | Reason |
|---|---|---|---|
| Engine | 4.90 | 5.40 | Current version sold |
| Afterburner with pump | 0.83 | 3.10 | Propulsion CAD gives 2.1 kg of metal; the rest is allowance |
| Fuel | 1.62 | 2.84 | Sortie needs about 2.8 kg, so there is no real reserve |
| Landing gear and skids | 0.35 | 1.55 | A dropped dolly breaks the rules (systems work, doc 51) |
| Intake duct | none | 0.37 | Was missing |
| Fuselage and hot tail skin | 2.50 | 3.15 | Scaled by surface area |
| Nose ballast | 1.00 | 1.83 | |
| Everything else | 2.40 | 2.85 | Bigger tail, 6S battery, thicker wing skin |
| **Start mass** | **13.60** | **21.09** | Limit is 25 kg |

Only the engine and afterburner figures trace to a supplier or a component
estimate. The rest are allowances to be replaced by weighed parts.

## Alternatives tried

| Change from the proposed layout | Drag N | Start kg | Ballast kg | Aft CG mm |
|---|---|---|---|---|
| Proposed | 480 | 21.1 | 1.79 | 1278 |
| Nozzle closure 155 mm instead of 250 | 613 | 20.8 | 1.42 | 1363 |
| Nozzle closure 350 mm | 487 | 21.4 | 2.21 | 1190 |
| Body 2.30 m | 512 | 21.9 | 3.06 | 988 |
| Body 3.00 m | 508 | 20.7 | 0.81 | 1657 |
| Stabilator 0.0154 m² as now | 468 | 21.8 | 2.72 | 1212 |
| Stabilator 0.050 m² | 480 | 20.8 | 1.41 | 1307 |
| Afterburner hot section 1.5 kg, not 2.5 | 480 | 19.3 | 1.07 | 1278 |

| Wing 0.18 m² | 496 | 21.4 | 1.93 | 1270 |
| Wing 0.20 m² | 506 | 21.5 | 1.98 | 1267 |
| No wheels: cradle and skids only | 480 | 20.2 | 2.00 | 1278 |

A larger wing is a cheap way to slow the landing. At a lift coefficient of 1.0 and 1500 m
elevation, 0.18 m² lowers touchdown from 57 to 51 m/s for about 16 N, and 0.20 m² lowers
it to 48 m/s for about 26 N. The systems work can live with the 0.14 m² wing on a 1500 m
surface, so the wing is left as it is.

Differences under about 15 N are within the scatter of the search.
A 2.30 m body is the way to stay near the old 975 mm CG. It costs about 1.3 kg of
ballast and 30 N, so moving the CG target is the better trade.
Each kilogram off the afterburner hot section saves about 1.7 kg overall.

## What still does not work

1. **Tail servos have no home.** Between skin and afterburner there is almost no room
   at the stabilator, and the shell runs near 900 °C lit and 510 °C unlit. They need root pods outside the skin or a long linkage
   from ahead of the engine. Hinge loads are not sized.
2. **Landing gear is only partly placed.** Two 80 × 30 mm wheels fit under the duct.
   Legs, pivots, doors and the nose leg are not modelled.
   The preferred landing concept in doc 51 is a cradle and skids with no wheels. The gear set in doc 51 is
   rated to 17 kg, below the 21.1 kg start mass.
3. **Engine mounting has 5.5 mm of radius.** JetCat's mounting drawing is needed.
   The 45 mm bolt circle in I-01 and I-03 has no supplier source.
4. **Drogue door (I-11) and rear skid (I-10)** now sit beside the afterburner.
5. **Static ports** need a boom about 315 mm ahead of the nose (systems work).
6. **Trim, control power and rotation at take-off** are not checked.
7. **Afterburner length depends on JetCat.** It assumes the stock exhaust cone comes
   off. Whether 419 mm includes that cone is unknown.
8. **Fuselage bending** with about 9 kg behind the wing box is not checked.

## Interface changes this would need

None is made. Under INTERFACES §4 these need Luke's approval.

| Interface | Change |
|---|---|
| 18 §3.1 | Max diameter 195 mm; new body table; no waist |
| 18 §3.4, §6 | New mass table; CG target 1259 ± 20 mm |
| I-01 | Engine 1246–1665 mm; real mount pattern from JetCat |
| I-02 | Lip 82 mm at station 0, duct 88 mm |
| I-03 | Afterburner 1675–2600 mm, 133 mm clear |
| I-04 | Spar 1155–1235 mm, one piece, 51 mm below the axis |
| I-05 | Stabilator 0.038 m² at 2430 mm; dorsal fin added |
| I-06, I-07 | Tank 829–1231 mm; avionics 690–810 mm |
| I-09, I-10, I-11 | Follow the launch and landing decision |

## Evidence that would close it

JetCat installation drawing and weighed engine; weighed parts and a trimmed CG;
tunnel or CFD neutral point and yaw stiffness at Mach 0.3, 0.9 and 1.1; detailed
assembly CAD with frames, gear and servos; 40's stiffness tests.
