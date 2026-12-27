# Prize and Design Review

**Date:** 2026-12-27 · **Reviewed revision:** `cdb6dd4` · **Status:** findings OPEN.
**Reproduce the numbers:** `python3 tools/review_screen.py`

The calculations here are independent first-order screens. They show where the
design's own numbers cannot be right. They do not qualify hardware, and they are
not a substitute for an engine map, CFD or test data.

## 1. Verdict

**The design as documented cannot make a qualifying flight, but the goal is more
reachable than the documents say.**

- It breaks one rule outright: the dolly and the drogue both separate in flight.
- It cannot run: the exhaust path is about a quarter to a half of the flow area
  the engine needs, so the engine would choke on its own tailpipe.
- It is unstable in yaw, and it has no rudder to correct that.
- The dry-thrust figure that made the afterburner "mandatory" is too low by
  roughly 180 N. A dry P550-PRO looks able to reach Mach 1.05, with almost no margin.

The most useful next decision is whether to drop the afterburner and spend the
effort on drag. That choice also eases the centre-of-gravity, heat, fuel, cost and
reliability problems.

The mass limit is not a constraint. At 13.6 kg there are 11.4 kg spare, so landing
gear, a larger fin and more fuel are all affordable in mass. Their drag is not free.

## 2. Compliance with the published terms

