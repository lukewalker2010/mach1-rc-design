# Mach 1 RC — Program Requirements & Engineering Re-Baseline (v3.0)

**Author:** Program engineering (AI-driven design verification, 2026-08-06)
**Supersedes:** Contradictory values in 01 / 04 / 05 / 06 / 07 / 10 / 11 / 12 / 13 / 14 / 15 / 17 where noted.
**Status:** ⚠️ DESIGN NOT YET MANUFACTURABLE AS DOCUMENTED — this document is the disposition.

> **2026-12-27, v3.0:** Luke approved the integrated layout of [41](41_integrated_layout.md) as the
> baseline. §2 to §6 now describe that aircraft: 23.07 kg at the start, a 110 mm afterburner
> and a ground cradle. Values are estimates and simulation. Nothing has been built, weighed or
> run, and no R01–R16 finding is closed. The v2.0 text is in git at `c7c8612`; its mass table is
> kept in `proposals/mass/baseline_v2_mass_rows.csv`.

> **2026-09-16 review:** requirements and mating dimensions remain the coordination
> contract; calculated feasibility claims below are preliminary, not release
> evidence. See `25_readiness_review.md` (R01–R16), corrected structure in 20,
> measurement corrections in 26, and release records in 27. The mould's zero-radius
> station and rib/spar interference are unresolved P0 items.
> Static bench thrust alone does not verify flight thrust. Low-speed approach/
> landing numbers below are requirements to close, not a demonstrated envelope.

> **One-line verdict:** Single-P550-PRO + **afterburner** is the selected development concept. Its thrust, drag, structure, CG and recovery requirements have not been demonstrated together. This document sets design contracts; meeting them must be established by the closure work in 25, not assumed from the original estimates below.

---

## 1. Mission Rules (from the published prize terms)

