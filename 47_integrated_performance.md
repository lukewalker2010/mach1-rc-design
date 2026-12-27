# 47. Performance of the integrated layout (R07)

**2026-12-27 · ESTIMATE, not test data. No controlled value is changed. R07 stays open.**
Tool: `tools/integrated_performance.py`. It flies the body, tail and mass of the
integrated layout (39, PR 4) with the 110 mm fixed-throat afterburner (46).

## 1. Result

At Mach 1.05 and 3048 m, with the burner at 1700 K and a 21.1 kg start mass:

| | Thrust N | Drag N | Spare N |
|---|---|---|---|
| Body, wing and tail wave drags simply add | 658 | 657 | **+2** |
| 60% of the area-rule cancellation is real (used here) | 658 | 563 | **+95** |
| All of it is real | 658 | 501 | **+157** |

**The layout probably reaches Mach 1.05, but without a safe margin.** With all the
inputs varied over their assumed ranges, 62% of 1000 draws keep thrust above drag at
every checked Mach number. The median worst-point spare is only 14 N. The ranges are
judgement, so 62% ranks options and is not a probability of success.

Doc 39 gives 484 N and doc 44 gave 501 N for a different, smoother body at 16.5 kg.
Both sit near the favourable end of this table.

## 2. Why the drag is uncertain

Layout 39 has bumps in its body that were tuned so the *total* cross-section of
body, wing and tail grows and shrinks smoothly. Wave drag from the area rule, as a
multiple of the ideal Sears-Haack body:

| Cross-section used | Multiple |
|---|---|
| Body alone | 1.87 |
| Body, wing and tail together | 1.58 |

So the body alone is a poor shape, and it pays off only if the waves from the body really
cancel those from the wing and tail. Between no cancellation and full cancellation
there are 156 N of drag, which is as large as the best-case spare thrust.

Evidence for how much is real: Whitcomb's tunnel tests
([NACA Report 1273](https://ntrs.nasa.gov/citations/19930092271)) shaped bodies around
aspect-ratio-4 wings. Near Mach 1 the shaping removed about 60% of the drag rise for the
4% unswept and the delta wing, and nearly all of it up to Mach 1.04 for the swept wing. The benefit
shrank as Mach number rose. Our wing has aspect ratio 6.4 and 30° sweep, outside
those tests, and Mach 1.05 is where the benefit starts to fade.

The percentages above are for drag rise removed, which is not exactly the same
quantity as our cancellation share. **The 60% value and its 20–95% range are therefore
judgement guided by those tests, not a measured result.**

The other wave-drag assumption is a fixed intake-lip allowance of 0.24 Sears-Haack (about
24 N), as in 44.

## 3. Drag and thrust through the dash

| Mach | Thrust | Drag, none | Drag, 60% | Drag, full |
|---|---|---|---|---|
| 0.90 | 584 | 246 | 243 | 240 |
| 0.95 | 607 | 312 | 291 | 277 |
| 1.00 | 631 | 492 | 417 | 366 |
| 1.02 | 642 | 581 | 497 | 440 |
| 1.05 | 658 | 657 | 563 | 501 |
| 1.10 | 686 | 703 | 610 | 547 |

Parts at Mach 1.05: friction 235 N, wave 338 N before a 93 N cancellation, gaps and
probes 38 N, spill 19 N, base 17 N, scoop 9 N.

| Case, 1000 draws | Share closing | Worst-point spare, P10 / P50 / P90, N |
|---|---|---|
| 1700 K | 0.62 | −47 / +14 / +70 |
| 1600 K | 0.44 | −66 / −7 / +44 |
| 1500 K | 0.17 | −96 / −39 / +12 |
| 1700 K, air 15 K warmer than standard | 0.14 | −107 / −45 / +9 |
| 1700 K, air 15 K colder than standard | **0.90** | 0 / +75 / +146 |
| 1700 K, no cancellation | 0.03 | −137 / −81 / −25 |
| 1700 K, full cancellation | 0.98 | +30 / +81 / +132 |

The medians are below the +95 N nominal because the sampled ranges for engine losses
lean towards the bad side: median sampled thrust is 596 N, not 658 N.

## 4. Sortie

Site at 1500 m, burner lit at Mach 0.6, 7 s held at Mach 1.05.

| Phase | Time s | Fuel kg |
|---|---|---|
| Start, taxi, checks | 45 | 0.18 |
| Take-off run, 178 m, lift-off at 61 m/s | 5 | 0.07 |
| Climb to 3048 m at Mach 0.5, unlit | 19 | 0.24 |
| Position and turn | 40 | 0.30 |
| Accelerate and hold, 6.9 km of track, burner lit 17 s | 26 | 0.90 |
| Decelerate and return | 45 | 0.33 |
| Circuit and approach | 60 | 0.31 |
| One go-around | 60 | 0.33 |
| **Total** | | **2.66 kg, 3.28 L** |

- The 3.5 L fill (2.84 kg) covers this with **0.18 kg left after one go-around**. Filling to the
  tank's 3.83 L would add 0.27 kg, but doc 39 counts that space as its 8% tank margin.
- Take-off run is 127 m at 18 kg, 178 m at 21.1 kg and 227 m at 24 kg. It assumes a lift
  coefficient of 0.9, 0.03 rolling friction and about 300 N of unlit thrust, which needs stand
  step 3 of 46. It allows nothing for rotation, wind, slope or a rejected take-off.
- Mass barely affects the dash. It matters for take-off, landing and tank size.
- The dash covers 6.9 km. Whether the pilot can keep the aircraft in sight is a rules and
  safety question outside this document.

## 5. What to do about it

1. **Settle the cancellation first.** Run Euler or RANS CFD of the whole aircraft at Mach 0.95,
   1.00, 1.05 and 1.10, once with this body and once with the smooth body of 44. It decides
   about 156 N, more than any other open item. Validate the CFD on one of the Whitcomb models.
2. **Fly the record attempt on a cold day.** Air 15 K colder than standard moves the share closing from
   0.62 to 0.90 at no cost.
3. **Hold 1700 K.** Dropping to 1500 K costs most of the chance of closing.
4. **3% wing and tail sections** save about 25 N here, but the wing stiffness work in 40
   would have to be redone.
5. A 78 mm lip saves about 7 N. It is not worth the choking risk.

**Do not change the 430 N drag contract in 18 to 484 N on present evidence.** If Luke accepts the
new layout, use 565 N as the working drag, with 500–660 N as the range, until the CFD exists.

## 6. Limits

- The wave drag is a slender-body, Mach 1 method. It has no shock-boundary-layer
  separation, jet interaction or canopy. The rise with Mach number is an assumed shape (44).
- Tail panel shapes are read off layout 39 and are not a released planform.
- The burner has never run. Flame holding (46 §7) is still the biggest propulsion risk.
- The body table is a snapshot of PR 4. If the layout changes, copy
  `body_stations.csv` again and rerun.
