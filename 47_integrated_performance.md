# 47. Performance of the integrated layout (R07)

**2026-12-27 · ESTIMATE, not test data. No controlled value is changed. R07 stays open.**
Tool: `tools/integrated_performance.py`. It flies the airframe layout of doc 41 (PR 4, commit
b092adc, 21.69 kg start mass) with the 110 mm fixed-throat afterburner (46).

## 1. Result

At Mach 1.05 and 3048 m, burner at 1700 K:

| | Thrust N | Drag N | Spare N |
|---|---|---|---|
| Wave drags of all the parts simply add | 658 | 696 | **−38** |
| 60% of the area-rule cancellation is real (used here) | 658 | 610 | **+49** |
| All of it is real | 658 | 552 | **+106** |

**On best-guess inputs the aircraft just reaches Mach 1.05. Once losses are varied over
their likely ranges it more often falls short:** only 25% of 1000 draws keep thrust above
drag at every checked Mach number, and the median worst point is 33 N short. The
ranges are judgement, so these shares rank options and are not probabilities.

**The design as drawn does not have enough margin to build.** Section 4 lists what would restore it.

Doc 41 gives 557 N by its own method. It counts less friction, about 24 N less for gaps and
probes, and treats the wing, tail and fairings as one body. The two agree within 10%, which is
about as well as either method can be trusted.

## 2. Why the drag is uncertain

Wave drag from the area rule, as a multiple of the ideal Sears-Haack body:

| Cross-section used | Multiple |
|---|---|
| Body alone | 1.56 |
| Body, wing, tail and outside fairings together | 1.77 |

The body is shaped so that its waves partly cancel those from the wing and tail. Between
no cancellation and full cancellation there are 144 N of drag. Thrust equals drag at Mach 1.05
when 26% of it is real.

