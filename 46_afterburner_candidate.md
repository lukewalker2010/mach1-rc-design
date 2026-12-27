# 110 mm Afterburner Candidate (R07 / R08)

**2026-12-27 · E2 support · BASELINE burner since Luke approved layout 41. Not released for manufacture
or a hot run.** I-03 follows it. The CAD in 36 is the old 80 mm unit. Follows the proposal in 45.

```sh
python3 tools/ab_candidate.py                                    # sizing
python proposals/propulsion/ab_candidate/gen_ab_step.py          # CAD, pinned CadQuery env
python3 -m unittest tests.test_ab_candidate -v
```

![Lengthwise section of the candidate](proposals/propulsion/ab_candidate/abc_section.png)

## 1. The candidate

| Item | Value | Basis |
|---|---|---|
| Length, stations | 960 mm cold in a 975 mm envelope, 1625–2600 mm; it grows about 15 mm (48) | Envelope of the airframe layout (41, PR 4 commit 47a41a1) |
| Outside diameter | 119 mm shell, 126 mm over a 3 mm wrap to station 2300, then a 130 mm cone to 94 mm, 100 mm over the wrap | Fits the 133 mm clear bore and passes between the tail hubs |
| Liner bore | 110 mm | 80 mm thermally chokes (45) |
| Throat | **88 mm, fixed**, exchangeable ring | §2 |
| Flameholder | One V ring, 15 mm wide, 30° included, mean radius 31 mm, 4 arms, 31% blockage | §3 |
| Fuel | 6 bars, 18 orifices of 0.33 mm, 104 mm ahead of the flameholder | §4 |
| Cooling | Turbine gas in a 4 mm gap, 576 holes of 2 mm, 8% of flow; tailpipe about 5% more | §5 |
| Metal mass | 2.13 kg from CAD, Inconel 625 throughout | §6 |
| Net thrust, M1.05, 3048 m | 658 N at 1700 K, 590 N at 1500 K | `match()` |

**Interface to confirm with JetCat:** the duct bolts to the turbine-exit flange with
the **stock exhaust cone removed**, assumed 95 mm bore. Behind the stock cone
(about 75 mm in this model) the gas would already be near Mach 1. Flange size,
bolt pattern and permission to remove the cone are unknown.

## 2. Fixed throat instead of a moving nozzle

45 suggested two positions resting open. This goes one step further: **leave the throat
at the lit size and delete the actuator.** The price is weak unlit thrust.

| Condition, unlit | Net thrust N | Drag N |
|---|---:|---:|
| Static, sea level | 343 | |
| Static, 1500 m field | 303 | |
| M0.50, 2500 m | 191 | 81 |
| M0.60, 3048 m | 175 | 104 |
| M0.80, 3048 m | 163 | 175 |

These assume the compressor passes at most 5% more air than normal. With 15% they
rise by 34–43 N. That limit is unpublished.

- **Light at M0.5–0.6, not M0.88.** At 20 kg the run from M0.5 to M1.05 takes 14–18 s
  when lit at M0.60. Lit at M0.75 it may never get there.
- Flame-out takes load off the engine, so it moves away from surge. No actuator can jam.
- **Overfuelling is the danger.** Above about 1690–1715 K the 88 mm throat is too small and
  turbine temperature rises above its normal maximum. Limit burner fuel on engine
  EGT, with an independent trip. The interlock in 53 can treat nozzle position as always open.
- Allow about 0.15–0.2 kg more fuel than 44, for the longer lit run: **about 2.8–3.0 kg**
  including one go-around. 47 has the sortie on the current airframe.
- Throat rings of 80, 84, 88 and 90 mm let the stand find the right size cheaply.

## 3. Will it hold a flame?

