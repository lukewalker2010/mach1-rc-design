# 52. Proving Mach 1: error budget and flight profile (R09, R15)

**2026-12-27 · Analysis only. R09 and R15 stay open.**
Reproduce: `python3 tools/mach_error_budget.py`

Rule 3.7 requires Mach above 1.0 after measurement uncertainty. The prize page
FAQ gives a nominal indicated Mach of at least 1.02. The Measurement and
Verification Protocol itself is not linked there and was not available.

## Main finding: static port position dominates

The pressure ahead of the nose is not free-stream pressure. In
[NACA Report 1239](https://ntrs.nasa.gov/api/citations/19930092244/downloads/19930092244.pdf)
a sharp-nosed body gave these static errors, as a share of impact pressure:

| Distance ahead of nose | Below critical Mach | Peak near Mach 1 |
|---|---|---|
| 0.5 body diameter | 0.08 | not extracted |
| 1.7 body diameters | 0.015 | 0.040 |

Once the bow shock passes the ports, at about Mach 1.0 for the 1.7-diameter case,
the error falls towards that of the probe alone
([NACA Report 1364](https://ntrs.nasa.gov/api/citations/19930092348/downloads/19930092348.pdf)).

The present probe projects about 20 mm (07 §3.1), or 0.1 diameter. **It needs a
boom at least 1.7 body diameters ahead of the nose, carrying both pitot and
static ports.** That is 315 mm for the original 185 mm body and 328 mm for the 193 mm
body proposed in doc 41, which now carries a 330 mm boom.

An open intake adds its own error that changes with engine airflow, so the calibration must include a running engine.

## Error budget at 10,000 ft

All errors are stacked in the same direction. The last column is the lowest
reading that still proves Mach 1.0.

| Sensors | Static position error | Error at Mach 1.05 | Must read at least |
|---|---|---|---|
| Low cost: TE 50 psi differential, Honeywell HSC 15 psi absolute | 0 | 0.007 | 1.007 |
| | 0.010 (**assumed**, after shock) | 0.015 | 1.015 |
| | 0.040 (before shock) | 0.040 | 1.039 |
| Precision: [Honeywell PPT2](https://static.datasheets.com/doc/19363139-honeywell-ppt2-0005dff2vs-ds.pdf), ±0.075% full scale | 0 | 0.001 | 1.001 |
| | 0.010 (assumed) | 0.010 | 1.009 |

- The low-cost row uses ±0.25% accuracy only and leaves out temperature drift, so
  it is optimistic. Calibrate over temperature or budget more.
- PPT2 units weigh 125 g each before fittings. Better sensors gain less than a
  better boom does, so buy the boom and calibration first.

## Second, independent method

Rule 3.7 also accepts GNSS speed with atmospheric data.

| Remaining wind error | Temperature error | Mach error |
|---|---|---|
| 1 m/s | 0.5 K | 0.004 |
| 2 m/s | 1 K | 0.008 |
| 5 m/s | 2 K | 0.019 |

GNSS velocity error is only 0.05 m/s
([NEO-M8P](https://content.u-blox.com/sites/default/files/NEO-M8P_DataSheet_UBX-15016656.pdf));
that receiver reaches 10 Hz only in GPS-only mode. Wind and temperature at dash
altitude matter far more. Measure both near flight time, for example with a
balloon sounding. The two opposite runs then bound the remaining wind.

**Use both methods.** They share no sensor, so agreement is real evidence.

## Altitude trap

The same static error corrupts pressure altitude. At 0.040 it reads **276 m low**,
against 81 m low at Mach 0.9, then jumps back when the shock passes. An honest
level run would appear to break the 10 m limit in rule 3.4. So:

- apply the static calibration to altitude as well as Mach;
- log GNSS height as an independent record of the same phase;
- fly a slight climb from Mach 0.8, so "no net loss" holds beyond the error.

## Flight targets

| Quantity | Target | Reason |
|---|---|---|
| Corrected Mach during the hold | **1.05** | Clears 1.02 and the 1.015 budget with room for speed control |
| Never below, during the hold | 1.02 | Prize page nominal value |
| Hold time | 7 s | 5 s plus margin for a dropped sample or late start |
| Start of the count | After the visible shock jump | Before it, the error is up to four times larger |
| Altitude change, Mach 0.8 to end | Climb 10–20 m | Positive after a few metres of uncertainty |
| Headings | Opposite within 10° | Rule 3.5; plan for 5° |

## Log checker

`tools/prize_run_check.py` tests a pair of corrected logs for the 5 s interval,
the 1.02 value, Mach above 1.0 after uncertainty, the 10 m limit, net altitude,
gaps, and opposite headings. It flags any descent while accelerating for review.
A pass means "candidate", not certification.

```sh
python3 tools/prize_run_check.py RUN1.csv RUN2.csv --altitude-uncertainty-m BOUND
```

`tools/flight_log_check.py` remains the check on raw pressures.

## Tests needed to close

Boom calibration in a transonic tunnel or by tower or pacer fly-by; sensor
calibration over temperature; tubing lag; two separate loggers with synchronised
clocks. The calibration must cover Mach 0.8–1.1, because a low-speed calibration
says nothing about the shock passage.
