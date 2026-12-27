# 41. Integrated airframe layout (R01–R05 together)

**2026-12-27 · BASELINE, approved by Luke. Not released for manufacture. R01–R05 stay open.**
The controlled values are in [18](18_program_requirements.md) and [INTERFACES](INTERFACES.md). "Now" and "present" below mean the design before this change.
Numbers: `tools/integrated_layout.py`. Trade table: `tools/integrated_layout_search.py`.
Tail drive, bending and landing attitude: `tools/airframe_loads.py`.
CAD and drawing: `proposals/geometry/integrated_layout/`. Wing stiffness: [40](40_wing_stiffness.md).

![Side and plan view](proposals/geometry/integrated_layout/integrated_layout.png)

## Result

The layout in 18 and INTERFACES cannot be assembled around the real engine. One
layout that does fit was found. It keeps the 2.60 m length, the wing planform and
the engine. It changes the body shape, intake, tank, tail and most stations, moves the
CG target from 975 mm to 1215 mm, and starts at about **23.1 kg, not 13.6 kg**.

**At Mach 1.05 the propulsion work estimates 650 N of thrust. The better drag estimate, an airflow
simulation, is 510 N (455 to 589).** An older area-rule estimate is 585 N (533 to 664). Neither
drag nor thrust has been measured. The drag contract is now 590 N; the former 430 N was not reachable.

| Share of varied cases that reach Mach 1.05 | Simulated drag | Area-rule drag |
|---|---|---|
| 88 mm throat, burner at 1700 K | **94%** | 37% |
| Same, air 15 K warmer | 52% | 4% |
| 90 mm throat, 1800 K, a stand-test target | 99% | 64% |
| Same, air 15 K colder | over 99% | 91% |

The shares come from doc 47 (PR 6) and the simulation from doc 49 (PR 8). They assume the burner works
at the stated temperature, and they rank options rather than predict success. The two
drag columns differ this much because the margin is small against the uncertainty.
This document's own area-rule figure is 524 N. It is used to compare shapes, not to judge the margin.

## Why the present layout cannot close

