# 47. Performance of the integrated layout (R07)

**2026-12-27 · ESTIMATE, not test data. The contracts in 18 §2.3 now follow it. R07 stays open.**
Tool: `tools/integrated_performance.py`. It flies the airframe layout of doc 41 (PR 4, commit
b530fde, 23.07 kg start mass, 80 mm lip) with the 110 mm fixed-throat afterburner (46).

## 1. Result

At Mach 1.05 and 3048 m, burner at 1700 K behind the 88 mm throat:

| | Thrust N | Drag N | Spare N |
|---|---|---|---|
| **Flow simulation of the whole aircraft (49), better estimate, unproven** | 650 | **510** (455–589) | **+140** |
| Area rule, 60% of the cancellation real | 650 | 585 (533–664) | +64 |

**With the simulated drag the aircraft reaches Mach 1.05 with about 20% of thrust to spare.** Losses were then varied over their
likely ranges. The table gives the share of 900 draws in which thrust beats drag at every checked Mach number:

| Burner | Air | Simulated drag (use this) | Area rule |
|---|---|---:|---:|
| 1700 K, 88 mm throat | standard | **94%** | 37% |
| | 15 K colder | over 99% | 76% |
| | 15 K warmer | 52% | 4% |
| 1800 K, 90 mm throat | standard | **99%** | 64% |
| | 15 K colder | over 99% | 91% |
| | 15 K warmer | 81% | 15% |

**These shares assume that the burner works and that the simulation is right within −12% and +25%.** The ranges are judgement,
so use the shares to rank options, not as the chance of success. The burner has never run, 1800 K must be proven on the stand, and no part
of this drag has been measured. If the pressure drag is 25% above the simulation in every draw, the 1700 K share is 72%, and at
40% above, which is the area-rule figure, it is 40%.

Thrust includes the 1% pressure loss of the straight tailpipe (46 §5), about 8 N. An independent check from
conservation laws gives 656 N without that loss, against 658 N here, and odds of 38% and 66% before it.
**The odds depend more on the drag method than on the hardware.** That is why both are shown.

Doc 41 gives 524 N by its own method, 500–560 N. It counts less friction and about 24 N less for gaps
and probes. The two differ by about 10%, which is as well as either method can be trusted.

## 2. Why the drag is uncertain

**Simulated drag.** Doc 49 (PR 8) gives 188 N of pressure drag at Mach 1.05. It replaces 263 N here: all the wave, junction and
fairing terms, the cancellation and the spill. Friction, base, gaps, scoop and induced drag (322 N) stay. Two checks support it: its 66 N of
drag on the air ahead of the lip matches the 68 N from a momentum balance here, and its flow of 1.05 kg/s matches the engine. It is inviscid, at zero lift, and reads 23% low
on one tunnel body and 13% high on a wing and body, hence the uneven range.

**Other Mach numbers.** The fine mesh gives 118 N at Mach 1.00 and 242 N at Mach 1.10, without hubs and housing. Their 8 N saving, simulated
only at Mach 1.05, is taken off both. Mach 0.95 has not settled on that mesh, so the coarser result, 27 N, is scaled by 0.91, the ratio of the two at
Mach 1.05; it may end nearer 40 N. Mach 1.02 is interpolated, and below 0.95 the area rule stays. This matters little: at least 210 N is spare
up to Mach 1.00, so Mach 1.05 always decides. The solver read high against tunnel data at Mach 1.10, so trust that row less. The same scale factor is drawn for all Mach numbers in one draw.

The rest of this section is the older area-rule estimate, kept for comparison.

Wave drag from the area rule, as a multiple of the ideal Sears-Haack body:

| Cross-section used | Multiple |
|---|---|
| Body alone | 1.59 |
| Body, wing, tail and outside fairings together | 1.80 |

The body is shaped so that its waves partly cancel those from the wing and tail. Between
no cancellation and full cancellation there are 131 N of drag. Thrust equals drag at Mach 1.05
when 11% of it is real.

