# INTERFACES.md — Subsystem Interface Control (Mach 1 RC)

**Authority:** `18_program_requirements.md` §4. Any change to a value below is a **P0 change** and requires a cross-team review (owning engineer + affected interface owners) before merge. One coordinate system everywhere: origin = nose tip (the intake lip plane), +X aft, +Z up. Units mm (CAD) / m, kg, N, K (analysis).

---

**2026-12-27:** the values below were changed together to the layout of [41](41_integrated_layout.md),
approved by Luke. Station 0 is the intake lip. "OPEN" marks a value nobody has yet.

## 1. Interface inventory

| Ifc | Boundary | Mating owner → Owner | Key dimensions (must not change unilaterally) |
|---|---|---|---|
| I-01 | **Engine mount** → fuselage | Propulsion (E2) → Airframe (E1) | Engine at stations **1196–1615 mm**, 175 mm diameter, 5.5 mm radial space. **Mount pattern OPEN:** needs JetCat's installation drawing. The former 45 mm bolt circle had no supplier source |
| I-02 | **Intake duct** nose → engine | Airframe (E1) → Propulsion (E2) | Lip **Ø80 mm inside at station 0**; opens to **Ø88 mm** by about 350 mm; straight on the axis to the engine face at 1196 mm |
| I-03 | **Afterburner** → engine and tail | Propulsion (E2) → Airframe (E1) | Stations **1625–2600 mm**, **Ø133 mm clear** including 3 mm of ventilated space, 300 mm closure, Ø94 mm hardware at the exit with an open ring round it; fixed throat Ø88 mm (exchangeable ring, 90 mm at most). Rear support links on a frame at **2280 mm** with three recessed lugs. 33 g/s ventilation. Joint to the engine OPEN: assumes the stock exhaust cone comes off (46) |
| I-04 | **Wing spar** → fuselage | Airframe (E1) → Airframe (E1) | One-piece spar, 80 mm wide at stations **1105–1185 mm**, 51 mm below the axis, passing under the duct; root leading edge at 1040 mm on the centreline. Bolts and inserts OPEN |
| I-05 | **Tail** → fuselage | Airframe (E1) → Airframe (E1) | Stabilators 0.038 m², mid-chord **2430 mm**, 10 mm steel spindles at 35% chord, hubs sunk 6 mm; dorsal fin 0.029 m² with rudder, mid-chord **2150 mm**; three servos ≥7 N·m (KST X20-7512 candidate) at **1105–1185 mm above the spar**; rods in the 9 mm ring round the afterburner |
| I-06 | **Fuel tank** → fuselage + systems | Systems (E3) → Airframe (E1) | **3.0 kg (3.7 L) in 4.07 L at stations 819–1100 mm**, 85% of the ring round the duct, open at the bottom for the skid bay; lines past the avionics in a continuous drained sleeve |
| I-07 | **Avionics and pump bays** | Systems (E3) → Airframe (E1) | Avionics and batteries **685–810 mm**, round the duct; pumps and valves **520–640 mm** in a sealed, drained bay; ballast at 130 mm; boom **330 mm ahead of the lip** with pitot and static ports. Temperature probe and logger positions OPEN |
| I-08 | **M&V data chain** | Systems (E3) owns | TAT + pitot-static + GPS ≥10 Hz + 2× sealed loggers @50 Hz; second Mach method from GNSS, wind and temperature; calibrated per 18 §5.1, 52 |
| I-09 | **Ground cradle** → belly | Launch/Recovery (E4) → Airframe (E1) | Pads at stations **775 mm and 1750 mm**; no latch; holds the aircraft about 10° nose up; never leaves the ground. Needs Boom's ruling; wheels are the fallback |
| I-10 | **Front skid, pads and tail shoe** → belly | Launch/Recovery (E4) → Airframe (E1) | Skid bay **842–1096 mm**, 44 × 40 mm; pivot **863 mm**, shoe at 1065 mm, 100 mm travel; pivot frame takes 125 N·m and 0.65 kN, bay aft end 1.9 kN. Pads at 775 and 1750 mm (steel at the rear, on an insulated mount). Tail shoe at **2530 mm** on stand-offs, up to 3.1 kN |
| I-11 | **Drogue bay** → tail | Launch/Recovery (E4) → Airframe (E1) | Housing behind the fin, bay **2350–2596 mm**, 28 × 30 mm; 0.6 m canopy; mechanical lock; opens only on the ground, below 60 m/s; never released |
| I-12 | **Afterburner utilities** | Propulsion (E2) → Systems (E3) | Fuel line for 35 g/s at 10 bar from the pump bay, ignition lead, wall and EGT thermocouples, burn-through wire loop (53). No nozzle pushrod. Route past the engine OPEN |

---

## 2. Thrust & mass flow contracts (propulsion, per 18 §2)

| Quantity | Value | Note |
|---|---|---|
| Air flow at M1.05, 3048 m, installed | 1.05 kg/s | 47, 49. Not 0.69 |
| **Net thrust at M1.05, 3048 m** | **≥ 650 N** | estimate at 1700 K; to be shown on the stand |
| **Drag at M1.05, 3048 m** | **≤ 590 N** | simulated 510 N (455–589); area rule 585 N |
| Net thrust unlit at M0.60 | 175 N | fixed throat; light at M0.5–0.6 |
| Burner fuel flow | 25 g/s, up to 34 g/s | pump of ≥35 g/s at 10 bar, none selected |
| Lit time | about 20 s a dash, 25 s limit | ground burns need a blower during and for 6 min after (53) |

## 3. Loads contracts (airframe, per 18 §3)

| Case | Limit | Ultimate |
|---|---|---|
| Symmetric pull-up | 4g | 6g |
| Landing, at the CG, 1.0 m/s sink, skid down | 5g | 7.5g |
| Wing centreline bending at 23.07 kg | 92 N·m (4g) | 138 N·m (6g); size for 150 N·m |

The landing case was 3g. Doc 55 calculates about 5g with the skid working and 12–20g without
it. No landing structure is designed yet. The 4.5g dolly launch and "9g equivalent" cases are withdrawn.

## 4. Change procedure

1. Propose in an issue/PR describing the ifc number, new value, and impact on each mating subsystem.
2. Affected owners must approve (comment). P0 if any `I-xx` value changes.
3. After approval: update `18_program_requirements.md`, this file, and any dependent CAD, then regenerate STEP/DXF and re-run the clash check.

## 5. Interface matrix (who must be notified)

Changes to | Notify | Reason
|---|---|---|
| I-01/I-03 | E1, E3 | mount loads, CG, utilities routing |
| I-04/I-05 | E2 | wing/engine proximity, stabilator flutter coupling |
| I-06 | E1, E4 | CG movement, skid bay clearance |
| I-09/I-10/I-11 | E1, E3 | structural + M&V gating |
| Any mass over 0.1 kg | E1 | CG band has about 2 mm to spare; limit is 25 kg |
| Thrust/mass-flow numbers | everyone | global program impact |
