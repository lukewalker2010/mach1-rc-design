# 51. Launch, landing and drogue (R06 candidate)

**2026-12-27 · Screening. R06 stays open.**
Reproduce: `python3 tools/launch_landing.py`. Rules read from the
[prize page](https://boomsupersonic.com/prize) on 2026-12-27.

## What the rules exclude

| Rule | Effect on this design |
|---|---|
| 3.1: only fuel may be shed in flight; no component may be dropped or separated | The 08 dolly, released after climb-out, is out. The jettisonable drogue is out. |
| 3.1: takes off and stops under its own control and power; 25 kg includes landing gear | A cradle that never leaves the ground is **not addressed**. Needs a written answer. |
| 3.6: controlled landing suited to the design, then a second flight the same day | Belly or wheels are both acceptable. Skid wear parts should count as minor repair; confirm. |

The prize sets no landing speed. The 30 m/s limit in 18 §5.4 is self-imposed and
needs CL 1.77 at 12 kg and 1500 m field elevation. That is not credible for a
4% thick wing without high-lift devices.

## Faults found in the present layout

1. **The dolly cannot hold the aircraft.** I-09 supports are at 600 and 900 mm.
   The CG is at 975–1046 mm, behind both, so the aircraft tips backwards.
2. **The skid is only at the tail** (I-10, 1900–2150 mm). First contact about 1 m
   behind the CG rotates the nose down, at 1.27 times the sink speed before
   gravity adds more. The intake lip takes the hit.
3. **The ventral fin touches before the skid.** A belly landing needs the fin on
   top. Doc 11 also found the ventral fin alone gives too little yaw stability.
4. **The drogue gate of Mach 0.6 is unsafe.** Opening at Mach 1.05 and 10,000 ft
   would load the 1 kN hardpoint with about 19 kN.

## Speeds and distances

S = 0.14 m², 1500 m elevation, density 1.058 kg/m³. Touchdown and lift-off at
1.15 × stall. Friction 0.30, from steel skids on hard dry lakebed
([NASA TN D-3331](https://ntrs.nasa.gov/api/citations/19660008883/downloads/19660008883.pdf)).
CLmax is an assumption until a polar is measured. Take-off uses 300 N, the
propulsion work's estimate of unlit static thrust with a fixed 88 mm throat.

| Mass | CLmax | Touchdown | Energy | Stop, skid only | Stop, with drogue | Accelerate then stop |
|---|---|---|---|---|---|---|
| 13.6 kg, old budget | 1.0 | 49 m/s | 16.2 kJ | 454 m | 172 m | 509 m |
| 17.0 kg | 1.0 | 55 m/s | 25.3 kJ | 560 m | 209 m | 647 m |
| **18.6 kg, landing** | 0.8 | 64 m/s | 37.9 kJ | 756 m | 249 m | 886 m |
| **18.6 kg, landing** | 1.0 | 57 m/s | 30.3 kJ | 611 m | 226 m | 715 m |
| **21.1 kg, take-off** | 0.8 | 68 m/s | 48.7 kJ | 853 m | 278 m | 1021 m |
| **21.1 kg, take-off** | 1.0 | 61 m/s | 39.0 kJ | 689 m | 252 m | 823 m |

The bold masses are the airframe candidate in doc 39 of pull request 4: 21.1 kg at
the start, 18.25 kg dry, plus about 0.3 kg of landing fuel.

**Plan on a 1500 m straight surface.** That covers an abort at full mass with the
drogue failed. The take-off run itself is about 135–170 m. This replaces the
60 m stop and "roll + 150 m" abort limits in 18.

A larger wing is not essential but lowers the risk. At 18.6 kg, 0.17 m² cuts
touchdown by about 6 m/s and 0.20 m² by about 10 m/s, at a drag cost the
airframe work must judge. Each kilogram saved also helps.

## Options

| Option | Rules | Verdict |
|---|---|---|
| A. Dolly released in flight | Conflicts with 3.1 | Reject |
| B. Ground cradle plus two belly skids | Unclear until Boom answers | **Preferred if Boom agrees.** Lightest, least drag |
| C. Retractable wheels with brakes | Clearly allowed | **Fallback, reserve space now.** About 1.1 kg and $860 for the [Electron ER-40 set](https://www.turbines-rc.com/en/struts-sets-and-full-sets/2731-electron-er-40evo-tricycle-full-set-with-brakes-cc-viper-jet-225m-controller.html), rated to 17 kg, so **not enough for the 21.1 kg candidate**. No heavier set has been sourced |
| D. Fixed exposed wheels | Allowed | Reject: about 320 N extra drag at Mach 1.05 |
| E. Catapult or bungee | Not "own power" | Reject |

Option B details. The cradle has no latch: the aircraft sits in it, thrust pushes
on a rear stop, and lift raises it straight out. The cradle brakes itself when
empty. Supports go ahead of and behind every CG state. Steering at low speed must
come from the aircraft's own controls to respect "under its own control".

For the doc 39 candidate (CG 1242–1275 mm) use a front pad near 975 mm and a
rear pad near 1750 mm, which leaves over 260 mm of margin each side. The rear pad
sits under the hot section, at about 510 °C shell temperature unlit. Plastic will
not survive there: use a steel shoe on an insulated, metal-framed mount.

Option C risks. An 80 mm wheel turns at about 11,700–13,000 rpm at lift-off at 13.6 kg, up to 16,200 at 21.1 kg. No
source gives a speed rating for these wheels, so spin-test them first. The main
legs must sit behind the CG, where the present layout has no free volume.

## Drogue

- **Never jettisoned.** It stays attached to the ground.
- **Opens after touchdown only**, on the pilot's command. The controller also
  requires ground contact and airspeed below 60 m/s.
- The existing 0.6 m canopy at 60 m/s gives about 690 N at the field, using an
  opening coefficient of 1.7 for flat circular canopies
  ([Knacke values](https://nakka-rocketry.net/Appendix-K.htm)). The 1 kN limit is
  reached at 72 m/s at the field and 67 m/s at sea level.
- A cross canopy (1.2) cuts the peak load about 30%. Test both.
- At 18.6 kg touchdown may exceed 60 m/s, so the pilot waits for the speed to drop.
- Add a mechanical door lock the servo must withdraw, because an in-flight
  opening at high speed would destroy the tail. A weak link may stay as damage
  protection, but if it parts in flight the attempt is void.

## Interface changes proposed for review (none made)

- **I-09:** replace latch points with cradle pads ahead of and behind all CGs.
- **I-10:** two skids, one clearly ahead of all CGs and one behind.
- **I-11:** gate becomes weight on ground and under 60 m/s; door moves off the
  hot tail section.
- **18 §5.4:** replace 30 m/s and 60 m with the measured stall speed and a
  1500 m site.

## Tests needed to close

Low-speed polar with trim; cradle runs with a dummy mass; skid drag and wear on
the real surface; drogue opening loads from a towed test; full abort runs.
