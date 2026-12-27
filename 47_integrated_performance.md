# 47. Performance of the integrated layout (R07)

**2026-12-27 · ESTIMATE, not test data. No controlled value is changed. R07 stays open.**
Tool: `tools/integrated_performance.py`. It flies the airframe layout of doc 41 (PR 4, commit
47a41a1, 22.15 kg start mass, 80 mm lip) with the 110 mm fixed-throat afterburner (46).

## 1. Result

At Mach 1.05 and 3048 m, burner at 1700 K behind the 88 mm throat:

| | Thrust N | Drag N | Spare N |
|---|---|---|---|
| Wave drags of all the parts simply add | 658 | 664 | **−6** |
| 60% of the area-rule cancellation is real (used here) | 658 | 585 | **+73** |
| All of it is real | 658 | 533 | **+125** |

**On best-guess inputs the aircraft reaches Mach 1.05. With losses varied over their likely
ranges it is close to an even chance:** 45% of 900 draws keep thrust above drag at every
checked Mach number, and the median worst point is 8 N short. With a 90 mm throat and
1800 K, which must first be proven on the stand, that becomes **72%**, or **94%** in air 15 K
colder than standard. The ranges are judgement, so these shares rank options and are not probabilities.

The straight tailpipe the tail now needs (46 §5) is not in these figures. It costs about 8 N of
thrust at 1700 K and 5 N at 1800 K.

Doc 41 gives 524 N by its own method, 500–560 N. It counts less friction and about 24 N less for gaps
and probes. The two differ by about 10%, which is as well as either method can be trusted.

## 2. Why the drag is uncertain

Wave drag from the area rule, as a multiple of the ideal Sears-Haack body:

| Cross-section used | Multiple |
|---|---|
| Body alone | 1.59 |
| Body, wing, tail and outside fairings together | 1.80 |

The body is shaped so that its waves partly cancel those from the wing and tail. Between
no cancellation and full cancellation there are 131 N of drag. Thrust equals drag at Mach 1.05
when 5% of it is real.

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
| 0.90 | 584 | 262 | 258 | 256 |
| 0.95 | 607 | 328 | 308 | 295 |
| 1.00 | 631 | 507 | 436 | 389 |
| 1.02 | 642 | 591 | 517 | 468 |
| 1.05 | 658 | 664 | 585 | 533 |
| 1.10 | 686 | 711 | 633 | 581 |

Parts at Mach 1.05: friction on body, wing and tail 240 N; wave 327 N before a 79 N cancellation;
gaps and probes 38 N; spill 16 N; base 27 N; scoop 9 N; friction on outside parts 8 N.
Blisters, hubs, drogue housing and pads cost about 34 N before cancellation. They cost 64 N
before the airframe work buried the control rods.

| Case, 900 draws | Share closing | Worst-point spare, P10 / P50 / P90, N |
|---|---|---|
| 1700 K | 0.45 | −67 / −8 / +47 |
| 1600 K | 0.24 | −86 / −29 / +20 |
| 1500 K | 0.06 | −116 / −61 / −11 |
| 1700 K, air 15 K warmer than standard | 0.05 | −127 / −68 / −15 |
| 1700 K, air 15 K colder than standard | 0.81 | −19 / +53 / +123 |
| 1700 K, no cancellation | 0.02 | −144 / −89 / −33 |
| 1700 K, full cancellation | 0.89 | −2 / +49 / +101 |
| **1800 K, 90 mm throat** | **0.72** | −34 / +26 / +81 |
| 1800 K, 90 mm throat, 15 K warmer | 0.19 | −96 / −36 / +17 |
| 1800 K, 90 mm throat, 15 K colder | **0.94** | +17 / +90 / +160 |

The medians are below the nominal spare because the sampled engine losses lean
towards the bad side: median sampled thrust is 596 N at 1700 K, not 658 N.

## 4. What still helps

| Trade, body re-optimised each time | Nominal spare N | Median worst point N | Share closing |
|---|---|---|---|
| Wing 0.14 m², closure 300 mm (chosen) | +75 | −5 | 0.46 |
| Closure 250 mm | +34 | −47 | 0.13 |
| Wing 0.18 m² | +46 | −37 | 0.22 |

1. **Prove 1800 K behind a 90 mm throat** (46 §8, step 6b). The 88 mm throat cannot use more than about
   1715 K. The nominal liner estimate rises from 1332 to 1381 K, so its already short life gets shorter.
2. **Fly the record attempt on a cold day.** It is worth more than any design change here and costs
   nothing. On a warm day the attempt should not be made.
3. **Settle the wave cancellation with whole-aircraft CFD** at Mach 0.95, 1.00, 1.05 and 1.10,
   validated on a Whitcomb model. It decides 131 N, more than any other open item.
4. **Keep the wing at 0.14 m².**

**Lip.** 80 mm is acceptable. Lip Mach in static running is 0.49, or 0.53 if the open throat makes the compressor pass 5%
more air. Going from 82 to 80 mm gains 4 N by this model, against 13 N in doc 41, because this model credits
lip suction. A smaller lip is not worth it: 78 mm gains 3 N more and runs at up to Mach 0.57. The
inlet throat must be no more than about 2 mm smaller than the lip, and static running needs a bellmouth
or a check for separation.

**Do not change the 430 N drag contract in 18 on this evidence.** Until the CFD exists, use 585 N as
the working drag, with 530–665 N as the range.

## 5. Sortie

Site at 1500 m, burner at 1700 K, lit at Mach 0.6, 7 s held at Mach 1.05.

| Phase | Time s | Fuel kg |
|---|---|---|
| Start and checks | 45 | 0.18 |
| Take-off run, 196 m, lift-off at 63 m/s | 6 | 0.08 |
| Climb to 3048 m at Mach 0.5, unlit | 21 | 0.27 |
| Position and turn | 40 | 0.31 |
| Accelerate and hold, 7.6 km of track, burner lit 19 s | 29 | 0.98 |
| Decelerate and return | 45 | 0.35 |
| Circuit and approach | 60 | 0.32 |
| One go-around | 60 | 0.35 |
| **Total** | | **2.82 kg, 3.48 L** |

- **The 3.0 kg fill covers this with one go-around.** With 1800 K and the 90 mm throat the total is
  2.95 kg, so almost nothing is left. On a day 15 K warmer it is 3.4 kg and does not fit.
- The run assumes a lift coefficient of 0.9, rolling friction of 0.03 (the layout has no wheels, so this
  is the launch cradle) and about 300 N of unlit thrust, which needs stand step 3 of 46. It allows
  nothing for rotation, wind, slope or a rejected take-off. With the 90 mm throat the run is 210 m.
- The dash covers 7.6 km. Whether the pilot can keep the aircraft in sight is a rules and safety
  question outside this document.

## 6. Limits

- The wave drag is a slender-body, Mach 1 method. It has no shock-boundary-layer
  separation, jet interaction or canopy. The rise with Mach number is an assumed shape (44).
- The burner has never run. Flame holding (46 §7) is still the biggest propulsion risk.
- The shape is a snapshot of PR 4. If the layout changes, rerun
  `proposals/propulsion/snapshot_layout.py` and then the tool. Its trade cases need SciPy.
