# 54. Systems parts changes, open questions and tests

**2026-12-27 · Proposed changes to 22. Not a purchase release.**
Prices are list prices seen on the linked pages, before tax and shipping.

## Parts

| 22 line | Change | Price | Status |
|---|---|---|---|
| P1 engine | $4,500 looks far too low. The repo's own link report lists the smaller P350 at $7,399 | **Get a quote** | Order variant with 10–35 V input |
| S11 main battery | One 6S 1800 mAh pack plus two 2S packs of at least 1500 mAh | Quote | Doc 50 |
| S20 12 V converter | [Pololu D42V110F12](https://www.pololu.com/product/5677/specs) | $69.95 | Candidate; was a $20 allowance |
| S5 pitot probe | Boom at least 1.7 body diameters long (330 mm on the 193 mm body of doc 41) with static ports, plus calibration | Quote | Doc 52; the $25 probe cannot do this |
| S6 pressure sensors | TE 50 psi differential plus an absolute sensor such as [Honeywell HSCDAND015PASA3](https://www.digikey.com/en/products/detail/honeywell-sensing-and-productivity-solutions/HSCDAND015PASA3/3934658) | HSC $47.09 each at 100 off | Not stocked, 12-week lead time |
| AB29 thermocouple amps | MAX31856, not MAX6675 | Quote | Doc 53 |
| New: burn-through loop | 0.5 mm bare 1350 aluminium wire, about 7.8 m, on silica tape | Quote | Docs 48, 53; torch test first |
| New: ground blower | At least 33 g/s into the ventilation inlet | Quote | Docs 48, 53; needed for every ground burn |
| L3–L9 dolly parts | Hold | — | Conflicts with rule 3.1 |
| L15 weak link and jettison | Remove jettison | — | Conflicts with rule 3.1 |
| New: wheels, if needed | Electron ER-40 set with brakes | $860 | Fallback, doc 51; rated to 17 kg, below the candidate, which is over 22 kg with wheels |
| New: front skid | Swing arm, friction hinge, two latches, about 0.8 kg | Quote | Doc 55; plate facing needs a supplier |
| AB10 fuel pump | Still no maker's page found for "Speck ZY-4S-12V" | — | Propulsion work owns the choice |

The $9,662 total in 22 is not a budget until the engine quote arrives.

## Questions for Boom (prize@boomsupersonic.com)

> 1. May the airplane take off from a wheeled cradle that never leaves the
>    ground, carries no power, and that the airplane lifts out of under its own
>    thrust and control? Does its mass count towards the 25 kg limit?
> 2. May a drag parachute that stays attached be used after touchdown?
> 3. Are replacing worn belly-skid strips and swapping charged batteries allowed
>    between flights as minor repairs?
> 4. Could you send the Measurement and Verification Protocol? We need the static
>    pressure correction, altitude and uncertainty methods it accepts.

## Order of physical tests

1. Bench: 6S engine start current; 12 V rail; loss of each battery.
2. Bench: abort chain with the processor stopped and the receiver removed.
3. Bench: pressure sensors over temperature; two loggers on one time base.
4. Ground: front skid drop test (doc 55); skid drag and wear; drogue tow test; cradle runs with a dummy mass.
5. Flight, slow: stall speed and landing distance.
6. Flight, transonic: boom calibration before any Mach 1 claim.
