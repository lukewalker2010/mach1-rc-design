# 55 — Front landing skid candidate

**Status: worked candidate, not a design release. Nothing has been built or tested.**
Layout and masses are from doc 41 (pull request 4, commit b530fde): 23.07 kg at the
start, 20.37 kg at landing. Run `python3 tools/front_skid.py` for every number here.

## Result

- **It works on paper with a slipping friction hinge, not with a damper.** The hinge
  holds the landing to about 5 g at 1.0 m/s sink. Without the skid it is about 20 g.
- **It fits the reserved bay** (842–1096 mm, 44 mm wide, 40 mm deep), with 2–5 mm to spare.
- **It weighs about 0.8 kg, not the 0.45 kg first allowed.** Doc 41 now carries it. Every mass is
  an estimate.
- **It is good to about 1.5 m/s of sink.** At 2.0 m/s it uses all its travel.
- **The tail shoe takes the first hit, and the skid cannot soften it.** That load is
  0.8–3.1 kN and depends on a stiffness nobody has measured.

## Why not a damper

An ACE [MC600EUMH](https://sg.rs-online.com/web/p/shock-absorbers/3663323) (25 mm
stroke, 136 N·m a stroke, 0.26 kg) was the best stock unit found. In a bay this shallow it lies almost
in line with the arm. Its lever about the pivot shrinks from 79 mm to about 17 mm
as the arm closes, so it brakes hard at first and hardly at all at the end. The
simulation gives 10 g with that damper and 20 g with a stiffer setting.
A friction hinge gives the same moment through the whole swing.

## Design

| Item | Value |
|---|---|
| Pivot | 863 mm, 20 mm above the outside skin, arm trailing aft |
| Arm | 204 mm to the shoe, two 4 × 22 mm aluminium rails, cross-braced |
| Swing and travel | 31°, 100 mm at the shoe |
| Shoe | Steel, 40 × 60 × 4 mm, at 1065 mm, 3 mm proud when stowed |
| Hinge slip moment | 100 N·m, accept 75–125 N·m |
| Friction pack | 19 steel plates of 1.5 mm, 18 faces, 36 mm across, 28.5 mm wide |
| Clamp | 1.3 kN from spring washers, 1.9 MPa on the faces |
| Mass | 0.81 kg estimated |

**How it works.** Half the plates are keyed to the bay frame and half to a hub on
the pivot. In flight the arm is not joined to the hub. At landing a servo pulls the
up latch, springs swing the arm down freely, and a sprung plunger locks the arm to
the hub at full travel. From then on the arm can only move by slipping the plates.

- **The slip moment caps the arm load.** At 125 N·m the rails see about 195 MPa,
  against a yield near 500 MPa for 7075-T6.
- **Heat is negligible.** A landing puts 12–54 J into about 0.2 kg of steel.
- **The aircraft stays propped up after stopping**, with travel in hand.
- **Turnaround:** pull the plunger and fold the arm, then turn the hub back with a
  torque wrench. That also checks the slip moment before the second flight.

The friction coefficient of 0.30 and the 1.9 MPa face pressure are **assumptions**.
Dry steel plates may gall or grab, so the plate facing needs a supplier's data.

## Loads

10° nose up, 58 m/s, ground friction 0.30, lift fading with pitch, unless stated.

| Case | Shoe | Travel used | Peak at CG | Peak at nose |
|---|---|---|---|---|
| **1.0 m/s sink (design)** | 0.52 kN | 44% | 4.9 g | 4.1 g |
| 0.5 m/s sink | 0.53 kN | 24% | 3.1 g | 4.2 g |
| 1.5 m/s sink | 0.52 kN | 72% | 7.4 g | 4.4 g |
| 2.0 m/s sink | 0.52 kN | 100%, hits the stop | 9.0 g | 16.5 g |
| Full fuel, 62 m/s | 0.52 kN | 54% | 4.4 g | 3.5 g |
| Hinge at 75 N·m | 0.39 kN | 67% | 4.9 g | 3.2 g |
| Hinge at 125 N·m | 0.65 kN | 33% | 4.9 g | 5.0 g |
| Ground friction 0.6 | 0.43 kN | 56% | 4.8 g | 3.1 g |
| Tail shoe ten times stiffer | 0.52 kN | 52% | 14.3 g | 3.8 g |

