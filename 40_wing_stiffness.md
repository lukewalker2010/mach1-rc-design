# 40. Wing buckling and flutter stiffness (R02, R04, R14)

**2026-12-27 · PROPOSED screening. Not a strength or flutter clearance.**
Numbers: `python3 tools/wing_stiffness.py`.

## Result

The spar box in [37](37_box_spar_candidate.md) needs two changes before it is worth
building: **fill it with a stiff core, and use wing skins of at least 0.8 mm at ±45°
instead of 0.5 mm.** With thicker skins the caps no longer fit at 400 MPa, so the
design stress has to rise to about 500 MPa.

## The hollow box buckles

Doc 37's caps are 1 mm thick and unsupported across 74 mm at the centreline. As
flat plates they buckle at about 14 MPa, against 400 MPa applied. The strips at
all inboard stations fail the same way.

A bonded core fixes this if it is stiff enough. With assumed foam properties, 70 kg/m³ foam
wrinkles at about 350 MPa, which is short. A 110 kg/m³ foam reaches about 590 MPa.
Use the denser foam or a solid fill. Get core properties from the supplier.

## Skins are set by flutter

The screen is the semi-empirical criterion of Martin,
[NACA TN 4197](https://ntrs.nasa.gov/citations/19930085030), in its commonly reproduced form.
I could not read the equation clearly in the scanned original, so check it
against the paper. Its author calls it crude. The target is Mach 1.15 with 20% margin, or 1.38, at 3048 m.

| Surface | 0.5 mm skin | Skin needed at 3048 m |
|---|---|---|
| Wing | 1.18, **fails** | 0.77 mm |
| Stabilator, 0.038 m² | 3.6 | under 0.1 mm |
| Dorsal fin, 0.029 m² | 5.2 | under 0.1 mm |

At sea level the 0.8 mm wing meets the same 20% margin only up to about Mach 0.95.
That calls for a low-altitude speed limit. The tail result covers the panels only.
Hinge and servo free play, which often governs a moving tail, is not covered.

## Spar fit with 0.8 mm skins, 150 N·m at the centreline

| Cap stress | Cap width | Cap separation | Fits |
|---|---|---|---|
| 400 MPa | none converges | | No |
| 500 MPa | 65 mm | 4.6 mm | Yes |
| 600 MPa | 51 mm | 4.9 mm | Yes |

For scale, Hexcel's [8552 data sheet](https://hexcel.com/wp-content/uploads/2026/01/HexPly_8552_us_DataSheet.pdf)
lists 222 ksi (1531 MPa) mean compression strength for AS4 tape, dry, at room
temperature. 500 MPa is 33% of that. This is a mean for one material, not an allowable. The
project's T300 laminate needs its own tests.

## Loads at the new mass

At 22.4 kg the centreline moment is 90 N·m at 4g, 134 N·m at 6g and 201 N·m at 9g.
The 150 N·m ultimate in INTERFACES §3 still covers the 6g ultimate case. It no longer
covers "9g equivalent", so that wording should go.

## To close

Coupon tests of the real laminate and core; a static test for bending and twist;
a ground vibration test with servos installed; a flutter analysis matched to both.
