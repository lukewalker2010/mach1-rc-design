# 48. Tail heat shielding and heat-growth joints (R08 / R05)

**2026-12-27 · ESTIMATE, not test data. PROPOSED; no controlled value is changed. R05 and R08 stay open.**
Tool: `tools/tail_heat.py`. CAD: `proposals/propulsion/ab_candidate/`. Burner: 46 (PR 5). Airframe: 41 (PR 4).

![Section with insulation and sliding joint](proposals/propulsion/ab_candidate/abc_section.png)

## 1. Result

**A 3 mm microporous wrap fits all the way to the throat ring, and the tail then survives a normal
sortie without extra cooling after landing.** It replaces the 4 mm blanket that stopped at station 2430 and left bare
shell near 1200 K beside the pivots. It weighs 0.33 kg with its foil.

The hottest moment for the airframe is not the burn. It is **one to four minutes after shutdown**, when the
stored heat comes out and no air is moving.

**A ground burn must have a blower.** Without one the skin reaches about 570 K and the pivots about 540 K.

## 2. Temperatures

Peak over a sortie with 20 s of burner and a go-around, then shutdown on a 30 °C day with no wind. In kelvin.

| Station | Shell | Outside of wrap | Skin, open | Skin, covered by a housing or shoe | Same, worst insulation |
|---|---:|---:|---:|---:|---:|
| 1800, burner | 1217 | 671 | 381 | | 403 |
| 2300, start of cone | 1215 | 582 | 387 | | 413 |
| 2414, tail pivots | 1228 | 580 | 386 | 433 | 466 |
| 2550, drogue bay and tail shoe | 1225 | 549 | 403 | 450 | 474 |

In flight alone the covered skin stays below about 350 K. "Worst insulation" is conductivity 1.5 times the data sheet and
a dull foil. For comparison, the design in 46 gives 1085–1132 K on the bare tail shell and 458–465 K on the open skin.

| Other cases, skin at 2414 / 2550 | K |
|---|---|
| Stopped dead straight after the burn, no air | 533 / 557 |
| Ground burn of 20 s, no blower | 543 / 571 |
| Ground burn of 5 s, no blower | 499 / 526 |
| Ground burn with a 33 g/s blower, kept on 3 minutes after | 425 / 435 |
| Same, kept on 6 minutes after | 373 / 380 |

## 3. What each part needs

| Part | Limit | Peak | What to do |
|---|---|---|---|
| Titanium skin | 672 K (750 °F) | 403–474 K; 571 K without blower | Nothing more |
| **Carbon skin or tail near heat** | 394 K (121 °C) for an 8552-class epoxy | above it at the pivots | **Keep epoxy at least 30 mm outboard along the spindle**, with a titanium root rib. At a 466 K hub the spindle needs 26 mm to cool to 394 K |
| Pivot bearings | 436 K (163 °C) for PTFE-lined AS81820 | 326–350 K in flight, 433–466 K in soak | Lined bearings suit the 1.5 kN flight load. The soak just exceeds the rating, so replace or inspect them after every burn until measured. Graphite bushes stand 673 K, but no load rating was found |
| 17-4PH spindle | 589 K (316 °C) | 466 K | Material temperature is fine; strength is 41's check |
| Control rods | 672 K | 360 K in flight, 452 K in soak | 0.4 mm more growth than the skin in flight, or **1.0° of tail**, both sides alike. It builds up over the burn, so trim absorbs it. No shield needed |
| Drogue canopy and riser | about 422 K (149 °C) long term for Kevlar; nylon 6,6 melts at 527 K | 351 K in flight, 450–474 K in soak | Fine in flight. **Take the canopy out within one minute of shutdown, or start the blower.** Do not leave a packed canopy in a hot tail |
| Tail shoe | 589 K for 17-4PH | 450–474 K plus sliding heat | Put it on stand-offs. If it takes 5 kJ of friction in 0.1 kg it warms by about 100 K more |
| **Carbon skin beside the engine** | 394 K | depends on the engine case, not known | See below |