Evidence for how much is real: Whitcomb's tunnel tests
([NACA Report 1273](https://ntrs.nasa.gov/citations/19930092271)) shaped bodies around
aspect-ratio-4 wings. Near Mach 1 the shaping removed about 60% of the drag rise for the
4% unswept and the delta wing, and nearly all of it up to Mach 1.04 for the swept wing. The benefit
shrank as Mach number rose. Our wing has aspect ratio 6.4 and 30° sweep, outside
those tests, and Mach 1.05 is where the benefit starts to fade.

Drag rise removed is not exactly the same quantity as our cancellation share. **The 60%
value and its 20–95% range are judgement guided by those tests, not a measured result.**

**Numerical sensitivity.** The wave-drag series is cut at 40 terms and keeps growing as terms are added,
because the lip and the base are abrupt:

| Terms | Drag, 60% case | Closing at 1700 K | Closing at 1800 K, 90 mm throat |
|---:|---:|---:|---:|
| 40 (used in the area-rule case) | 585 N | 0.33 | 0.64 |
| 75 | 602 N | 0.21 | 0.47 |
| 100 | 612 N | 0.12 | 0.40 |

(500 draws each.) At Mach 1.05 the real waves smooth out such fine detail. A separate area-rule calculation with oblique cuts at
Mach 1.05 gave 113 N for the body and 175–189 N for body, wing and tail, below the 40-term result with its
lip allowance, so 100 terms is probably too harsh. The choice moves the odds by as much as the hardware does, which is one
more reason to prefer the simulation.

An intake-lip allowance of 0.24 Sears-Haack (about 24 N) is added, as in 44.

## 3. Drag, thrust and uncertainty

With simulated drag. "Range" varies only the simulated part by −12% and +25%.

| Mach | Thrust | Drag | Range | Spare |
|---|---:|---:|---|---:|
| 0.95 | 598 | 296 | 293–302 | +302 |
| 1.00 | 623 | 406 | 393–434 | +217 |
| 1.05 | 650 | 510 | 487–557 | +140 |
| 1.10 | 677 | 582 | 554–641 | +95 |

| Case, 900 draws, simulated drag | Share closing | Worst-point spare, P10 / P50 / P90, N |
|---|---|---|
| 1700 K | **0.94** | +12 / +60 / +105 |
| 1600 K | 0.90 | +1 / +42 / +83 |
| 1500 K | 0.64 | −30 / +10 / +50 |
| 1700 K, 15 K warmer | 0.52 | −44 / +2 / +46 |
| 1700 K, 15 K colder | 0.99 | +51 / +119 / +181 |
| 1800 K, 90 mm throat | **0.99** | +46 / +94 / +141 |
| 1800 K, 90 mm throat, 15 K warmer | 0.81 | −14 / +34 / +78 |
| 1800 K, 90 mm throat, 15 K colder | over 0.99 | +86 / +157 / +219 |

Area rule, for comparison:

| Mach | Thrust | Drag, none | Drag, 60% | Drag, full |
|---|---|---|---|---|
| 0.90 | 576 | 262 | 258 | 256 |
| 0.95 | 598 | 328 | 308 | 295 |
| 1.00 | 623 | 507 | 436 | 389 |
| 1.02 | 633 | 591 | 517 | 468 |
| 1.05 | 650 | 664 | 585 | 533 |
| 1.10 | 677 | 711 | 633 | 581 |

Parts at Mach 1.05: friction on body, wing and tail 240 N; wave 327 N before a 79 N cancellation;
gaps and probes 38 N; spill 16 N; base 27 N; scoop 9 N; friction on outside parts 8 N.
Blisters, hubs, drogue housing and pads cost about 34 N before cancellation. They cost 64 N
before the airframe work buried the control rods.

| Case, 900 draws | Share closing | Worst-point spare, P10 / P50 / P90, N |
|---|---|---|
| 1700 K | 0.37 | −79 / −18 / +39 |
| 1600 K | 0.20 | −92 / −35 / +15 |
| 1500 K | 0.05 | −120 / −65 / −15 |
| 1700 K, air 15 K warmer than standard | 0.04 | −139 / −76 / −24 |
| 1700 K, air 15 K colder than standard | 0.76 | −32 / +42 / +112 |
| 1700 K, no cancellation | 0.01 | −156 / −98 / −41 |
| 1700 K, full cancellation | 0.82 | −14 / +40 / +92 |
| **1800 K, 90 mm throat** | **0.64** | −45 / +16 / +74 |
| 1800 K, 90 mm throat, 15 K warmer | 0.15 | −106 / −45 / +8 |
| 1800 K, 90 mm throat, 15 K colder | **0.91** | +4 / +79 / +150 |

The medians are below the nominal spare because the sampled engine losses lean
towards the bad side: median sampled thrust is 586 N at 1700 K, not 650 N.

## 4. What still helps

This table uses the area rule, because only the chosen shape has been simulated. Read it as a ranking.

| Trade, body re-optimised each time | Nominal spare N | Median worst point N | Share closing |
|---|---|---|---|
| Wing 0.14 m², closure 300 mm (chosen) | +66 | −16 | 0.38 |
| Closure 250 mm | +25 | −57 | 0.09 |
| Wing 0.18 m² | +37 | −45 | 0.15 |

1. **Prove 1800 K behind a 90 mm throat** (46 §8, step 6b). The 88 mm throat cannot use more than about
   1690 K once the tailpipe loss is included. The nominal liner estimate rises from 1332 to 1381 K, so its already short life gets shorter.
2. **Fly the record attempt on a cold day.** It is worth more than any design change here and costs
   nothing. On a warm day the attempt should not be made.
3. **Confirm the simulation.** Finish the finer mesh and add friction on the whole aircraft (49 §6), then compare with
   measured flight drag below Mach 1 before the attempt.
4. **Keep the wing at 0.14 m².**

**Lip.** 80 mm is acceptable. Lip Mach in static running is 0.49, or 0.53 if the open throat makes the compressor pass 5%
more air. Going from 82 to 80 mm gains 4 N by this model, against 13 N in doc 41, because this model credits
lip suction. A smaller lip is not worth it: 78 mm gains 3 N more and runs at up to Mach 0.57. The
inlet throat must be no more than about 2 mm smaller than the lip, and static running needs a bellmouth
or a check for separation.

**The drag contract in 18 is now 590 N**, the top of this range, not the 510 N estimate itself. The former 430 N was not
reachable. Use 510 N as the working drag, with 455–590 N as the range, and check that a design still copes with 585 N.

## 5. Sortie

Site at 1500 m, burner at 1700 K, lit at Mach 0.6, 7 s held at Mach 1.05. Area-rule drag, to stay on the safe side; with the
simulated drag the total is 2.80 kg, or 2.95 kg at 1800 K.

| Phase | Time s | Fuel kg |
|---|---|---|
| Start and checks | 45 | 0.18 |
| Take-off run, 210 m, lift-off at 64 m/s | 6 | 0.08 |
| Climb to 3048 m at Mach 0.5, unlit | 21 | 0.27 |
| Position and turn | 40 | 0.31 |
| Accelerate and hold, 7.8 km of track, burner lit 20 s | 30 | 1.01 |
| Decelerate and return | 45 | 0.35 |
| Circuit and approach | 60 | 0.32 |
| One go-around | 60 | 0.35 |
| **Total** | | **2.86 kg, 3.53 L** |

- **The 3.0 kg fill covers this with one go-around.** With 1800 K and the 90 mm throat the total is
  2.99 kg, so nothing is left for fuel the tank cannot deliver. Before that option is flown, find room for about
  0.15 kg more fuel. On a day 15 K warmer it needs 3.5 kg and does not fit.
- The run assumes a lift coefficient of 0.9, rolling friction of 0.03 (the layout has no wheels, so this
  is the launch cradle) and about 300 N of unlit thrust, which needs stand step 3 of 46. It allows
  nothing for rotation, wind, slope or a rejected take-off. With the 90 mm throat the run is 224 m.
  Doc 51 plans on 150–185 m, with different friction and thrust. Use the longer figure until the stand test.
- The dash covers 7.8 km. Whether the pilot can keep the aircraft in sight is a rules and safety
  question outside this document.

## 6. Limits

- The simulated drag has no friction in the flow, lift, trim or control deflection (49 §4). The area-rule drag is a slender-body, Mach 1 method. It has no shock-boundary-layer
  separation, jet interaction or canopy. The rise with Mach number is an assumed shape (44).
- The burner has never run. Flame holding (46 §7) is still the biggest propulsion risk.
- The shape is a snapshot of PR 4. If the layout changes, rerun
  `proposals/propulsion/snapshot_layout.py` and then the tool. Its trade cases need SciPy.
