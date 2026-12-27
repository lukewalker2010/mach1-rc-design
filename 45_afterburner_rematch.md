# Re-matched Afterburner Proposal (R07 / R08)

**2026-12-27 · E2 support · PROPOSED. Not a released design; I-03 is unchanged.**

> **Taken further in 46 (PR 5).** The candidate there keeps the 110 mm bore but uses a **fixed 88 mm throat with
> no moving nozzle**, and weighs about 3.1 kg installed. Read §3 below as the option that was considered first.

```sh
python3 tools/ab_rematch.py
```

## 1. Why the current unit cannot work

- **Throats.** With about 2.1 bar at the turbine exit, the 45 mm dry and 55 mm
  wet settings pass 0.39 and 0.45 kg/s of the engine's 1.06 kg/s. The 35 mm
  transition bore passes 0.23 kg/s. Running this hardware would back-pressure
  the engine into surge or overtemperature. **Do not fit it to a running engine.**
- **Bore.** Gas enters an 80 mm liner near M0.70 (440 m/s). Adding heat to a duct
  drives it towards Mach 1, which here happens near 1240 K. No fuel schedule reaches 1800 K.
- **Length.** 200 mm gives about 0.4 ms of residence, far too short to burn.
- **Position.** It ends at 1.80 m in a 2.60 m body, so it would exhaust into the tailcone.

## 2. Proposal

| Item | Documented | Proposed |
|---|---:|---:|
| Bore | 80 mm | **110 mm** (minimum; 125 mm is easier to keep lit) |
| Burner length | 200 mm | 550 mm, after a 125 mm diffuser |
| Inlet Mach / speed | 0.70 / 441 m/s | 0.30 / 192 m/s |
| Residence | 0.4 ms | 2.2 ms |
| Gas temperature | 1800 K, not reachable | 1700 K target, 1500 K minimum useful |
| Throat unlit / lit | 45 / 55 mm | 75–77 / 88 mm |
| Net thrust, M1.05 | 482 N | 659 N (593 N at 1500 K) |
| Burner fuel | 27 g/s | 25 g/s at 80% efficiency, 34 g/s at 60% |
| Mass | 0.83 kg | about **2.7 kg**, of which 1.3 kg is allowances |

The 110 mm bore needs about 133 mm of body diameter with shell, gap, blanket
and skin. In a 2.60 m body whose tail closes to the nozzle, that fits only if
the burner ends **about 0.30 m ahead of the exit**. A 125 mm bore in the
same place costs 30 N or more of extra drag. The airframe layout must settle this.

## 3. Nozzle: a position that rests open

The first version should have **two positions, not a modulating iris**, and
should rest **open** at the lit size:

- Losing the flame, power or actuator leaves the engine with less back-pressure, away from surge.
- Unlit with the nozzle open, the model still gives about 340 N static at
  1500 m and 230 N at M0.88. That is enough to fly home.
- The full dry thrust at 75–77 mm is needed only for take-off and climb.
- This agrees with the interlock in 53: no fuel until measured open, and
  open until 2 s after the last flame.

With the nozzle open and unlit the model needs 11–19% more airflow at the same
rpm, which the compressor may not pass. Real unlit thrust could be lower. This
is a stand measurement, not a settled number.

A **fixed** open nozzle would remove the actuator. At 1500 K sizing, unlit thrust
is 367 N static at 1500 m and 284 N at M0.88, so it could take off and light at
speed. It is worth testing first, because it is the simplest and lightest option.

## 4. Fuel system

About 5–6 bar at the pump: 2.1 bar duct plus roughly 4 bar across the injectors.
15 lists the ZY-4S curve as interpolated, with shutoff at 7 bar, and needs
34 g/s if combustion efficiency is only 60%. **Treat the pump as unselected** and
measure one before committing. The systems design reserves 10 A at 12 V.

## 5. Biggest risk: keeping it lit

192 m/s is high for a gutter-stabilised flame, and 2.2 ms is short. No measured
afterburner result for this engine class was found; one university team working
on a JetCat P100
[rejected an afterburner on weight](https://core.ac.uk/download/395415818.pdf).
Before flight hardware, test in this order:

1. Cold flow: pressure loss of gutters and spray ring, target ≤ 5%.
2. Boilerplate (thick steel) burner at 110 and 125 mm bore, fixed 88 mm throat,
   on the stand. Measure light-off, blow-out, exit temperature and thrust.
3. Choose bore, length and gutter blockage from that data. Then build light.

| Stand target, sea level ISA | Net thrust | Throat |
|---|---:|---:|
| Unlit, matched throat | 488 N | 77 mm |
| Lit, 1500 K | 565 N | 85 mm |
| Lit, 1700 K | 599 N | 88 mm |

The 700 N stand target in 21 is above what this model gives at 1800 K (615 N).
Static thrust alone still cannot pass R07: the same stand reading gives 614 or
659 N in flight for intake recovery of 0.92 or 0.96. Measure turbine-exit
pressure and airflow too.

**Stop rule:** if the boilerplate cannot hold 1500 K, single-P550 reheat does not
close with useful margin. Fall back to the thin-wing dry aircraft or the P1000-PRO (44).

## 6. Not covered

Liner cooling, transients, shell and skin temperatures, screech, structure and
control. The 112-hole cooling schedule and existing CAD belong to the 80 mm unit
and do not carry over. New CAD should wait for the stand data and the settled layout.