Source: [boomsupersonic.com/prize](https://boomsupersonic.com/prize), read 2026-12-27.
18 §1 has the corrected rule table.

| Rule | Status | Reason |
|---|---|---|
| Level, true Mach ≥ 1.0 for ≥ 5 s | **Not shown** | Dry thrust exceeds drag by about 54 N at best (F1, F4) |
| ≤ 10 m below highest altitude from M0.8 on | Achievable | A slight climb satisfies it; the old "monotonic" test was too strict |
| Air-breathing, liquid fuel, no oxidizer | Meets | Turbojet on Jet A1. Afterburning is not mentioned in the terms |
| Nothing separates in flight | **Breaks the rule** | Dolly released after climb-out; drogue weak link and jettison (F2) |
| Takes off and stops under own control and power | **Unclear** | Ground launch aids are not addressed (F2) |
| ≤ 25 kg with fuel and landing gear | Meets on paper | 13.6 kg estimate; nothing weighed |
| Two flights, one day, headings 180° ± 10° | Not shown | Turnaround allowed; needs landing without damage (F7) |
| No major component replaced between flights | Not shown | Flight computer counts as major. Afterburner parts are not listed; a consumable liner is a question for Boom if it is kept |
| Human command and immediate abort | Not shown | Abort path unbuilt; RC loss holds the afterburner on for up to 1.5 s (16) |
| Indicated Mach ≥ 1.02 nominal, sealed logs | Not shown | Pressure sensor range still open (R09); protocol document not obtained |
| Majority team-built, U.S. persons, no corporate money | Team to confirm | Start the build log with the first part |

## 3. Findings, ranked by threat to a qualifying flight

### F1. Dry thrust is understated by about 180 N

Doc 13 Method B multiplies the flight air flow by the *static* jet velocity. 18 and
21 then call the pressure term (Pe − Pa)Ae about 1 N. In flight, ram compression
raises the pressure ahead of the nozzle, so neither holds.

Matching the engine at constant maximum rpm, with pressure ratio 3.8 and the static
point fitted to the 550 N, 0.93 kg/s datasheet values, gives at 10,000 ft:

| Mach | Net dry thrust | Of which pressure term | Drag, repo model with corrected body area |
|---:|---:|---:|---:|
| 0.80 | 401 N | 124 N | 212 N |
| 1.00 | 441 N | 188 N | 342 N |
| 1.05 | 454 N | 208 N | 382 N |
| 1.10 | 467 N | 229 N | 433 N |

Varying pressure ratio, exhaust temperature, compressor efficiency and intake
recovery gives **369–459 N at Mach 1**. A generic textbook turbojet lapse (Mattingly)
gives about 421 N, so the result is not peculiar to this model.

What could reduce it: installation losses, small-engine Reynolds effects, and the
engine controller. Fuel demand is 7–10% above static maximum, so a hard fuel limit
at the listed 1,650 ml/min would clip thrust. **Ask JetCat how the controller limits
rpm, fuel and temperature with ram pressure at the inlet.** This is the cheapest
large uncertainty in the program to remove.

### F2. The launch and recovery concept breaks the separation rule

The terms say no component may be "jettisoned, dropped, or separated at any point",
and that only fuel may be shed. Doc 08 releases the dolly after a positive climb and
jettisons the drogue on a go-around. Both fail. Options:

1. Landing gear that stays on, fixed or retractable. This is the only option that
   clearly complies.
2. A dolly that the aircraft lifts off while the dolly stays on the ground. The terms
   do not address it, so it needs a written ruling.
3. A drogue that stays attached for the whole landing.

### F3. The afterburner as drawn cannot pass the engine's flow or reach 1800 K

At Mach 1 the engine needs about 1.07 kg/s through a throat of about **70 mm** at
the roughly 2.2 bar the turbine leaves available. The drawn parts pass:

| Part | Bore | Capacity |
|---|---:|---:|
| Transition inlet, and the doc 02 nozzle throat | 35 mm | 0.26 kg/s |
| Flameholder open centre | 40 mm | 0.35 kg/s |
| Iris, dry, 1000 K | 45 mm | 0.44 kg/s |
| Iris, wet, 1800 K | 55 mm | 0.49 kg/s |

The flameholder's V-gutter is a closed ring from 40 to 80 mm, so only its 40 mm centre
is open. Doc 32 already found that the iris would need over 5 bar, but presented it as
an open matching question rather than as a design that cannot work. The 70 mm figure
is also what the static datasheet point requires, so the "35 mm exhaust flange match"
is wrong or refers to something else. **Measure the real engine or get its drawing.**

Two further problems remain even with larger openings:

- In the 80 mm liner, flow enters the flame zone at about Mach 0.53. Adding heat then
  chokes the duct near **1390 K**, well short of 1800 K. A bore of 110 mm or more
  removes that limit.
- Doc 16 blocks arming above 650 °C engine exhaust and aborts above 1050 °C in the
  afterburner. The design point is 727 °C and 1527 °C, so it could neither arm nor
  stay lit.

If the drag work in F4 falls short, a mild reheat in a larger duct is a better fallback
than repairing this one.

### F4. Drag is understated, and the intake is much too large

- **Body friction.** The drag tool uses 0.78 m² of body skin. The candidate body
  integrates to 1.16 m², which raises Mach 1.05 drag from 338 to **382 N**.
- **Intake spillage.** At Mach 1 the engine swallows a stream tube about 67 mm across.
  The 105 mm lip must turn away most of what it meets. Pre-entry drag is about 240 N
  before lip suction, against 11–12 N in the budget. A thin sharp lip recovers little.
  An 80 mm lip cuts that to about 50 N and still passes full static flow.

The level run from Mach 0.8 to 1.06 plus 7 seconds shows how thin the margin is:

| Thrust | +0 N drag | +25 N | +50 N | +100 N |
|---|---|---|---|---|
| Nominal | closes, 5.7 km | closes, 6.9 km | closes, 13.0 km | stalls at M0.99 |
| −5% | closes, 6.8 km | closes, 10.9 km | stalls at M1.02 | stalls at M0.96 |
| −10% | closes, 9.9 km | stalls at M1.03 | stalls at M1.00 | stalls at M0.94 |
| −15% | stalls at M1.03 | stalls at M1.00 | stalls at M0.97 | stalls at M0.91 |

The added drag is measured at Mach 1.05 and scales with dynamic pressure. Trim drag,
a larger fin and landing gear are not in the baseline and would all use this margin.
**Every newton matters.** Body diameter and length, wing area and intake size deserve
more attention than any other part of the design.

### F5. The engine, wing and body do not fit together

JetCat's catalogue lists the P550-PRO at 416–419 mm long and 178.6 mm in diameter. With
the exhaust flange at 1.39 m, the engine reaches forward to about 0.97 m. That is inside
the wing carry-through (0.95–1.15 m) and the 172 mm waist at 1.05 m, which is narrower
than the engine. In a 185 mm body with 1 mm skins the clearance is about 2 mm all round.
This sits alongside the known intake, tank and spar misfits (R01, R02) and means the
layout needs one integrated pass, not separate fixes.

### F6. The aircraft is unstable in yaw

Slender-body theory gives the fuselage a destabilising yaw term of about 0.089 m³ per
radian. The 0.0089 m² ventral fin returns about 0.024. Break-even is near 0.033 m², and
0.045 m² gives a modest positive margin at the current tail arm. No rudder or yaw
actuator is specified, so "active yaw damping" (01 §6) has nothing to act through. Doc
11 reported this in July and it never reached the R01–R16 list. A larger fin also adds
drag that F4 must absorb.

### F7. Low-speed flight, landing and centre of gravity remain open

R05 and R06 are confirmed. Landing at 30 m/s needs a lift coefficient of 1.73, which a 4%
biconvex wing will not provide. Balance moves 71 mm aft as fuel burns, beyond the limit.
A rough neutral-point estimate, assuming the wing root starts at 0.95 m, puts the empty
aircraft between 9% unstable and 7% stable below Mach 0.8. A dry layout removes 0.83 kg from the tail and helps directly. Landing
damage would end the attempt, because the same airframe must fly twice in a day.

### F8. The dash outruns the radio plan

The level run covers 6–13 km, on top of the climb and the return. 18 §5.3 asks for a verified
range of more than 4 km. Control, video and abort links need a verified range that
covers the whole flight path with margin, including a lost-link response.

### F9. Airspace approval has no owner

This work has not been started and may take longer than the build. If flown under FAA
[Part 107](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-F/part-107), the
100 mph, 400 ft and visual-line-of-sight limits would all need waivers. Civil supersonic
flight over land is still prohibited in general; the FAA has proposed ending the ban and
[aims to finish by mid-2027](https://www.faa.gov/supersonic). Whether and how that applies
to a 14 kg unmanned aircraft is a question for the FAA. The practical route is probably a
range with restricted airspace. Boom also needs 30 days' notice and an agreed venue.

### F10. Measurement may not match a protocol nobody has read

The Measurement & Verification Protocol is binding, but the prize page gives no link and
searches did not find it. Request it. The terms also accept GNSS with atmospheric data,
which is a useful independent check on a pitot system that has yet to be calibrated.

### F11. Structure and flutter are unproven

R02, R04 and R14 stand. The box-spar and stabilator candidates (37, 38) fit
geometrically; neither has material allowables, joint design or a flutter analysis.
Flutter is a real way to lose the aircraft at these dynamic pressures.

### F12. The documents still compete with each other

Docs 01–17 describe at least three different aircraft. The banners help, but doc 11's
sound yaw warning was lost among invalid conclusions. Once a layout is chosen, move
superseded documents to an archive folder.

## 4. What to do first

1. Send Boom three questions: the protocol document, ground-dolly launch, and
   afterburning if it is kept.
2. Ask JetCat for the exhaust drawing, flight thrust data, and how the controller limits
   fuel, rpm and temperature under ram pressure.
3. Decide between a dry aircraft and one with reheat, using F1 and F4.
4. Make one integrated layout around that decision: 80 mm intake, real engine length,
   attached landing gear, larger fin with a rudder, and fuel near the balance point.
5. Start the airspace conversation now.
6. Before any tooling, run CFD on that layout. A 10% drag error decides the outcome.

## 5. What was checked, and limits

- Read: the prize page, the current requirement, review, interface and analysis documents,
  the CAD generators for the exhaust path, and the main sections of the legacy documents.
  Large tables and firmware listings in 09, 14, 15, 16 and the manufacturing folders were
  sampled, not checked line by line.
- The prize page was read through a summarising tool, so quoted fragments are exact but
  the rest is paraphrase. Re-read the terms directly before relying on fine wording.
- The regression suite passed at the reviewed revision. It checks calculations and file
  integrity; it did not catch F1, F3 or F4, because those errors were in the inputs.
- Yaw and neutral-point estimates ignore the wing's effect on yaw, the intake flow and
  Mach effects on the body.
- Drag still comes from the repository's empirical model. Its transonic rise is assumed,
  not measured, and is the largest unknown in the verdict.