Evidence for how much is real: Whitcomb's tunnel tests
([NACA Report 1273](https://ntrs.nasa.gov/citations/19930092271)) shaped bodies around
aspect-ratio-4 wings. Near Mach 1 the shaping removed about 60% of the drag rise for the
4% unswept and the delta wing, and nearly all of it up to Mach 1.04 for the swept wing. The benefit
shrank as Mach number rose. Our wing has aspect ratio 6.4 and 30° sweep, outside
those tests, and Mach 1.05 is where the benefit starts to fade.

Drag rise removed is not exactly the same quantity as our cancellation share. **The 60%
value and its 20–95% range are judgement guided by those tests, not a measured result.**

An intake-lip allowance of 0.24 Sears-Haack (about 24 N) is added, as in 44.

## 3. Drag, thrust and uncertainty

| Mach | Thrust | Drag, none | Drag, 60% | Drag, full |
|---|---|---|---|---|
| 0.90 | 584 | 276 | 272 | 270 |
| 0.95 | 607 | 345 | 324 | 310 |
| 1.00 | 631 | 530 | 456 | 406 |
| 1.02 | 642 | 619 | 539 | 486 |
| 1.05 | 658 | 696 | 610 | 552 |
| 1.10 | 686 | 746 | 660 | 602 |

Parts at Mach 1.05: friction on body, wing and tail 240 N; wave 340 N before an 87 N cancellation;
gaps and probes 38 N; spill 19 N; base 24 N; scoop 9 N; friction on the outside fairings 26 N.
**The rod fairings, hubs, drogue housing and pads cost about 64 N before cancellation**
(friction 26, wave 31, base 7). Gaps and probes may count a skid that is now also in the fairings.

| Case, 1000 draws | Share closing | Worst-point spare, P10 / P50 / P90, N |
|---|---|---|
| 1700 K | 0.25 | −94 / −33 / +24 |
| 1600 K | 0.09 | −113 / −54 / −2 |
| 1500 K | 0.02 | −144 / −85 / −34 |
| 1700 K, air 15 K warmer than standard | 0.02 | −153 / −92 / −39 |
| 1700 K, air 15 K colder than standard | 0.69 | −46 / +29 / +100 |
| 1700 K, no cancellation | 0.00 | −178 / −122 / −64 |
| 1700 K, full cancellation | 0.75 | −22 / +30 / +82 |

The medians are below the +49 N nominal because the sampled engine losses lean
towards the bad side: median sampled thrust is 596 N, not 658 N.

## 4. What restores the margin

| Change | Nominal spare N | Median worst point N | Share closing |
|---|---|---|---|
| As drawn | +49 | −33 | 0.25 |
| Nozzle closure 300 mm, body re-optimised | +62 | −18 | 0.36 |
| 90 mm throat and 1800 K | +82 | +1 | 0.51 |
| Both | +96 | +15 | 0.63 |
| Both, air 15 K colder than standard | +181 | +79 | **0.91** |
| Wing 0.18 m² (as-drawn burner) | +22 | −60 | 0.10 |

1. **Take the 300 mm closure.** It costs about 0.3 kg.
2. **Plan the stand test for a 90 mm throat ring and 1800 K** as an extra step after 1700 K passes.
   The 88 mm throat cannot use more than about 1715 K. The estimate for the liner
   rises from 1332 to 1381 K, so its already short life gets shorter. This is a target to prove,
   not a rating.
3. **Fly the record attempt on a cold day.** It is the largest gain and costs nothing.
4. **Keep the wing at 0.14 m².** The 0.18 m² wing costs about 30 N of the margin that is missing. If
   landing speed must fall, look for lift, flaps or a net before area.
5. **Hide the tail drive if at all possible.** The outside fairings are the largest avoidable drag item.
6. **Settle the wave cancellation with whole-aircraft CFD** at Mach 0.95, 1.00, 1.05 and 1.10,
   validated on a Whitcomb model. It decides 144 N, more than any other open item.

**Do not change the 430 N drag contract in 18 on this evidence.** Until the CFD exists, use 610 N as
the working drag, with 550–700 N as the range.

## 5. Sortie

Site at 1500 m, as-drawn burner, lit at Mach 0.6, 7 s held at Mach 1.05.

| Phase | Time s | Fuel kg |
|---|---|---|
| Start and checks | 45 | 0.18 |
| Take-off run, 186 m, lift-off at 62 m/s | 5 | 0.07 |
| Climb to 3048 m at Mach 0.5, unlit | 21 | 0.27 |
| Position and turn | 40 | 0.32 |
| Accelerate and hold, 8.0 km of track, burner lit 20 s | 30 | 1.03 |
| Decelerate and return | 45 | 0.36 |
| Circuit and approach | 60 | 0.32 |
| One go-around | 60 | 0.35 |
| **Total** | | **2.90 kg, 3.58 L** |

- **The 3.5 L fill (2.84 kg) does not cover one go-around.** It leaves 0.29 kg after a
  sortie without one. With the 90 mm throat and 1800 K the total is about 3.0 kg. The tank should
  be sized for at least 3.0 kg usable, or the positioning time cut.
- The run assumes a lift coefficient of 0.9, rolling friction of 0.03 (the layout has no wheels, so this
  is the launch cradle) and about 300 N of unlit thrust, which needs stand step 3 of 46. It allows
  nothing for rotation, wind, slope or a rejected take-off.
- The dash covers 8.0 km. Whether the pilot can keep the aircraft in sight is a rules and safety
  question outside this document.

## 6. Limits

- The wave drag is a slender-body, Mach 1 method. It has no shock-boundary-layer
  separation, jet interaction or canopy. The rise with Mach number is an assumed shape (44).
- The burner has never run. Flame holding (46 §7) is still the biggest propulsion risk.
- The shape is a snapshot of PR 4. If the layout changes, rerun
  `proposals/propulsion/snapshot_layout.py` and then the tool. Its trade cases need SciPy.