**Beside the engine.** JetCat gives no case temperature. In flight a carbon skin stays cool enough beside a case at up to about 750 K bare,
or 800 K with one bright foil in the 5.5 mm gap. After shutdown without airflow the limits fall to about 470 K bare and
590 K with the foil. **Run titanium skin forward to about station 1400** instead of 1625, which adds about 0.1 kg, and fit the foil.
Let the engine finish its automatic cool-down. Owners report that the JetCat controller spins the starter until the exhaust
is near 90 °C ([forum post](https://www.rcuniverse.com/forum/jetcat-turbine-direct-support-151/1123324-cool-down-timer.html));
confirm that with JetCat. That air also passes through the burner, and is not credited here.

## 4. The shield

| Item | Choice | Basis |
|---|---|---|
| Wrap | 3 mm slatted microporous, 240 kg/m³, rated 1000 °C (1273 K) | [Microtherm Slatted](https://media.promat.com/pi505952/original/14771687/microtherm-slatted_tds_en.pdf): 0.025 W/mK at 200 °C to 0.044 at 800 °C; 3 mm is its thinnest |
| Outer foil | 0.05 mm Inconel 625, bright | Holds the slats against the airflow; emissivity 0.30 assumed |
| Ends and joints | Overlapped, laced with 625 wire so the wrap can open as the shell grows | Not designed in detail |
| Throat ring, last 36 mm | No wrap | The titanium there stood a fully bare tail at 465 K |
| Ventilation | 33 g/s at Mach 1.05, falling with speed | Same as 17. Halving it raises the pivots by about 6 K |

The wrap leaves 2.6 mm of air gap at the drogue bay. At the pivots, with the burner hot, grown and shifted 12 mm aft,
**the gap to the sunk boss is only 1.5 mm.** That is acceptable only if the boss tolerance is held to about 0.5 mm.

Microporous board is weak and hates water and vibration. Check it after every run and keep it dry.

### Burn-through loop

The flame-loss trip cannot see a hole in the burner, because the flame may stay lit. A thin wire that melts gives a separate signal.

| Item | Choice | Basis |
|---|---|---|
| Wire | 0.5 mm bare 1350 aluminium, about 7.8 m, 1.1 ohm cold | [Melts at 650–660 °C](https://www.makeitfrom.com/material-properties/1350-O-Aluminum), or 923–933 K |
| Backing | 10 mm woven silica tape, about 0.7 mm thick, between wire and foil | Similar [silica sleeve](https://www.cableorganizer.com/cdn/shop/files/SLN-Flexo_Silica.pdf) is rated 982 °C. Do not put the wire inside a sleeve: molten metal held in a tube could keep the circuit closed |
| Route | On the foil. Spiral at 40 mm pitch from station 1750 to 2370, two straight runs past the pivots at 180° and 315°, spiral from 2450 to 2540, then straight back at 315° | Clears the pivots and rods at 0° and ±90°, and the links at 35°, 125° and 205°. The 2.6 mm gap at 2540 takes 1.2 mm of wire and tape |
| Slack | One shallow wave in each turn; support it every 40 mm with no tension | The wrap opens as the shell grows, and hot aluminium has almost no strength |
| Ends | Crimped to nickel leads at the front, at about 1750 | Keeps the plug in cool air |

**It should not trip in normal use.** The foil peaks at 672 K in a normal sortie and 754 K with 1.5 times the insulation conductivity.
A ground burn or dead stop without the blower takes it to 830–900 K, close to melting. A loop found open after that means the wrap overheated:
inspect before the next burn.

**It limits damage; it does not save the skin directly under a jet.** With an assumed jet coefficient of 2000 W/m²K:

| Gas in the jet | Wire melts through | Titanium skin passes 672 K |
|---|---:|---:|
| 1700 K, liner and shell both holed | 0.13 s | 0.15 s |
| 1118 K, shell holed only | 0.49 s | 0.29 s |

Fuel shut-off time comes on top. A hole can also sit up to 20 mm from the nearest wire, or beside a pivot where there is no spiral.
So inspect the liner and shell before every burn as well. Vibration may break the wire and end a burn for no reason; that failure is safe but costs an attempt.

## 5. Joints that let the hot parts grow

| Movement when lit | mm |
|---|---:|
| Shell exit moves aft, from the engine flange | 15 |
| Liner outgrows shell just after light-up | 5.7 |
| Liner shrinks faster than shell when the flame goes out | 1.7 |
| Liner radius grows, at the throat | about 0.8 |

The liner and shell expansion comes from the 625 table, up to 17.3 × 10⁻⁶ per K at 982 °C.

1. **Liner to throat ring: a sliding socket.** The ring now has a 16 mm parallel socket. The liner sits 5 mm inside when cold, so it
   can move 11 mm aft and 5 mm forward. That is 1.9 and 3.0 times the calculated movement. The 1.0 mm radial gap closes to about 0.5–0.6 mm hot and doubles
   as the cooling-gas exit, so the 24 slots in 46 are gone. The tailpipe wall stays near 1320 K (1340 K if the gap closes to 0.4 mm).
2. **Front of the liner: the only fixed point**, six tabs in the shell joint, as before.
3. **Shell to airframe: three tangential links** at station 2280, 36 mm between pins, 2.2 mm rod in 625.
   They hold the burner sideways and let it grow aft and outwards. Set them leaning
   5 mm aft when cold; the shell pin then passes the mid-point, and the links turn the burner by less than half a degree. They keep the 2.5 kg unit from hanging
   on the engine flange.
4. **Exit.** The unit is made 960 mm long, 15 mm short of the envelope, so the hot exit lines up with the body at 2600.
5. **Titanium to carbon skin joint**: slotted holes along the body. The ring-wise mismatch is under 0.1 mm.

Links go at 35°, 125° and 205° from the top, clear of the control rods at 0° and ±90°. **The airframe must provide a frame at
2280 with three lugs at about 73 mm radius.** The space there is about 74 mm, so the lugs must be recessed into the frame.

## 6. Mass

| | kg |
|---|---:|
| Burner metal, from CAD | 2.13 |
| Wrap and foil, from CAD volume | 0.33 |
| Links | 0.01 |
| Burn-through loop with tape | 0.06 |
| Igniter, fasteners, lacing (allowance) | 0.15 |
| Pump, valves and lines, forward (allowance) | 0.60 |
| **Installed** | **about 3.3** (46 said 3.1) |
| Titanium skin forward to 1400, engine foil, link frame (airframe allowance) | about 0.3 |

## 7. Limits

- One-dimensional through the wall, 40 mm cells, tube-flow coefficients good to perhaps ±30%. Seams, lugs, the igniter boss and the pivots are
  local hot spots that it does not see. The links conduct heat into the frame.
- Ventilation air is assumed to spread evenly. The rods, hubs and links will disturb it.
- Soak uses still air and no loss through the open tailpipe, which is on the safe side.
- Skin emissivity 0.4 rests on [NIST tests of Ti-6Al-4V](https://nvlpubs.nist.gov/nistpubs/jres/081/2/V81.N02.A02.pdf) at 1700–1900 K, not at these temperatures.
- A burn-through would put flame on titanium. The loop in section 4 limits that but does not prevent it.

## 8. Tests, in order

1. Heat one wrapped 300 mm length of shell to 1200 K with a burner. Measure the foil face, then the soak, with and without airflow.
2. Paint temperature-indicating lacquer on skin, pivots, rods and shoe for the first stand burns. Add thermocouples at 1580, 1800, 2414 and 2550.
3. Scribe the liner and ring, run, and measure the slide marks against 5.7 and 1.7 mm.
4. Run the first burns with the blower on for 6 minutes after shutdown. Shorten that only on measured temperatures.

5. Hold a torch on a sample of foil, tape and wire. The circuit must open within 1 s and stay open. Then shake a spare loop on the running engine without the burner.

## Sources

Expansion and strength of 625: [High Temp Metals](https://hightempmetals.com/techdata/hitempInconel625data.php). Oxidised Inconel emissivity 0.69–0.82:
[NACA TN 4121](https://ntrs.nasa.gov/citations/19930084835). Bright 625, 0.13–0.23 spectral at 873 K: [2024 measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC11435899/).
Titanium: [Rolled Alloys](https://www.rolledalloys.ca/wp-content/uploads/6AL4V_Data-sheet.pdf). Epoxy: [HexPly 8552](https://energy.ornl.gov/CFCrush/materials/uou/8552_eu.pdf).
Kevlar and nylon: [DuPont guide](https://www.r-g.de/wiki/images/e/ec/Td_en_Kevlar_guide.pdf). 17-4PH: [Cleveland-Cliffs](https://d1io3yog0oux5.cloudfront.net/_7ce3a04c09e74bf31ff5f89fc888db25/clevelandcliffs/db/1190/10503/file/CLF_ProductData_17-4-PHSS_052021.pdf).
Lined bearings: [AS81820](https://saemobilus.sae.org/content/as81820). Graphite: [Graphalloy](https://www.graphalloy.com/html/graphalloy_for_high_temperatures.html).
