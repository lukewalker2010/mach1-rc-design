# 50. Power architecture (R10 candidate)

**2026-12-27 · Candidate, not qualified. R10 stays open.**
Reproduce: `python3 tools/power_architecture.py`

## Decision

Replace the single 2S pack and 12 V boost converter with two separate domains.

```text
Propulsion pack, 6S LiPo
  ├── engine power lead (direct, through the arming plug)
  └── fuse ── 12 V step-down regulator ── abort switch 1 ── abort switch 2 ── AB fuel valve
                                      └── same two switches ── AB pump driver
Flight pack A, 2S ──┐
                    ├── reviewed redundant feed ── receiver, servos, autopilot, telemetry
Flight pack B, 2S ──┘
Ignition pack, 2S ── ignition unit (unchanged)
```

A flat or shorted propulsion pack then cannot take down flight control.

## Why 6S

The [P550-PRO datasheet](https://www.jetcat.de/jetcat/anleitungen/P550-PRO-Datasheet.pdf)
gives 10–35 V. Cell range used: 3.3–4.2 V.

| Pack | Voltage | Engine 10–35 V | [Pololu D36V50F12](https://www.pololu.com/product/4095), 13.3–50 V in |
|---|---|---|---|
| 2S | 6.6–8.4 | no | no |
| 3S | 9.9–12.6 | marginal, below 10 V at cutoff | no |
| 4S | 13.2–16.8 | yes | marginal at cutoff |
| **6S** | **19.8–25.2** | **yes** | **yes** |

Both regulators below are true step-down parts, and the maker marks both
"rationed", so check stock.

| Regulator | Typical maximum | Price |
|---|---|---|
| [D36V50F12](https://www.pololu.com/product/4095) | 4.5 A at 36 V in | $44.95 |
| [**D42V110F12**](https://www.pololu.com/product/5677/specs) | 9 A at 42 V in, 15 g | $69.95 |

The propulsion work asks for about 10 A at 12 V until a pump is qualified, so
the larger part is the candidate. It is still 1 A short of that reservation,
and its limit at 6S voltage must be read from the maker's graph and tested hot.
If the pump needs more, choose one that runs directly from 6S. The propulsion
work now expects a pump other than the ZY-4S; none is selected.

## Servo supply

Doc 41 uses three KST X20-7512 tail servos. The
[maker's sheet](https://cdn.shopify.com/s/files/1/0570/1766/3541/files/X20-7512_Technical_Specifcation.pdf)
gives a stall current of 10.8 A at 7.4 V and 12.3 A at 8.4 V, so all three
stalled draw **37 A**. Each flight pack and its feed must carry that alone:
at 1.5 Ah, a genuine 25C or better. Feed the servos from a fused power bus, never
through the receiver's connectors. Test that one jammed servo does not drop the
receiver's voltage.

## Constraints from the JetCat PRO manual

[Manual, dealer copy](https://chiefaircraft.com/pub/media/descriptions/pdf/JCPRO-Manual.pdf):

- Peak start-up power is 300 W: 15.2 A at 19.8 V.
- No switch may sit between battery and engine, and there is no reverse-polarity
  protection. Use a keyed connector as the arming plug. Ask JetCat whether a
  fuse in this lead is allowed.
- 10–35 V applies to newer PRO engines. Older GL/GH versions need 3S, so confirm
  the exact variant before buying a pack.

## Capacity

| Item | Value | Basis |
|---|---|---|
| Propulsion energy per flight | 29.0 Wh | 2 starts, 7 min running at an **assumed** 150 W, 40 s of 12 V at 10 A |
| Minimum 6S capacity | 1.63 Ah | 80% usable |
| Candidate | 1.8 Ah | [Gens Ace 6S 1800](https://www.gensace.de/gens-ace-1800mah-22-2v-45c-6s1p-lipo-battery-pack-2444.html), 108×34×42 mm; page gives both 270 g and 321 g |
| Each 2S flight pack | 1.16 Ah minimum, 1.5 Ah candidate | 20 min alone; **assumes** 0.5 A average for each of three tail servos |

Rule 3.6 allows recharging between flights. Swapping packs is not explicitly
mentioned, so ask Boom or carry two charged packs only as a backup.

No published P550 running power was found. Measure it on the bench; the 1.8 Ah
size depends on it. Margin over the calculated minimum is only 10%.

## Fit

The airframe candidate offers 690–810 mm, 38 mm deep above the duct. The 6S pack
fits only on its side (108 long, 42 wide, 34 mm tall), with 4 mm to spare before
padding and curvature. The autopilot on its standard carrier has not been checked.

## Tests needed to close

1. Engine start and full run on 6S, logging voltage and current.
2. 12 V rail under pump start, stall and valve switching, at 19.8 V and hot.
3. Disconnect each flight pack in turn, with servos loaded: no receiver reset.
4. Short the propulsion side: flight control unaffected.
5. Ignition running beside the receiver and pressure sensors.
