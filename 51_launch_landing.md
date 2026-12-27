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
| 13.6 kg, old budget | 1.0 | 49 m/s | 16.2 kJ | 454 m | 172 m | 530 m |
| 17.0 kg | 1.0 | 55 m/s | 25.3 kJ | 560 m | 209 m | 680 m |
| **20.37 kg, landing** | 0.8 | 67 m/s | 45.4 kJ | 825 m | 270 m | 1041 m |
| **20.37 kg, landing** | 1.0 | 60 m/s | 36.3 kJ | 666 m | 245 m | 839 m |
| **23.07 kg, take-off** | 0.8 | 71 m/s | 58.3 kJ | 929 m | 301 m | 1208 m |
| **23.07 kg, take-off** | 1.0 | 64 m/s | 46.6 kJ | 750 m | 273 m | 973 m |

The bold masses are the airframe candidate in doc 41 (pull request 4, commit
b530fde) without wheels: 23.07 kg at the start, 20.07 kg dry, plus about 0.3 kg of
landing fuel.

**Plan on a 1500 m straight surface.** That covers an abort at full mass with the
drogue failed. The take-off run at full mass is about 225–280 m, using the longer of
two runs in doc 47 (pull request 6), which include drag and thrust loss. This replaces the
60 m stop and "roll + 150 m" abort limits in 18.

A larger wing is not essential but lowers the risk. At 20.37 kg, 0.17 m² cuts
touchdown by about 6 m/s and 0.20 m² by about 11 m/s, at a drag cost the
airframe work must judge. Each kilogram saved also helps.

## Options

| Option | Rules | Verdict |
|---|---|---|
| A. Dolly released in flight | Conflicts with 3.1 | Reject |
| B. Ground cradle plus two belly skids | Unclear until Boom answers | **Preferred if Boom agrees.** Lightest, least drag |
| C. Retractable wheels with brakes | Clearly allowed | **Fallback, reserve space now.** About 1.1 kg and $860 for the [Electron ER-40 set](https://www.turbines-rc.com/en/struts-sets-and-full-sets/2731-electron-er-40evo-tricycle-full-set-with-brakes-cc-viper-jet-225m-controller.html), rated to 17 kg, so **not enough for the candidate (over 22 kg with wheels)**. No heavier set has been sourced |
| D. Fixed exposed wheels | Allowed | Reject: about 320 N extra drag at Mach 1.05 |
| E. Catapult or bungee | Not "own power" | Reject |

Option B details. The cradle has no latch: the aircraft sits in it, thrust pushes
on a rear stop, and lift raises it straight out. The cradle brakes itself when
empty. Supports go ahead of and behind every CG state. Steering at low speed must
come from the aircraft's own controls to respect "under its own control".

For the doc 41 candidate (CG 1196–1233 mm) use a front pad at 775 mm and a
rear pad near 1750 mm, which leaves over 410 mm of margin each side. The rear pad
sits under the hot section, at about 510 °C shell temperature unlit. Plastic will
not survive there: use a steel shoe on an insulated, metal-framed mount.

### The tail lands first

A lift coefficient of 1.0 needs about 10° nose up, but on 3 mm wear plates the tail
touches at 1.8° (doc 41). The aircraft therefore lands on its tail and drops flat:

| Sink speed | Lift kept while dropping | Front skid (1065 mm) hits at | Nose moves at |
|---|---|---|---|
| 1.0 m/s | none | 2.2 m/s | 3.8 m/s |
| 1.0 m/s | half | 1.7 m/s | 2.9 m/s |
| 0.5 m/s | half | 1.5 m/s | 2.6 m/s |

This treats the aircraft as a uniform rod with no bounce or damping. A gentle
sink rate barely helps, because the drop from 10° supplies most of the speed.

Fixed pads cannot absorb that, so the candidate adds **a front skid that swings
down for landing, with 100 mm of travel**. [Doc 55](55_front_landing_skid.md) works it
out: a friction hinge, about 5 g at 1.0 m/s sink, 0.8 kg, inside the bay doc 41
reserves. A stock damper did not work in that depth.

The shoe trails behind its pivot so it cannot dig in, and at 1065 mm it is still
130 mm ahead of the full-fuel CG. Keep a small fixed pad at 775 mm for soft or rutted
ground. **Option B stays unproven until the drop test in doc 55.**

The cradle must hold the aircraft at about **10° nose up**, since it cannot
rotate on its pads. It then lifts out without rotating.

The wing tips allow only about 5° of bank on the pads, so crosswind limits and
wing-tip skids also need work.

Option C risks. An 80 mm wheel turns at about 11,700–13,000 rpm at lift-off at 13.6 kg, up to 17,000 at 23.07 kg. No
source gives a speed rating for these wheels, so spin-test them first. The main
legs must sit behind the CG, where the present layout has no free volume.

## Drogue

- **Never jettisoned.** It stays attached to the ground. After landing, take out an unused
  canopy or start the blower within a minute (doc 53).
- **Opens after touchdown only**, on the pilot's command. The controller also
  requires ground contact and airspeed below 60 m/s.
- The existing 0.6 m canopy at 60 m/s gives about 690 N at the field, using an
  opening coefficient of 1.7 for flat circular canopies
  ([Knacke values](https://nakka-rocketry.net/Appendix-K.htm)). The 1 kN limit is
  reached at 72 m/s at the field and 67 m/s at sea level.
- A cross canopy (1.2) cuts the peak load about 30%. Test both.
- At 20.37 kg touchdown is about 60–67 m/s, so the pilot may have to wait for the speed
  to drop. From 67 m/s that takes about 2.4 s and 150 m at a friction of 0.30, which
  the "with drogue" column above does not include.
- Add a mechanical door lock the servo must withdraw, because an in-flight
  opening at high speed would destroy the tail. A weak link may stay as damage
  protection, but if it parts in flight the attempt is void.

### Could a record flight leave it out?

The drogue bay costs about 9 N of drag (doc 41). Without it, at 23.07 kg and
CLmax 0.8, stopping depends on skid friction:

| Friction | Landing at 20.37 kg | Full-mass abort on the ground |
|---|---|---|
| 0.30, hard dry lakebed | 825 m | 1208 m |
| 0.25, damp lakebed (NASA TN D-3331) | 976 m | 1380 m |
| 0.20, margin case | 1203 m | **1637 m, does not fit** |

**Acceptable on a 1500 m dry surface, but not yet.** Fly every test flight with
the drogue. Leave it out only after tests on the actual surface show friction of at
least 0.25 and a stall speed no higher than assumed here. At 0.20 the abort
overruns the site. This is a safety trade for Luke to decide.

## Interface changes proposed for review (none made)

- **I-09:** replace latch points with cradle pads ahead of and behind all CGs.
- **I-10:** two skids, one clearly ahead of all CGs and one behind.
- **I-11:** gate becomes weight on ground and under 60 m/s; door moves off the
  hot tail section.
- **18 §5.4:** replace 30 m/s and 60 m with the measured stall speed and a
  1500 m site.

## Tests needed to close

Low-speed polar with trim; drop and slap-down tests on a dummy airframe; cradle runs with a dummy mass; skid drag and wear on
the real surface; drogue opening loads from a towed test; full abort runs.