There is real data near this speed. NACA tested a full-scale burner at 190 m/s with
30° gutters, 38 mm wide, at 31% blockage
([RM E56D10](https://ntrs.nasa.gov/citations/19630002634)). It reached 90–95% efficiency at
its best conditions, falling to about 80% at 0.38 bar.

| | This candidate, M1.05 | RM E56D10 |
|---|---:|---:|
| Speed at the gutter | 171 m/s | 190 m/s |
| Pressure | 1.95 bar | 0.38–1.29 bar |
| Gas temperature | about 1110 K | about 944 K |
| Gutter width | 15 mm | 38 mm |
| Blow-out loading against its 0.38 / 1.29 bar cases | 0.33 / 1.05 | 1 |
| Transit time x pressure | 9.1 ms·bar | 2.9 (80%) to 9.8 (95%) |

Higher pressure and temperature roughly pay for the small gutter. That supports trying
it; it does not show it works. **Three reasons for doubt:**

1. **Narrow gutters.** Another NACA test found 13 mm gutters performed badly, while
   38–51 mm ones were alike ([RM E53H15](https://ntrs.nasa.gov/api/citations/19930087677/downloads/19930087677.pdf)).
   Its best burner pressure was lower than here, but 15 mm is close to the bad case.
2. **Light-up is harder than running.** Behind the open throat at M0.6 the gas is only
   about 800 K and 1.0 bar. Loading is then about the same as NACA's hardest case.
   Static at sea level it is a third easier, so **a static light-up does not prove an air start.**
3. **Fuel arrives wet.** A 40 µm droplet needs 2–4 ms to evaporate and has 0.5 ms before
   the flameholder and 4.7 ms in total. Full-size burners allow about 500 mm of mixing; this has 104 mm.

The loading comparison uses DeZubay-type exponents and is only good for ratios.

## 4. Fuel injection

18 plain orifices of 0.33 mm across the gas stream, in three radii centred on the gutter.

| Burner fuel | Orifice drop | Pump gauge pressure at M1.05 |
|---:|---:|---:|
| 16.5 g/s | 1.7 bar | 3.5 bar |
| 25 g/s (1700 K, 80% efficient) | 3.9 bar | 5.7 bar |
| 34 g/s (1700 K, 60% efficient) | 7.2 bar | 9.0 bar |

The ZY-4S is listed with a 7 bar shutoff in 15, so it **cannot cover the low-efficiency
case**. A pump rated to at least 10 bar at 35 g/s is needed; none has been selected.
Orifices this small need a filter of about 40 µm or finer and a purge at shutdown to limit coking.

## 5. Cooling

**The old scheme cannot work with any burner.** Doc 17 film-cools the liner with ram
air. At M1.05 ram air reaches about 1.3 bar and the duct is near 2 bar, so gas
would flow out through the holes. Full-size afterburners feed the liner with turbine
gas, and this does the same: the front edge of the liner takes the outer 4 mm of the stream.

| Lit at 1700 K | Range over film and flow assumptions |
|---|---:|
| Liner | 1285–1380 K |
| Outer shell | 1155–1230 K |
| Shell hoop stress | 20 MPa |
| Shell, unlit cruise | about 780 K |

- That is beyond stainless steel, so the shell is Inconel 625 too. At these temperatures the
  liner and shell have a **short, consumable life**. Creep and oxidation life need material data and inspection.
- **Tailpipe:** the last 119 mm before the ring is a straight 90 mm pipe. It needs its own cooling: four film
  rows of 1.5 mm holes and the sliding joint at the ring, about 25 g/s each. The wall is then
  about 1320 K (1290–1380 K). Without the film it is about 1430 K, close to where Inconel 625
  stops being usable (it starts to melt near 1560 K). The pipe costs about 1% of total pressure.
- **Tail shielding, soak after shutdown and the growth joints are in 48.** A 3 mm microporous wrap now runs to the throat ring.
  The tail-skin figures below are for the earlier 4 mm blanket.
- Annulus pressure pushes the liner inwards. A 0.3 mm liner has about 2.6 times
  the assumed buckling pressure. Test this in cold flow.
- **Tail skin:** with a 4 mm blanket and 33 g/s of ram air in a 3 mm gap the skin
  runs near 355 K, but the blanket face is about 535 K. Use a metal skin beside the
  burner. **On the ground there is no ram air**, so runs need a blower and a time limit.

## 6. CAD and mass

Eight separate parts, counting the wrap and links, and an assembly are in `proposals/propulsion/ab_candidate/`. All dimensions come
from `tools/ab_candidate.py`. As in 36, every part imports as **one valid solid with no debris and the
intended extent**; the test repeats that when OpenCascade is present. Unlike 36 the
assembly keeps parts separate, and **all 28 pairs show no interference** when cold.

| Part | kg |
|---|---:|
| Diffuser | 0.24 |
| Fuel ring and bars | 0.04 |
| Flameholder | 0.12 |
| Liner, 0.3 mm | 0.69 |
| Shell, 0.4 mm | 0.99 |
| Throat ring | 0.06 |
| **Metal** | **2.13** |
| Wrap and foil, links (48) | 0.34 |
| Fasteners, igniter, lacing (allowance) | 0.15 |
| Pump, valves, lines, forward in the body (allowance) | 0.60 |
| **Installed** | **about 3.2** |

CAD limits:

- Only 2 of the 28 cooling rows are modelled, to keep files small. The full schedule is in `abc_cooling_holes.csv`.
- The fuel bars and flameholder pins pass through the wall, so they must be fitted from outside or
  inside first and then brazed or welded. They are drawn already joined.
- Growth: the liner slides in the throat ring and three links carry the rear (48 §5).
- The throat ring slides over the shell end, 95 mm outside, and is held by six radial screws. The largest
  throat that fits this shell is 90 mm.
- No tolerances, weld details, lacing, igniter, mounts or ventilation are drawn.

## 7. What only a stand test can settle

1. Whether a 15 mm gutter lights and stays lit, at running and at air-start conditions.
2. Combustion efficiency in this length with this spray.
3. How much extra air the compressor passes with an open throat, so unlit thrust.
4. Real turbine-exit temperature, pressure and swirl.
5. Pressure loss, liner temperature, and whether it screeches.

## 8. Flame-stability test plan

Use a thick-walled steel version first, with the flight-size gas path. This is a plan,
not a released procedure: 21, 24 and 35 still govern the rig, and **no hot run until the
stand, guarding and independent fuel cut-off are proven.**

| Step | Test | Continue if |
|---|---|---|
| 0 | JetCat answers on the flange, cone removal and allowable back-pressure | In writing |
| 1 | Water spray of the fuel ring at 1.7–7 bar | Bars match within 5%, no dribble |
| 2 | Cold air through the full unit | Loss ≤ 5%; liner does not move |
| 3 | Engine with the 90 mm then 88 mm ring, **no burner fuel**, idle to full rpm | EGT, rpm and airflow inside JetCat limits; no surge |
| 4 | Light-up at full rpm, minimum fuel, 3 s bursts | Lights in < 1 s on 10 of 10 tries |
| 5 | Lean blow-out: step fuel down at full rpm and at reduced rpm giving 1.0–1.1 bar in the duct | Stays lit to half design fuel |
| 6 | Step fuel up to 1500, 1600, then 1700 K, 5 s each | EGT below its unlit matched limit |
| 6b | Only after step 6 passes: 90 mm ring, up to 1800 K, 5 s | As step 6; tailpipe wall below 1400 K. Worth about 30 N (47) |
| 7 | Endurance 20 s, three times, inspecting the liner between | No cracks, burn-through or screech |

**Measure:** thrust, airflow (calibrated bellmouth), both fuel flows, duct total and static pressure
at 1 kHz or faster for screech, EGT, exit gas temperature by rake or from thrust and
flow, liner and shell temperature, and video.

**Vary, one at a time:** gutter 15 then 20 mm, spray distance 104 then 60 mm, throat ring, bore 110 then 125 mm.

**Reduced rpm matters:** step 5 is the only cheap stand-in for air-start pressure. It does not
reproduce the lower gas temperature at the same time, so keep margin.

**Always:** remote operation, nobody in line with the turbine or exhaust, burner fuel cut by loss of flame
signal within 0.3 s, purge at least 5 s at idle before any relight, and no
relight if fuel has pooled.

**Stop or change course** if step 5 fails with both gutter widths, or if step 6 cannot
hold 1500 K. Then use 125 mm bore, which costs body diameter, or the fallbacks in 45 §5.