- The 5 g peak comes from the tail hitting, so 3 g at landing is not reachable
  with this skid alone. A softer tail-shoe mount is the next thing to work on. Doc 48
  also wants that shoe on stand-offs, because the skin there reaches 450–474 K.
- The mounting frame near 863 mm must take 125 N·m and 0.65 kN from the arm. The
  frame at the shoe end must take about 1.9 kN if the arm closes fully.
- The aircraft tips forward only above a ground friction of about 1.0 landing, or
  0.87 with full fuel. That puts the CG on the body axis and ignores soft ground.

## Extension

- Springs give 2.0 N·m against about 1.0 N·m of airload at 70 m/s. The arm opens in
  under 0.1 s. Beyond about 100 m/s the airload would win, so **limit release to 80 m/s**.
- The up latch must hold about 180 N of suction at Mach 1.05 (pressure
  coefficient of 0.25 assumed). The servo must not carry that load.
- Two switches: arm down, and plunger home. Both must read true for "skid down".
- Release on approach, not before, and check the light before committing to land.

## If it does not work

| Failure | Result at 1.0 m/s sink | Answer |
|---|---|---|
| Does not come down | About 20 g at the CG, 23 g at the nose, 1.8 kN on the stowed shoe | Warning light, one go-around to cycle the latch, then land as softly as possible. 0.5 m/s still gives 12 g |
| Down but plunger not home | Arm folds freely, same as not down | Second switch catches it |
| Oil on the plates, 33 N·m | About 14 g, all travel used | Seal the pack; torque check before each flight |
| Plates seized | Arm bends or tears out | Design the rails to bend before the frame fails |
| Opens at high speed | Loads not worked out | Mechanical up latch, inhibited above 80 m/s |

The 12–20 g figures depend on an assumed pad stiffness. A pad four times softer gives 14 g
instead of 20 g. No g limit has been set for the airframe or its equipment.
**Treat landing without the skid as likely to damage the aircraft.**

## Drop test

The rig is a rigid 2.5 m beam with the real skid, tail shoe and mounting frames,
ballasted to 20.4 kg, CG at 1229 mm and pitch inertia of 10.2 kg·m². Swing it on a string to
check the inertia within 5%. Measure force under the tail shoe and skid,
acceleration at CG and nose, arm angle, and video at 240 frames a second or more.
Clear people from the area and catch the beam with slack straps.

1. **Hinge on the bench.** Turn the pack 20 times with a torque wrench. Pass: every
   reading is 75–125 N·m, with no galling.
2. **Skid alone.** Drop a 19.7 kg guided mass on the shoe from 43, 75 and 122 mm (0.9, 1.2 and 1.55 m/s).
3. **Tail first.** Drop the beam 10° nose up from 13, 51 and 115 mm under the tail
   shoe (0.5, 1.0 and 1.5 m/s). Use a crane scale or pulley to carry part of the
   weight; without it the result is harsher than a landing.
4. **Moving ground.** Repeat 1.0 m/s on a sled or belt so the shoe drags. This is the
   only step that shows side load, chatter and digging in.
5. **Off-design.** 3° of bank; full mass of 23.07 kg; oily plates; skid not down,
   last, because it may break the beam.
6. **Extension.** Open it 50 times on the bench, then ten with 14 N pulling the shoe aft.

**Pass at 1.0 m/s:** under 7 g at the CG, under 80% of travel, no permanent bend, and
a second drop within 15% of the first after only the normal turnaround. Then correct
the simulation's stiffness and friction from the results before using it again.

## Still open

- Plate facing and spring washers from a supplier; keys and hub are not detailed.
- The 2–5 mm clearances have not been checked in CAD with real tolerances.
- Side loads, bank, bounce with the arm re-extending, and airframe bending are not modelled.
- Boom should confirm that resetting the hinge is allowed between flights.
