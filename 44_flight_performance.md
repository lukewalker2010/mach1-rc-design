# Flight Performance Check: Can It Reach and Hold Mach 1? (R07 / R14)

**2026-12-27 · E2 support · First-order estimates. R07, R08 and R14 stay OPEN.**

> **Superseded for the current aircraft.** The margins below are for a generic 16.5 kg smooth body, before
> an airframe was laid out around the engine. Doc 47 (PR 6) flies the real layout at about 22 kg: the share
> of draws closing at 1700 K is then **about 4 in 10, not 99%**. Use 46 for the burner and 47 for
> thrust, drag, odds, fuel and tank size. The checks of the old baseline in §2 still stand.

```sh
python3 tools/flight_performance.py     # engine cycle, drag, mission, uncertainty
python3 tools/area_rule.py              # wave drag of a body shape
python3 -m unittest tests.test_flight_performance -v
```

## 1. Answer

**Not as documented. Plausibly yes with four changes to the same single-P550 concept.**
All figures are at M1.05, 3048 m, standard day.

| Aircraft | Net thrust N | Drag N | Reaches and holds M1.05? |
|---|---:|---:|---|
| Documented body, inlet and afterburner | 482 at most | 616–680 | No. The nozzle and 35 mm duct also choke the engine. |
| P550 dry, smooth body | 466 (sampled median 416) | 490 (508) | No. Stalls near M1.03 on nominal values. |
| P550 reheat 1500 K, smooth body | 593 (543) | 501 (519) | Yes on nominal values, thin margin |
| **P550 reheat 1700 K, smooth body** | **659 (605)** | **501 (519)** | **Yes, about 86 N median worst-point margin** |
| P550 reheat 1700 K, documented body | 659 (605) | 616 (636) | Nominal only; fails in most samples |
| P1000-PRO dry, 247 mm smooth body | 890 (809) | 798 (827) | Nominal yes; 39% of samples, at roughly 23 kg |

Drag for the documented row spans an 82 mm lip and closed base (616) to the
105 mm lip and open base (680). Medians are lower than nominal because the
sampled losses (rpm, recovery, ECU fuel limit) are mostly one-sided.

The four changes, all proposals that need the owners' interface review:

1. **Exhaust sized for the engine:** throat about 75 mm unlit and 88 mm at
   1700 K, instead of 45/55 mm (I-03) and the 35 mm flange bore.
2. **Afterburner bore of at least 110 mm**, about 550 mm long, instead of 80 x 200 mm. See 45.
3. **Body with one smooth maximum and no waist**, tail closed to the nozzle.
4. **Inlet lip about 82 mm** instead of 105 mm (I-02).

## 2. Baseline figures checked

AGENTS §3 asks that these not be silently re-derived, so 18, INTERFACES and
AGENTS are **unchanged**. This table is the evidence for changing them.

| Baseline claim | This check | Finding |
|---|---|---|
| Air 1.10 kg/s at M1/10 kft | 1.03 kg/s | Broadly agrees (6% lower with 0.96 recovery) |
| Net dry about 257 N | 452 N nominal; 397–446 N P10–P90 at M1.05 | **Too low.** It scales a static jet velocity and drops nozzle pressure thrust, which grows with ram pressure (nozzle pressure ratio 1.8 static, 2.9 at M1) |
| Net wet about 465 N at 1800 K | 690 N at M1.05, **only in a wider duct** | The figure is low, but the 80 mm hardware cannot make 1800 K |
| 45/55 mm iris | passes 0.39/0.45 of 1.06 kg/s | **Cannot work** at the available ~2.1 bar |
| 80 mm liner | inlet M0.70, thermally chokes near 1240 K | **Cannot work** |
| Hump drag ≤ 430 N | 490–501 N best shape, 616–680 N documented | **Not met** by any configuration here |
| Body wetted area 0.78–0.85 m² | 1.16 m² by integrating the 29 body law | **Too low** |
| 2.0 L fuel for two sorties | 2.57 kg (3.2 L) for one | **Too low**; refuelling between flights is allowed |