Source: [boomsupersonic.com/prize](https://boomsupersonic.com/prize), read 2026-12-27.
Corrected on that date; compliance status is in [39](39_prize_design_review.md) §2.
The page incorporates a separate Measurement & Verification Protocol but does not
link it. **Obtain it from Boom before freezing instrumentation.** Section numbers
are those of the prize terms.

| # | Rule | Engineering translation | Where verified |
|---|------|--------------------------|----------------|
| 01 | **Break the barrier, level (3.4).** True Mach ≥ 1.0 held continuously for ≥ 5 s. From first exceeding M0.8 to the end of the supersonic segment: never more than 10 m below the highest altitude reached, no net altitude loss, no descent used to gain or hold speed. Climbing is allowed. | Net thrust > drag at M ≥ 1.05 for ≥ 5 s, level or climbing. Fly a slight climb so that altitude error cannot break the rule. | §2, §6, 39 |
| 02 | **Air-breathing power (3.2).** No rocket, onboard oxidizer, stored high-pressure gas thrust or steam injection. Liquid fuel (gaseous hydrogen also allowed). | JetCat P550-PRO on Jet A1. Afterburning is not mentioned in the terms; ask Boom to confirm it. | §2, docs 13–17 |
| 03 | **Land intact (3.6).** Controlled landing, then fly again without replacing major components: primary wing, fuselage or empennage structure, engine, flight-control computer. | Landing loads within structure and skid capability; no flight-computer swap between flights. | §5.4 |
| 04 | **Do it again (3.5, 3.6).** Same airframe, same day between sunrise and sunset, supersonic segments on reciprocal headings (180° ± 10°). Refuelling and minor repairs allowed. The panel inspects between flights. | Fuel for **one** sortie plus reserve is enough. Turnaround must allow for inspection. | §5.5, §6 |
| 05 | **Nothing separates (3.1).** No component may be "jettisoned, dropped, or separated at any point"; only fuel may be shed in flight. | No in-flight dolly release and no drogue jettison or weak link. | 08, 39 F2 |
| 06 | **Own control and power (3.1).** The aircraft takes off, flies and comes to a stop under its own control and power. | Launch aids are not addressed in the terms. Get a written ruling before relying on a ground dolly. | 08, 39 F2 |
| C1 | **MTOW ≤ 25 kg**, including fuel **and landing gear**. | Baseline start mass 23.07 kg, so 1.9 kg is spare. Nothing has been weighed. | §3 |
| C2 | **Fixed-wing airplane** (aerodynamic lift). | Wing planform per §3.2. | §3 |
| C3 | **Human operator with continuous command and immediate abort (3.3).** Stability augmentation, autopilot and pre-programmed profiles are allowed. | Explicit abort chain; an automatic level or climbing dash profile is permitted. | §5.3 |
| C4 | **Verification (3.7).** Calibrated air data, or GNSS with atmospheric data; sealed loggers. The FAQ expects indicated Mach ≥ 1.02 nominally. Raw data goes to the panel after each attempt. | Plan the dash at M ≥ 1.05 so the 1.02 margin survives measurement error. | §5.1, 26 |
| C5 | **Eligibility (2.1, 2.2, 2.4).** U.S. persons only; no corporate, venture, institutional or government funding; most airframe fabrication and assembly by team members. Bought engines, servos, avionics and hardware are excluded from that count. | Keep build logs, photos and receipts from the first part. Free or discounted company goods may count as sponsorship: ask first. | records/ |
| C6 | **Registration and notice (2.7, 3.8).** Register before attempting; agree date and venue with at least 30 days' lead; show compliance with all applicable regulations. Open until awarded or 2030-12-31. | See 39 F9 for airspace. | — |

---

## 2. Propulsion / Drag Closure (the make-or-break)

Conditions: 3048 m (10,000 ft), standard day, static pressure 69.7 kPa, speed of sound 328 m/s.

### 2.1 Thrust

| Quantity | Value | Source |
|---|---|---|
| Installed air flow at M1.05 | **1.05 kg/s** | 47, 49 |
| Net thrust at M1.05, burner at 1700 K, 88 mm throat | **650 N** (estimate) | 47 |
| Same at 1800 K, 90 mm throat, stand-test target only | about 30 N more | 46 §8 |
| Net thrust unlit at M0.60, fixed 88 mm throat | 175 N | 46 §2 |
| Burner fuel at 1700 K | 25 g/s at 80% efficiency, 34 g/s at 60% | 46 §4 |

The throat is fixed, so the aircraft is weak unlit and must light at about M0.5–0.6.
The v2.0 figures (257 N dry, 465 N wet) left out nozzle pressure thrust, and the 80 mm
burner they assumed cannot pass the engine flow (39 F1/F3, 44, 45). An air flow of
0.69 kg/s, used in 14 and 17, is also wrong.

### 2.2 Drag

| At M1.05 | Drag | Thrust | Spare |
|---|---|---|---|
| **Flow simulation (49), working figure** | **510 N** (455–589) | 650 N | **+140 N** |
| Area rule (47), older method | 585 N (533–664) | 650 N | +64 N |

With losses varied, 94% of cases reach M1.05 using the simulated drag and 37% using the area rule.
In air 15 K warmer those fall to 52% and 4%. The shares assume the burner works (47).

### 2.3 Hard contracts (non-negotiable)

1. **Net thrust ≥ 650 N at M1.05, 3048 m.** Verify on the stand, then convert to flight with a
   cycle fitted to the stand data (44). Static thrust alone does not show it.
2. **Drag ≤ 590 N at M1.05, 3048 m.** This is the top of the simulated range and leaves 10% of
   drag in reserve against 650 N. It replaces 430 N, which no configuration studied here meets (44).
3. **Go or no-go:** no Mach 1 attempt unless measured thrust, converted to M1.05, exceeds the best
   drag estimate by at least 10%. If the burner cannot hold 1500 K, stop and use the fallbacks in 45 §5.
4. **Dash:** 10,000–12,000 ft, on a standard or colder day.
5. **Hold a corrected Mach of 1.05 for 7 s**, never below 1.02, in a slight climb (52).

---

## 3. Airframe Re-Baseline (corrected geometry)

### 3.1 Fuselage

Station 0 is the intake lip. **Controlled body table:** `proposals/geometry/integrated_layout/body_stations.csv`,
generated by `tools/integrated_layout.py`. Reference CAD is in the same folder.

| Station mm | Outside diameter mm |
|---|---|
| 0 | 81.6 |
| 300 | 132.7 |
| 700 | 177.3 |
| 1100 | 191.6 |
| 1200 | 189.2 |
| 1400 | 192.5 |
| 1600 | 189.6 |
| 1800 | 183.9 |
| 2000 | 175.3 |
| 2200 | 159.8 |
| 2400 | 126.2 |
| 2600 | 104.4 |

| Parameter | Baseline |
|---|---|
| Length | **2600 mm** |
| Maximum outside diameter | **193 mm**, near station 1440 |
| Intake | 80 mm lip at station 0, 88 mm straight duct on the axis |
| Engine | 1196–1615 mm. JetCat lists 419 mm length and 175 mm diameter |
| Afterburner | 1625–2600 mm, 133 mm clear, ending at the tail |
| Skin | 0.7 mm carbon to station 1400, 0.4 mm titanium aft |
| Shape | The shallow dip near station 1200 saves about 17 N and stays (49) |

The old mould data does not match this body. It must be regenerated before tooling (§7 D3).

### 3.2 Wing (F-104-style thin, internally consistent planform)

The documented planform (S=0.095, b=0.9, Λ=14.6°, c_r=0.211) is **numerically impossible** (geometry gives c_r = 1.73 m). Baseline planform, unchanged in v3.0:

| Parameter | Value | 
|---|---|
| Span b | 0.95 m |
| Area S | 0.14 m² |
| Taper λ | 0.40 |
| Root chord c_r | 0.210 m (`2S/(b(1+λ))`) |
| Tip chord c_t | 0.084 m |
| LE sweep Λ | 30° (subsonic LE to M 1.15; F-104-proven thin-wing approach) |
| Airfoil | biconvex 4% t/c (root thickness 8.4 mm — fits a box spar) |
| MAC | 0.156 m |
| Root leading edge, at the centreline | station 1040 mm |
| Wing loading @ 23.07 kg | 165 kg/m² |
| Re @ M1/10 kft | ~3×10⁶ |

**Structure (40, 41):**
- One-piece spar, 80 mm wide at stations 1105–1185 mm, straight through 51 mm below the axis, under the duct.
- Box spar with a bonded stiff core of about 110 kg/m³. The hollow box of 37 buckles at about 14 MPa.
- Skins at least 0.8 mm at ±45°, set by flutter.
- Caps: 65 mm wide at 500 MPa design stress, or 51 mm at 600 MPa. The laminate needs its own tests.
- Centreline bending at 23.07 kg: 92 N·m at 4g limit, 138 N·m at 6g ultimate. Size for 150 N·m ultimate.
- The committed rib drawings (`wing_rib_R*.dxf`) predate this and are not usable.

### 3.3 Tail

| | Stabilators (pair) | Dorsal fin |
|---|---|---|
| Exposed area | 0.038 m² | 0.029 m², rudder 20% chord |
| Mid-chord station | 2430 mm | 2150 mm |
| Height or half-span, exposed | 188 mm each | 173 mm |
| Sweep, taper | 45°, 0.43 | 45°, 0.43 |
| Thickness | 5% | 4% |

- There is no ventral fin. The v2.0 fin left the aircraft unstable in yaw.
- Each stabilator turns on a 10 mm hardened steel spindle at 35% chord. Root ribs are titanium.
- Three servos of at least 7 N·m stall torque (KST X20-7512 is the candidate) sit above the spar at
  1105–1185 mm. Titanium rods run aft in the ring of free space round the afterburner.
- Hinge load is about 3.1 N·m a side at M1.1. Limit rudder travel to 5° above M0.9.
- The committed `STA_*` drawings are for a smaller tail and are not usable.

### 3.4 Mass budget (start mass 23.07 kg)

| Component | Mass (kg) | Station (m) | Moment (kg·m) |
|---|---|---|---|
| P550-PRO engine | 5.400 | 1.4055 | 7.590 |
| Afterburner hot section, with heat wrap | 2.600 | 2.0881 | 5.429 |
| Afterburner pump, valves and igniter | 0.600 | 0.5800 | 0.348 |
| Wing and spar | 0.600 | 1.2164 | 0.730 |
| Stabilator panels | 0.246 | 2.4300 | 0.598 |
| Fin and rudder | 0.146 | 2.1500 | 0.314 |
| Stabilator hubs and frames | 0.240 | 2.4140 | 0.579 |
| Rods, guides and blisters | 0.220 | 1.8700 | 0.411 |
| Tail servos and links | 0.260 | 1.1450 | 0.298 |
| Forward fuselage skin | 0.931 | 0.7738 | 0.720 |
| Aft metal skin | 1.313 | 1.9435 | 2.552 |
| Frames and hatches | 0.550 | 1.4500 | 0.797 |
| Burner link frame and engine-bay foil | 0.200 | 1.9500 | 0.390 |
| Intake duct | 0.354 | 0.5980 | 0.212 |
| Fuel (3.0 kg Jet A1) | 3.000 | 0.9595 | 2.878 |
| Fuel system | 0.500 | 0.5800 | 0.290 |
| Avionics and batteries | 1.100 | 0.7450 | 0.820 |
| Static boom | 0.060 | -0.1650 | -0.010 |
| Front landing skid | 0.810 | 0.9300 | 0.753 |
| Belly pads and tail shoe | 0.450 | 1.7067 | 0.768 |
| Drogue, riser and door lock | 0.170 | 2.4730 | 0.420 |
| Nose ballast (tungsten) | 3.020 | 0.1300 | 0.393 |
| Miscellaneous | 0.300 | 1.1050 | 0.331 |
| **Total** | **23.07** | | **27.612** |

| State | Mass | CG |
|---|---|---|
| Full fuel | 23.07 kg | 1197 mm |
| No fuel | 20.07 kg | 1232 mm |

- **CG contract: 1215 ± 20 mm at every fuel load.** Both ends pass, with about 2 mm to spare.
- **Static margin ≥ 12% MAC** from M0.15 to M1.1. Nominal: 41% at low speed, 17% at M0.9, 47% at M1.1.
- **Weigh the finished aircraft and set ballast before flight.** With every tolerance stacked the wrong
  way the CG would span 1137–1298 mm and the aircraft would be unstable at M0.9.
- The burner is now estimated at about 0.1 kg more than listed (46). Expect about 0.2 kg more at the start.
- Only the engine mass is a supplier figure. Replace each row with a weighed part as it is made.

Source: `tools/integrated_layout.py`; a test keeps this table and that model equal.

---

## 4. Interface Control (who owns what boundary)

See `INTERFACES.md`. The five subsystem ownership boundaries:

| Subsystem | Engineer owner | Interfaces owned | Key mating dimensions |
|---|---|---|---|
| **A. Airframe** (wing/fuse/tail) | E1 | fuselage stations 0–2600 mm; intake and duct; spar 1105–1185 mm; stabilator 2430 mm; fin 2150 mm | body table §3.1; burner link frame at 2280 mm |
| **B. Propulsion + afterburner** | E2 | engine 1196–1615 mm; afterburner 1625–2600 mm; pump bay 520–640 mm | thrust ≥ 650 N at M1.05; 133 mm clear bore |
| **C. Systems** (fuel/avionics/M&V) | E3 | tank 819–1100 mm; avionics 685–810 mm; boom 330 mm ahead of the lip | burner fuel up to 35 g/s; two Mach methods, sealed loggers |
| **D. Launch & recovery** | E4 | ground cradle, front skid, pads, tail shoe, drogue | touchdown about 60–67 m/s; 1500 m surface |
| **E. Manufacturing & QC** | E5 | all STEP/DXF/mould data; tooling; tolerances | CNC mould surfaces; hot-section fabrication |

---

## 5. Verification & Instrumentation (M&V protocol compliance)

### 5.1 Measurement chain (required by protocol)
- **Airspeed/Mach:** calibrated pitot-static (Eagle Tree + MS4525DO) on a **boom reaching 330 mm ahead of the lip, with static ports (52)**, **plus total air temperature (TAT) probe** — Mach from `M = √(5·((Pt/P)²/⁷ − 1))` with total-temp cross-check. **TAT is currently missing from the design** → add Rosenount-style TAT probe (Aspen/OpenCanopy or equivalent), calibrated on a bench vs known TAS.
- **Speed certification:** GPS at ≥10 Hz with Doppler-velocity logging (u-blox M8P `NAV-PVT`), dual-redundant loggers: Cube blackbox SD + independent sealed logger (e.g., two independent OpenLog/byteflight devices with write-once SD, sealed after each flight). Barometric + GPS cross-check; log at ≥50 Hz during the dash window.
- **Altitude-loss check (rule 01):** barometric altitude from the sealed logger at 50 Hz — from first exceeding M0.8 to the end of the supersonic segment it must never be more than 10 m below the highest altitude reached, with no net loss (rule 01). *Corrected 2026-12-27; the earlier "monotonic non-decreasing" test was stricter than the rule and unmeasurable.*
- **Second method:** GNSS speed with measured wind and temperature, independent of the pitot system (52).
- **Reciprocal runs:** two sorties, opposite headings (≤60 min apart), same day. Report both; the protocol uses the reciprocal pair.

### 5.2 Instruments to add to BOM (not in 09)
| Item | Est. cost |
|---|---|
| TAT probe + interface | $40 |
| 2× sealed SD data loggers | $60 |
| FPV VTX + camera + ground goggles | $150 |
| 3.0 kg tungsten nose ballast | requote; was $300 for 1.0 kg |
| Afterburner pump, at least 35 g/s at 10 bar | none selected; the ZY-4S is too weak (46 §4) |
| Drogue door servo, ignition pack, 6S pack and 12 V step-down supply | see 50, 54; no nozzle servo |

### 5.3 Pilot & control
- **FPV mandatory** (13:191 — visual control impossible at Mach 1). Add FPV VTX 5.8 GHz.
- RC: 2.4 GHz FASSTest for command; 900 MHz RFD900x for telemetry/abort relay; **range verified to 1.5 times the longest distance in the flight plan** (53). The dash alone covers about 6–13 km (39 F8).
- **Abort authority:** pilot command closes the afterburner fuel valve and brings the throttle to idle in <0.5 s, through a series switch independent of the controller (53). Loss of radio does the same.

### 5.4 Take-off, landing & recovery (rules 03, 05, 06)
- **Take-off:** from a ground cradle that holds the aircraft about 10° nose up and never leaves the ground.
  Boom has not ruled on it. Get a written answer first. Wheels (51 option C) are the fallback.
- **Touchdown:** 1.15 × the measured stall speed. Prediction is 60–67 m/s at 20.37 kg and 1500 m elevation,
  for a maximum lift coefficient of 1.0 to 0.8. The former 30 m/s limit cannot be met with this wing.
- **Surface:** 1500 m, straight, hard and dry. This replaces the 60 m stop.
- **Attitude:** the tail touches first, then the swing-down front skid (55). Design sink speed is 1.0 m/s.
- **Drogue:** 0.6 m canopy, opened after touchdown only, below 60 m/s, with a mechanical door lock. It stays
  attached. 1 kN hardpoint. Fly every test with it (51).

### 5.5 Same-day reuse (rule 04)
- Fuel: 3.0 kg for **one** sortie with one go-around; 2.86 kg is needed at 1700 K (47). Refuel between flights.
- Afterburner: about 20 s lit per dash, cut-off limit 25 s (53). Liner and shell are short-life parts, inspected before every burn.
- Tail heat: limits, wrap and ventilation per 48. **No ground burn without a 33 g/s blower.** After landing take
  out the drogue canopy or start the blower within one minute.
- Turnaround checklist: 53, 55 and the panel's inspection.

---

## 6. Flight Test Plan (envelope expansion to the record)

| Phase | What | Gate to pass before next |
|---|---|---|
| G0 | Bench: AB cold-flow, fuel spray, ignition, 20 s wet runs ×3 (17 §3a) | converted thrust ≥ 650 N at M1.05 (§2.3); tail temperatures inside 48 limits; flame held at air-start pressure (46 §8) |
| G1 | Ground: full-power runs, AB cycling on test stand, CG/weigh-off at both fuel loads | CG 1215 ±20 mm at both fuel loads, on scales |
| G2 | Skid drop tests (55), then cradle runs and aborts, 30→50 m/s | drop-test limits met; every abort stops inside 1500 m |
| G3 | Envelope: M0.5→0.8 dives/level at 8 kft; flutter checkpoints | stable, no oscillation |
| G4 | Transonic probes: M0.85, 0.92, 0.97 level at 10–12 kft, burner lit (unlit thrust is too low) | stable at M0.9, where the static margin is smallest; drag from flight inside §2.3 |
| G5 | **First M1.0+ dash (wet), 5 s sustain** | TAT/Mach log confirms M > 1.0 for 5 s, no altitude loss |
| G6 | **Reciprocal second sortie, same day** | full protocol pass, only minor repairs |
| G7 | Sustained M1.05–1.10 × 2 sorties | record verified |

---

## 7. Audit Dispositions (every material finding from the 2026-08-06 audit)

This table is history. Where a fix below differs from §2 to §6, the sections above win. In particular D7, D8,
D9, D11, D12 and D20 are replaced by the v3.0 layout, afterburner and cradle.

Priority P0 = must fix before build, P1 = fix before flight, P2 = correct in docs.

| # | Finding (source) | Fix | Pri |
|---|---|---|---|
| D1 | Wing spar unbuildable: rod on neutral axis, rods > rib thicknesses, 3 contradictory locations (04:76-112, 03:168/219, 02:90) | Box spar per §3.2; rib holes ≥ spar; single assembly sequence defined | P0 |
| D2 | Stabilator impossible geometry (06:204/310/347-375) | 6% t/c or external-clevis Ti stabilator §3.3; regen STA_MID | P0 |
| D3 | Fuselage mould data ≠ design: nose ogive, waist pinch off-station, boat-tail table wrong (fuselage_manufacturing/01 vs 05) | Re-derive all mould tables from 05 + §3.1 equations; regenerate | P0 |
| D4 | Structural/aero analyses (10, 12) on different aircraft (S=0.11, b=1.0, Λ=60°) than build (S=0.14, b=0.95, Λ=30°) | Re-run 10 & 12 on the re-baselined geometry | P0 |
| D5 | T–D margin +7.8 N bogus (01:63) | Replace with §2 closure; wet-thrust is the gating metric | P0 |
| D6 | Mass/CG contradictions: MTOW 12.2–13.8, wing 0.2–1.2 kg, stab 55 g–0.3 kg, load factors 4g–15g | Use §3.4 mass/CG table as the single source of truth | P0 |
| D7 | CG unstable; 5.8–11.2 kg ballast (07:223, 17:474) | Engine-forward layout §3.4 → 1.0 kg ballast, SM 16% MAC | P0 |
| D8 | AB fuel pump contradiction: 17:436 taps engine pump (max 27.5 g/s, 13:160) — physically impossible for AB | **Dedicated Speck ZY-4S-12V** (15:93) supplies AB; 17's "eliminate pump" is void | P0 |
| D9 | ṁ = 0.69 kg/s in 14/17 vs 1.10 in 13 | Re-run all AB thermal/thrust at ṁ 1.10; AB fuel 27 g/s | P0 |
| D10 | No TAT, no sealed loggers, no FPV; BVR piloting unverified (M&V fail) | §5.2 items added; range test >4 km | P0 |
| D11 | Landing speed 15–75 m/s contradiction; drogue not achieving its design speed; supersonic deploy risk (08) | §5.4 envelope; TAS-gated deployment | P0 |
| D12 | Dolly abort: no braking/chute during launch roll (08:60) | Add dolly brakes + pull-pin cable abort | P0 |
| D13 | No engine-bay firewall/insulation though 10:159-174 requires it (05) | Metal firewall BH6 + ceramic blanket + metal tailpipe | P0 |
| D14 | Wing DXF/CSV/md mismatches (81 vs 21 points; missing core-offset webs/flanges; 01:21, 01:235-239) | Regenerate net-part DXFs | P1 |
| D15 | Mould draft: 2.2 m zero-draft female mould (05:599, 02:189) | Add 0.5–1° draft or split fore/aft | P1 |
| D16 | Cure-pressure contradiction: 6 bar autoclave (03:27) vs −0.9 bar vacuum (02:189) | Commit to one: 3 bar autoclave wing, or wet-layup with Vf knockdown | P1 |
| D17 | BH1 thickness 1.0 vs 0.8 mm; M5 tapped into 1 mm carbon vs nut-plates (05 vs manuf) | Nut-plates everywhere; reconcile thickness | P1 |
| D18 | Wing planform numerically impossible (S/b/Λ/c_r inconsistent) | §3.2 planform is authoritative | P1 |
| D19 | BOM missing: AB system, ballast, TAT/loggers/FPV, iris/drogue servos, CDI pack, BEC (09) | Add per §5.2 + 15:652 + 16:1119 | P1 |
| D20 | Fuel: tank 1.2/1.5/2.0 L contradiction; bladder vent undersized for AB flow | 2.0 L bladder, vent sized for 83 ml/s, fuel return line per JetCat install | P1 |
| D21 | Wing mass over-estimated 3× (04:320 double-counts planform) | Use §3.4 masses | P2 |
| D22 | Stabilator t(z) interpolation wrong (stabilator_manufacturing/01:62-67) | Fix formula; regen mould stations | P2 |
| D23 | 09 cost math errors ($174 vs $214 etc.) | Re-sum; program cost ~$9,500 | P2 |
| D24 | Dead/broken BOM links (Eagle Tree dead, Futaba R7018SB risk) | Re-verify purchases; list alternates | P2 |

---

## 8. Next actions (owners)

| Action | Owner | Deliverable |
|---|---|---|
| Design frames, hatches and joints for the §3 layout | E1 + AI | assembly CAD |
| Afterburner stand build and thrust validation (§2.3) | E2 | test report |
| Re-generate mould/rib/DXF data from corrected equations | E5 | net-part DXF + mould STEP |
| Update BOM + add §5.2/§7 items | E3 | BOM v2 |
| Build & integrate per G0–G7 test plan | all | flight test log |

*This document, `INTERFACES.md`, and `AGENTS.md` form the coordination contract for the 5-engineer + AI team. All future changes must be reviewed against this baseline via PR.*