| Fact | Consequence |
|---|---|
| JetCat lists the engine at [419 mm long, 175 mm diameter, 5.40 kg, pressure ratio 3.8 (P550-PRO-S)](https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/Professionell/P550%20PRO-S). The [2024 catalogue](https://www.jetcat.de/jetcat/2024/2025/JetCat%20PROEngines%202024.pdf) gives 416–419 mm and 178.6 mm for the GL and GH versions. | The design allots 190 mm (1200–1390) and 4.90 kg. With its rear at 1390 mm the engine reaches forward to 971 mm, **179 mm into the wing box**. |
| The waist is 172 mm at 1050 mm. | The engine is 2.5 mm too large in radius there. |
| The afterburner exit is at 1800 mm in a 2600 mm body. | The jet would discharge into 800 mm of tailcone. |
| Moving the engine and afterburner aft of the box | Dry CG goes to 1145 mm. Holding 995 mm then takes 2.1 kg more nose ballast, on the old, too-light mass table. |
| The ventral fin is 0.0089 m². | The model gives negative yaw stiffness, −0.16 per rad: the aircraft would swap ends. This was not in R01–R16. |

## The layout

Stations in mm from the intake lip.

| Item | Before | New baseline |
|---|---|---|
| Body | 2600 long, 185 max diameter, 172 waist | 2600 long, **193 max diameter**, no pinch; table in `body_stations.csv` |
| Intake lip (inside) | 105 | **80**, at the nose |
| Duct | 103 | **88**, straight on the axis |
| Afterburner pump, fuel pump and valves | 500–600 | 520–640, in a sealed, drained bay |
| Avionics and batteries | 100–300 | 685–810, around the duct |
| Fuel | 2.0 L at 350–600 | **3.0 kg (3.7 L) at 819–1100**, 85% of the ring around the duct |
| Wing box | 950–1150 | **1105–1185**, straight through under the duct |
| Three tail servos | in the tailcone | **1105–1185, above the wing box**, ahead of the engine |
| Wing root leading edge | not defined | 1040 at the centreline |
| Engine | 1200–1390 | **1196–1615** |
| Afterburner | 1390–1775 | **1625–2600** with a 300 mm closure, 133 mm clear diameter including 3 mm of ventilated space, 94 mm outside at the exit |
| Stabilator | 0.0154 m² | **0.038 m²**, mid-chord 2430, swept 45°, 5% thick |
| Fin | 0.0089 m² ventral | **0.029 m² dorsal**, mid-chord 2150, 20% chord rudder; no ventral fin |
| Drogue | tailcone, 2300–2600 | 2350–2596, in a housing behind the fin |
| Landing | wheeled dolly | Swing-down front skid, shoe at about 1065; inset pads at 775 and 1750, tail shoe at 2530; ground cradle for take-off |
| Static ports | none | Boom 330 mm ahead of the lip, 8 mm tube |
| Nose ballast | 1.00 kg | 3.02 kg at 130 |

The spar is the piece that unlocks the rest. The duct is slim enough for a one-piece
spar to pass beneath it, so no ring frame has to carry wing bending around an engine.

## Tail drive

No room exists for servos beside the afterburner, and its shell runs near 900 °C lit.
A pod on the tail was tried and cost about 45 N. Rods in outside fairings cost about 25 N.
The servos now sit in the cool bay above the spar. Titanium rods run aft inside the ring
of free space around the afterburner, to a hub on each side and to the rudder. Only beside
the engine, where there is no room, do they need shallow blisters 4.5 mm high. The hubs are
sunk 6 mm into the space the nozzle closure leaves.

| Check, Mach 1.1 at 3048 m | Result |
|---|---|
| Stabilator hinge moment, each side | 3.1 N·m |
| Servo | The 12 kg·cm (1.2 N·m) KST X20-12T is **too weak**. A [KST X20-7512](https://servodatabase.com/servos/kst?page=4) lists 7.35 N·m at 7.4 V in the same size, 2.4 times the load |
| Rudder, 5° | 4.4 N·m at most, 1.7 times margin. Limit travel to 5° above Mach 0.9 |
| 10 mm steel spindle | 421 MPa ultimate. Needs a hardened steel |
| Rod buckling, guides 200 mm apart | 4.0 times margin |
| Rod and tail torsion mode | About 290 Hz, without free play |
| Trim shift when the rods warm | 0.8° here, 1.0° in doc 48, equal on both sides, so trim must absorb it |

Loads assume a tail normal-force coefficient of 0.26. The spindle sits at 35% chord, so
the tail is slightly over-balanced below Mach 1 and must not lose its servo. Mass
balance, free play and flutter with real servos are not checked.

## Checks

| Check | Result |
|---|---|
| Fit: 38 CAD envelopes, every pair intersected | Pass. Tightest gaps beyond the allowances are 0.2 mm at the control rods and 0.5 mm at the engine, autopilot and skid bay |
| Tank holds 3.0 kg plus 8% | Pass, 4.07 L |
| CG, full to empty | 1197 to 1232 mm. 36 mm of travel fits the 40 mm band, barely |
| Static margin ≥ 12% MAC, nominal | Pass: 41% at low speed, **17% at Mach 0.9**, 47% at Mach 1.1 |
| Static margin, worst build tolerance and worst aft-body lift together, Mach 0.9 | **Fail, −37%**; −23% with the simulated neutral point |
| CG with every tolerance stacked the wrong way | **Fail**, 1137–1298 mm |
| Yaw stiffness | Pass, +0.13 per rad against an assumed 0.10 target |
| Aft body slope | Pass, 6.0° |
| Fuselage bending, 4g with full tail load | Pass: 960 N·m behind the wing box, 73 MPa ultimate against 107 MPa shell buckling; 95 against 121 MPa where carbon meets titanium, before hatches and joints |
| Trim at landing | Tail lift coefficient 0.21 for wing 1.0 |
| Avionics heights | Autopilot fits only on the [mini carrier](https://www.getfpv.com/new-arrivals-1/cubepilot-cube-mini-carrier-board.html) with the [Cube](https://docs.px4.io/v1.13/en/flight_controller/cubepilot_cube_orange), stacked height 40.1 mm. 6S pack has about 4 mm to spare |
| Landing attitude | **Tail first.** 10° nose up needed, tail touches at 1.8° (below) |
| Drag at Mach 1.05, 3048 m | See below; contract is 590 N at Mach 1.05 |

The CG failure is a weighing problem. One kilogram at the ballast station moves
the CG 56 mm, so the stacked error needs about ±1 kg of ballast adjustment
after weighing. **Weigh, then set ballast so the empty CG is at or ahead of 1242 mm**, which keeps 12%
margin at Mach 0.9 with the simulated neutral point. The nominal rear CG, 1232 mm, leaves 10 mm.

The simulation (doc 49, PR 8) supports the stability model below Mach 1:

| | Mach 0.6 | Mach 0.9 | Mach 1.05 |
|---|---|---|---|
| Neutral point, this model, mm | 1288 | 1259 | 1306 |
| Neutral point, simulated without friction, mm | 1290 | 1261 | 1333 |
| Static margin at 1232 mm, simulated | 37% | 18% | 65% |

The margin therefore jumps between Mach 0.9 and 1.05. Holding 4g at Mach 1.05 takes about 100 N from the
stabilators, a lift coefficient of 0.05. The servos are sized for 0.26, so torque and travel cover it.
Simulated yaw stiffness is +0.33 per rad at Mach 0.6 and +0.68 at Mach 1.05, above this model.
Aft-body lift is likely overstated in both, since neither has friction.

## Drag

| At Mach 1.05, 3048 m | N |
|---|---|
| Wave: body, wing, tail and outside parts | 204 |
| Body skin friction | 154 |
| Intake spill | 53 |
| Wing friction 40, tail friction 27 | 66 |
| Friction on blisters, hubs, drogue housing and pads | 8 |
| Base, gaps, boom, lift | 38 |
| **Total** | **524** |

The area rule only helps if wing and body pressures really cancel. The total assumes 60%
of that benefit, a judgement made in the propulsion work. Full cancellation gives 500 N and
none gives 560 N. The method has no validated error bound. Spill ignores lip suction, so it
is likely high.

The simulation in doc 49 makes the body much cheaper: 104 N of pressure drag with its spill, against
210 N from this method. The body's shallow dip does work. With wing and tail fitted, a smooth body of
the same nose, largest and tail radii makes 213 N of pressure drag against 196 N for this one, so the
dip saves about 17 N and stays. Use this method to compare shapes, and doc 49 for the drag level.

**These ranges are not the whole uncertainty.** The wave drag sum has not converged with the
number of harmonics, because the lip and base have slope steps. The model stops at 50:

| Harmonics | Full cancellation | 60% | None |
|---|---|---|---|
| 40 | 493 | 517 | 552 |
| **50, used** | **500** | **524** | **560** |
| 75 | 513 | 538 | 574 |
| 100 | 525 | 549 | 585 |

An independent area-rule check with cuts at the Mach 1.05 angle suggests 100 is too harsh
at this speed, so 50 is kept as a choice, not a result.

| Step | Total N | Full to no cancellation |
|---|---|---|
| First version, tail drive, pads and drogue missing | 537 | 484–617 |
| Everything placed outside the skin | 557 | 527–602 |
| **Rods buried, hubs sunk, pads inset, longer closure, 80 mm lip** | **524** | **500–560** |
| Limit: no outside parts at all | about 505 | 485–530 |

So the outside parts now cost about 18 N. The drogue housing is 9 N of that, the rest are
under 5 N each. Further slimming gains little.

The simulation points to the tail closure, stations 2150 to 2400, as the place to gain more. It makes
about 44 N on the bare body and wins back 15 N. The burner fills the body to station 2300, so a
gentler closure needs a longer nozzle or a longer body.

## Where the mass went

| | 18 §3.4 | Now | Reason |
|---|---|---|---|
| Engine | 4.90 | 5.40 | Current version sold |
| Afterburner with pump | 0.83 | 3.20 | Propulsion CAD gives 2.2 kg of metal; 0.33 kg of heat wrap (doc 48); the rest is allowance |
| Fuel | 1.62 | 3.00 | Sortie with one go-around needs 2.86 kg at 1700 K, 2.99 kg at 1800 K (doc 47) |
| Fuselage | 2.50 | 2.99 | 0.7 mm carbon to station 1400, 0.4 mm titanium aft, 0.55 kg frames, 0.20 kg burner frame and foil |
| Nose ballast | 1.00 | 3.02 | Offsets the tail |
| Tail surfaces, hubs, rods, servos | 0.20 | 1.12 | Bigger tail, and the drive was missing |
| Front skid, pads and tail shoe | 0.35 | 1.26 | Front skid 0.81 with its frame (doc 55); the cradle stays on the ground |
| Drogue | none | 0.17 | Was missing |
| Intake duct | none | 0.35 | Was missing |
| Everything else | 2.20 | 2.56 | 6S battery, static boom, thicker wing skin |
| **Start mass** | **13.60** | **23.07** | Limit is 25 kg |

Only the engine and afterburner figures trace to a supplier or a component
estimate. The rest are allowances to be replaced by weighed parts.

## Landing attitude

At a lift coefficient of 1.0 the aircraft must sit about 10° nose up. With belly pads the
tail touches at 1.8°, so the tail lands first and the front drops. The landing work (doc 51)
puts the front pad down at about 1.5 to 2.2 m/s, which needs 45 to 80 mm of damped travel
to stay under 3 g. Fixed pads cannot do that.

The layout has a front skid that swings down for landing, stowed in a 254 × 44 × 40 mm bay
under the duct, in the gap the tank leaves. Doc 55 (PR 2) works it out: the arm pivots at 863 mm
with the shoe trailing, and a slipping friction pack absorbs the drop, because the bay is
too shallow for a damper. It weighs about 0.81 kg with its frame and fits the bay on paper with
2 to 5 mm to spare. It is not yet drawn in CAD here. A fixed pad ahead of the bay guards
against tipping on soft ground and takes the front of the cradle.

The tail shoe takes the first hit, about 0.8 kN at 1 m/s and up to 3.1 kN on a much stiffer
mount. It sits under the nozzle, so it needs a soft mount that survives the heat.

The cradle must hold the aircraft at about 10° for take-off, which doc 51 adopts. Landing
flat instead would raise touchdown far above 60 m/s. Wing tips allow only 5° of bank
on the fixed pads.

## Alternatives tried

| Change from the proposed layout | Drag N | Start kg | Ballast kg | Aft CG mm | Touchdown m/s |
|---|---|---|---|---|---|
| Proposed | 522 | 23.0 | 2.96 | 1236 | 60 |
| Wing 0.18 m² | 546 | 23.4 | 3.14 | 1226 | 53 |
| Wing 0.20 m² | 558 | 23.5 | 3.21 | 1223 | 51 |
| Fallback with wheels | 530 | 23.3 | 2.99 | 1234 | 60 |
| Nozzle closure 250 mm instead of 300 | 563 | 22.6 | 2.54 | 1282 | 59 |
| Nozzle closure 350 mm | 520 | 23.4 | 3.39 | 1193 | 60 |
| Body 2.30 m | 548 | 25.4 | 5.74 | 946 | 63 |
| Body 2.80 m | 527 | 22.2 | 1.79 | 1425 | 59 |
| Stabilator 0.025 m² | 513 | 23.5 | 3.57 | 1198 | 61 |
| Afterburner hot section 1.5 kg, not 2.6 | 522 | 21.1 | 2.11 | 1236 | 57 |
| Lighter P550-PRO-GH engine, 4.90 kg | 522 | 22.4 | 2.88 | 1236 | 59 |

Differences under about 15 N are within the scatter of the search. Touchdown assumes a lift
coefficient of 1.0 at 1500 m elevation. The wing stays at 0.14 m²: 0.18 m² would lower
touchdown by 7 m/s but there is no thrust margin to pay for it.

The best ways to save mass are a lighter hot section, 1.8 kg overall per kilogram, and
the GH engine, 0.6 kg. JetCat must say how that version differs. A 2.80 m body saves 0.8 kg for
about the same drag and is worth another look once drag is measured. A 2.30 m body would
hold the old CG station but costs 2.3 kg and 26 N, so moving the CG target is the better trade.

**Fuel for the 1800 K option.** Its sortie leaves nothing in a 3.0 kg fill. A 3.15 kg fill needs
4.2 L with 8% spare, so the tank would start at about 808 mm instead of 819 mm and the avionics
bay would move a few millimetres forward. Fuel burn then moves the CG 38 mm, still inside the
band. Make this change only if the stand test proves 1800 K.

The burner has since grown to about 3.3 kg installed. The mass table has 3.2 kg, so expect
about 0.2 kg more at the start, ballast included.

The wheeled fallback needs the space under the duct, so its tank covers only 55% of the ring
and is longer. Fuel burn then moves the CG 45 mm, outside the 40 mm band. Its legs, doors
and nose gear are not modelled, and the set in doc 51 is rated to 17 kg.

## What still does not work

1. **Tail-first landing**, above. The front skid and tail shoe need a design and a drop test.
   The pivot frame near 863 mm carries 125 N·m and 0.65 kN from the arm, and the aft end of
   the bay about 1.9 kN if the skid stays closed. Neither frame is designed.
2. **Engine mounting has 5.5 mm of radius.** JetCat's mounting drawing is needed.
   The 45 mm bolt circle in I-01 and I-03 has no supplier source.
3. **Afterburner length depends on JetCat.** It assumes the stock exhaust cone comes
   off. Whether 419 mm includes that cone is unknown.
4. **The drogue bay is 28 × 30 × 246 mm and sits on hot skin.** That is a firm pack for an
   assumed 0.11 kg of canopy and riser. Try packing it, and measure the bay temperature.
5. **Thrust margin rests on an unmeasured drag and an untested burner** (docs 47 and 49). The drogue housing costs 9 N. It stays: doc 51
   accepts a record flight without it only after skid friction of 0.25 or more and the stall
   speed are measured, and removal is Luke's decision.
6. **Heat at the tail** is worked out in doc 48 (PR 7), by estimate and not by test. A 3 mm wrap now
   covers the burner to the throat ring. The airframe must provide:
   - a frame at station 2280 with three recessed lugs, now in the CAD, for the burner links;
   - the sunk hub boss held to 0.5 mm, because only 1.5 mm is left when hot;
   - titanium stabilator root ribs, with no epoxy within 30 mm of the hub (pivots reach
     433 K after shutdown, 466 K with poor insulation);
   - titanium skin aft of station 1400 and a bright foil in the engine gap, both in the mass table;
   - the tail shoe on stand-offs, and an open exit round the nozzle for 33 g/s of air.

   After each run the drogue canopy must come out within a minute, or a blower must run.
   Ground burns always need the blower. JetCat's engine case temperature is unknown.
7. **Fuel lines pass the avionics bay.** They need a continuous sleeve with an outside drain.
8. **Control authority in roll, and flutter with free play**, are not checked.

## Interface changes made

Approved by Luke on 2026-12-27 and applied to 18 and INTERFACES.

| Interface | Change |
|---|---|
| 18 §3.1 | Max diameter 193 mm; new body table; no waist |
| 18 §2.3 | Thrust at least 650 N and drag at most 590 N, both at Mach 1.05, instead of 450 N and 430 N |
| 18 §3.4, §6 | New mass table; CG target 1215 ± 20 mm |
| I-01 | Engine 1196–1615 mm; real mount pattern from JetCat |
| I-02 | Lip 80 mm at station 0, duct 88 mm |
| I-03 | Afterburner 1625–2600 mm, 133 mm clear |
| I-04 | Spar 1105–1185 mm, one piece, 51 mm below the axis |
| I-05 | Stabilator 0.038 m² at 2430 mm; dorsal fin and rudder added; servos at 1105–1185 mm |
| I-06, I-07 | Tank 819–1100 mm; avionics 685–810 mm |
| I-09, I-10, I-11 | Cradle, front skid, pads, tail shoe and drogue as above. The cradle needs Boom's ruling |

## Evidence that would close it

JetCat installation drawing and weighed engine; weighed parts and a trimmed CG;
tunnel or CFD drag, neutral point and yaw stiffness at Mach 0.3, 0.9 and 1.1; detailed
assembly CAD with frames; a tail drive bench test at load and temperature; 40's stiffness tests.