JetCat publishes pressure ratio 3.8 and 2129 km/h exhaust velocity in its
[PRO catalogue 2024](https://www.jetcat.de/jetcat/2024/2025/JetCat%20PROEngines%202024.pdf)
and [P550-PRO-S page](https://www.jetcat.de/en/productdetails/produkte/jetcat/produkte/Professionell/P550%20PRO-S);
32's note that these were unsupported is out of date.

## 3. Engine model

The cycle is fitted to catalogue static thrust, airflow, pressure ratio and
fuel. Turbine-exit total pressure is the value that reproduces 550 N. The
turbine guide vanes and matched exhaust throat are choked, so turbine
temperature ratio is constant; compressor work follows rpm²; rpm is capped.

- It implies turbine efficiency 0.76, which is plausible, and a mean
  turbine-exit temperature near **1118 K**. That is above the 1023 K (750 °C)
  catalogue EGT limit. Forcing 1000–1023 K instead needs turbine efficiency
  0.85–0.99. Either the ECU probe reads below the mean or a catalogue figure is
  loose. Net dry thrust moves by only a few percent, but **hot-section
  design must not assume 1000 K** until measured.
- Full rpm at M1.05 asks for about **10% more fuel than the static maximum**.
  If the ECU caps flow at 1650 ml/min, dry thrust drops from 466 to 420 N. Ask
  JetCat. One third of the samples carry this cap.
- JetCat publishes no flight thrust or map. This is an inference from static data.

## 4. Drag model

M1.05 budget for the smooth-body reheat aircraft: body friction 160, body wave
108, wing wave 59, wing friction 41, excrescences 36, tail wave 29, spillage 19,
tail friction 16, interference 14, base 10, cooling scoop 9 N. Total 501 N.

- **Why it exceeds `aero_evaluation.py` (338 N):** that tool uses 0.78 m² wetted
  area, holds wing wave drag at its floor at M1.05, assumes a near-ideal
  body, and has no spillage or interference.
- **Body shape** is computed with a sonic area-rule integral. The current body
  law with its waist is 2.7 times the Sears–Haack minimum, 2.0 without the waist,
  and about 1.0 for a smooth open-nosed body (1.22 is used, to allow for the lip).
  Each 1.0 costs about 81 N. The waist adds drag because it adds two extra
  curvature changes; it only helps if it matches the wing's area, and this one does not.
- **Wing wave** drag uses transonic similarity for biconvex sections with sweep relief.
- **Check against flight data:** for a fineness-12 body the model gives 0.112 at
  M0.99 and 0.168 at M1.05 on frontal area. About 0.10 and 0.167 follow from
  the interference percentages stated in
  [NACA RM L53C31](https://ntrs.nasa.gov/api/citations/19930087730/downloads/19930087730.pdf).
  That is an inference from its text, not a reading of its plots.

| Lever, M1.05 | Change |
|---|---:|
| Documented body shape instead of smooth | +120 N |
| 105 mm lip instead of 82 mm | +52 N |
| Open flat base out to 110 mm | +34 N |
| Body 10 mm fatter | +33 N |
| Wing and tail 3% thick | −39 N |
| Wing area −20% (raises landing speed) | −21 N |
| Body 0.3 m longer | −5 N |

## 5. Uncertainty

2000 samples over the ranges in `sample()`. **The ranges are engineering
judgement, not measured statistics.** The shares below rank options; they are
not probabilities of winning, and assume the burner works at the stated temperature.

**These shares are for the generic 16.5 kg body only.** For the real layout use 47, where about 4 in 10
draws close at 1700 K and about 7 in 10 at 1800 K.

| Reheat temperature | Samples closing M0.95–1.05 | Worst-point margin P10/P50/P90 N |
|---:|---:|---|
| 1400 K | 40% | −49 / −7 / +35 |
| 1500 K | 77% | −18 / +25 / +69 |
| 1600 K | 95% | +12 / +56 / +101 |
| **1700 K** | **99%** | **+42 / +86 / +133** |
| 1800 K | >99% | +70 / +115 / +163 |

**Weather matters as much as hardware.** At 1700 K a day 15 K warmer than
standard drops the share to 75%; 15 K colder raises the P10 margin to +100 N.
Schedule attempts for a cold morning.

**Dry only** is not credible for the current wing. With 3% sections, 20%
less wing and a day 15 K colder than standard, 60% of samples hold M1.05. That
makes the landing problem in R06 worse, so it is a fallback.

## 6. Mission fuel

1500 m field, 3048 m dash, 16.5 kg at start, 1700 K, M1.05 held 8 s:

| Phase | Time s | Fuel kg |
|---|---:|---:|
| Start, taxi, checks | 45 | 0.18 |
| Take-off and climb at M0.5 | 27 | 0.51 |
| Position and turn | 40 | 0.27 |
| Accelerate and hold (5.7 km of track) | 20 | 0.71 |
| Return, circuit, approach | 105 | 0.59 |
| One go-around in reserve | 60 | 0.31 |
| **Total** | | **2.57 (3.2 L)** |

A **3.5 L** tank would do for this body; the real layout needs **3.0 kg** usable, a 4.07 L tank (47 §5). Part-throttle fuel is interpolated between catalogue idle
and maximum. Phase durations are assumptions. The 5.7 km run-in must also fit
inside the site, radio range and any flight authorisation.

## 7. Proposed changes to the contracts (18 §2.3, INTERFACES §2)

**Applied on 2026-12-27** as the last column shows, with one difference: the drag contract is set at 590 N,
the top of the simulated range, which leaves 10% in reserve against 650 N.

The last column replaces the third wherever they differ.

| Contract | Now | First proposal, generic body | **Current proposal (46, 47)** |
|---|---|---|---|
| Net wet thrust | ≥ 450 N at M1.0 | ≥ 600 N at M1.05, 3048 m | ≥ 650 N at M1.05, 3048 m |
| Drag | ≤ 430 N hump | ≤ 520 N at M1.05, from an area-ruled shape | Leave the contract for now; working figure 510 N, range 455–590 N, by simulation (49, unproven) |
| Dash Mach | 1.10 sustain | 1.05 indicated for ≥ 7 s (52) | Same |
| Inlet lip / throat | 105 / 103 mm | about 82 / 80 mm | 80 / 78 mm |
| Exhaust throat | 45 / 55 mm | about 75 / 88 mm | Fixed 88 mm, 90 mm once proven; no moving nozzle |
| Fuel | 2.0 L | 3.5 L, one sortie | 3.0 kg usable in 4.07 L, one sortie |

## 8. What would settle it

1. JetCat: exhaust diameter, turbine-exit pressure and temperature, compressor
   map, and what the ECU does at ram conditions. Cost: an email.
2. Stand run with a turbine-exit pressure probe and calibrated bellmouth (24, 35).
3. CFD of the settled body, M0.95–1.10, with a flowing inlet and jet.
4. Instrumented subsonic flights; drag at M0.8–0.95 checks friction and drag rise.
