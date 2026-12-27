# 53. Abort chain and afterburner control logic (R12 candidate)

**2026-12-27 · Logic tested on a PC only. R12 stays open.**
Code: `firmware/ab_safety/`. Tests: `python3 -m unittest tests.test_ab_safety -v`

Rule 3.3 requires a human with continuous command and immediate abort.

## Faults found in doc 16

| Doc 16 behaviour | Problem | Now |
|---|---|---|
| On radio loss, hold state about 1.5 s | Fuel keeps burning with no pilot; 18 §5.3 allows 0.5 s | Cut fuel once the last good frame is older than the limit (100 ms in tests) |
| Over-temperature abort at 1050 °C using a MAX6675 | That converter's range ends at about 1024 °C, so **the abort can never fire** | Use MAX31856 (doc 33). Limit applies to a wall probe |
| Block ignition above 650 °C engine exhaust | Datasheet range is 480–750 °C, so it can block normal full power | Replaced by an upper limit to set from the engine maker, which also ends a burn |
| Fuel opens while the nozzle takes 1 s to open | Lighting against a small nozzle can surge the engine | No fuel until the measured nozzle position is open |
| Nozzle closes on a timer after abort | Can close on a live flame | Stays open until 2 s after the last flame |
| Control to 900 °C exhaust | Contradicts the 1800 K (1527 °C) design point, beyond type K range | Fuel must be metered from a bench-measured schedule |
| 2 s watchdog | Four times the whole abort allowance | Target 100 ms, plus the separate cut below |

## Two series fuel cuts

1. **Controller:** runs `ab_step()` and drives switch 1.
2. **Abort switch:** a separate receiver channel drives switch 2 through its own
   hardware. It opens on the pilot's command, on receiver failsafe and on loss of
   its signal. It shares no processor or software with the controller.

Both switches must be on for the valve or pump to have power. The valve is
normally closed, and pull-downs hold both switches off during reset.

Both cuts still depend on one receiver. That is acceptable only because its
failure cuts fuel. Prove it by removing receiver power on the bench.

## Overfuelling trip

The propulsion work (doc 46) proposes a fixed 88 mm throat. Too much burner fuel
then chokes it and drives engine exhaust temperature up. So:

- `ab_step()` ends the burn above `max_egt_k`, or if that reading is lost.
- A second exhaust thermocouple with its own hardware comparator opens abort
  switch 2, without the controller. Set its trip relative to its own unlit,
  full-speed reading on the stand, since it may read differently from the
  engine's probe.
- The provisional ceiling on the engine's own probe is 750 °C, the top of the
  datasheet range. JetCat has not confirmed a trip value.
- For a fixed nozzle, feed `nozzle_pos = 1`. The moving-nozzle logic stays.
- Burn time is a caller-set limit. Doc 47 computes 20 s lit per dash. Use
  25 s as the limit, which leaves some margin. The 20 s
  value in the tests must not be carried into flight.

## Burn-through loop

A hole in the burner can leave the flame lit, so the flame-loss trip cannot see it.
Doc 48 (pull request 7) suggests a thin wire loop along the burner wrap. `ab_step()`
now ends the burn, and refuses to arm, unless it reads that loop as unbroken.
Wire it so that a broken wire or loose plug reads as broken, and run the same loop
through abort switch 2. Doc 48 section 4 specifies the candidate: 0.5 mm bare 1350
aluminium, about 7.8 m and 1.1 Ω cold, with both ends near station 1750. Untested.

- **It limits damage but does not protect the skin.** In the jet doc 48 assumes, the
  wire melts in 0.13–0.49 s and the skin under it passes its limit in 0.15–0.29 s,
  before the shut-off time below is added. Keep that time as short as possible.
- **Inspect the liner and shell before every burn.** The loop does not replace this.
- **If the loop is open after a ground burn or a stop without a blower,** inspect the
  wrap before burning again. Heat soak alone can reach 830–900 K, close to the
  wire's 923 K melting point.
- Vibration may break the wire and end a burn for no reason. Check on the engine rig.

## Heat after shutdown

These figures are calculated in doc 48, not measured. The tail skin is hottest one
to four minutes after shutdown, so the aircraft is not safe to touch when it stops.

- **After every landing:** within one minute, take out a packed canopy or put a
  blower on the ventilation inlet. The skin at the drogue housing reaches about
  450 K, or 474 K with poor insulation.
- **Every ground burn:** run a 33 g/s blower on that inlet during the burn and for six
  minutes after. Without it the skin reaches about 570 K. No blower, no burn.
- Handle the tail with heat-proof gloves and a contact thermometer.

## Tested properties

- Every listed fault, including a broken burn-through loop, stops valve, pump and igniter in the same control step.
- Fuel never flows with stale radio, bad temperature data or a closed nozzle,
  across 80,000 random steps.
- After any stop, relighting needs live switches seen off and a rest period.
- A reset with switches already on does not arm.
- Missing or zero limits refuse to arm.

Limits in the tests are placeholders. Real ones come from the rig.

## Time allowance (500 ms, 18 §5.3)

| Step | Allowance | Status |
|---|---|---|
| Detect radio loss | 100 ms | Set in software; measure receiver output |
| Control step | 10 ms, 30 ms worst | Set in software |
| Valve closes | 100 ms | **Unknown**, no valve selected |
| Trapped fuel burns off | 270 ms | **Unknown**, measure on the rig |

## Whole-aircraft abort

| Phase | Pilot abort | Radio loss |
|---|---|---|
| Ground roll | Engine off, brakes, drogue under 60 m/s | Same, automatically |
| Climb and approach | Afterburner off, idle, glide or return | Afterburner off, wings level |
| Dash | Afterburner off, idle, slow while level | Same |
| Landing | Go around only before touchdown | Continue wings level |

The JetCat controller goes to idle after 0.1 s without signal and shuts down
after a further timer, 2 s by default. An in-flight dropout longer than that
means a landing without power, so the test area must allow one from any point.
The autopilot's level-hold behaviour is not designed yet.

## Links and channels

- 18 §5.3 asks for 4 km of verified range. The review work (doc 39) estimates
  the level run alone at 6–13 km. Replace it with: control, abort and video links
  shown to work at **1.5 times the longest distance in the flight plan**, with
  the airframe at its worst antenna angle. The 1.5 factor is our choice.
- Keep the dash centred on the pilot, which halves the longest distance.
- Doc 41 places three tail servos, one of them for the rudder. It needs a channel.

## Tests needed to close

Port to the board; stop the processor, cut its clock and drop its supply while
measuring valve current; remove the receiver and each pack; time the full chain
with fuel flowing cold, then hot. No fuel test until the cold tests pass.
