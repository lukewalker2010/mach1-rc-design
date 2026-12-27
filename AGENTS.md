# AGENTS.md — Mach 1 RC: Master Instructions for AI Agents

This file is the **single source of truth for how AI tools work on this repository**. Every engineer's AI (code agents, CAD assistants, analysis models) MUST follow it. Update it when the team agrees on a new convention — do not fork it per-tool.

---

## 0. Ground rules

1. **Humans approve, AI proposes.** All writes go through PR/review. AI **may commit and push to `main` directly** — approved change to this rule, effective 2026-08-07 (team decision). For destructive/irreversible changes (history rewrite, secret removal, P0 interface edits) still pause and confirm first.
2. **The baseline is law.** `18_program_requirements.md` is the authoritative program spec (geometry, CG, thrust/drag contracts, mass table). If another doc contradicts it, the other doc is wrong — fix it, don't duplicate it.
3. **Never break an interface without a cross-team review.** Changing a mating dimension in `INTERFACES.md` is a P0 change.
4. **One coordinate system, everywhere.** Fuselage-station origin at the nose tip, +X aft, +Z up. All part CAD carries station/axis in its filename or header.
5. **Units: SI (m, kg, s, N, K), mm for CAD, deg for angles.** No mixed units. Temperature in K for analysis, °C only in lab/test write-ups.
6. **Numbers are owned, not invented.** Every published number must trace to a doc line or a committed analysis script. If you change an assumption, re-derive downstream numbers and say what changed.

---

## 1. Repository layout & naming

```
*.md                 design & analysis docs, numbered sequentially from 00
*_step.py            CadQuery STEP generators (authoritative CAD)
*.step               generated solids (regenerate via *_step.py, don't hand-edit)
*.scad               OpenSCAD reference models (secondary to STEP)
*_manufacturing/     per-subsystem build packages (moulds, layups, DXFs)
```

- CAD files: `<part>_step.py` → `<part>.step`. Regenerate with the pinned CadQuery env (see §5).
- Docs: `NN_topic.md`, monotonic numbering, never renumber.
- DXF/CSV: `wing_manufacturing/`, `stabilator_manufacturing/` — net-part geometry only, one entity type per file.

---

## 2. Geometry conventions (critical)

| Item | Value |
|---|---|
| Origin | fuselage nose tip, the intake lip plane = (0,0,0); +X aft, +Z up |
| Fuselage | 193 mm max OD, 2.60 m long (18 §3.1, body table in `proposals/geometry/integrated_layout/`) |
| Wing | b 0.95 m, S 0.14 m², λ 0.4, Λ_LE 30°, t/c 4% (18 §3.2) |
| Wing spar | stations 1.105–1.185 m, one piece, under the duct |
| Engine | stations 1.196–1.615 m, 419 mm long (18 §3.1) |
| Afterburner | stations 1.625–2.600 m (`tools/ab_candidate.py`; the root `ab_*` CAD is the old 80 mm unit) |
| Tail | stabilators mid-chord 2.430 m, dorsal fin 2.150 m |
| Target CG | 1.215 m ±20 mm (all fuel loads) |
| Start mass | 23.07 kg, limit 25 kg |
| Static margin | ≥ 12% MAC |

## 3. Propulsion facts (do not re-derive differently)

- Engine: JetCat P550-PRO. Air flow at M1.05/10 kft, installed = **1.05 kg/s** (47, 49). **NOT 0.69.**
- Net thrust at M1.05/10 kft = **650 N estimated**, burner at 1700 K, fixed 88 mm throat (46, 47). Unlit it is weak: 175 N at M0.60.
- Drag at M1.05 = **510 N by simulation** (455–589), 585 N by area rule (47, 49). Nothing is measured.
- Design contracts (18 §2.3): thrust ≥ 650 N, drag ≤ 590 N, both at M1.05; dash at 10–12 kft; hold M1.05 for 7 s.
- Burner fuel up to 34 g/s. No pump is selected: the Speck ZY-4S is too weak, and tapping the engine pump is impossible.

## 4. Quality gates (every AI contribution must pass)

1. **CAD change** → regenerate `.step`, then import-check with the pinned CadQuery env: part must load, bounding box must match design intent, assembly must have zero interferences (`python3 tools/step_validate.py` enforces solid count, zero-volume debris and Z extent; add pairwise `.intersect().Volume()` for interference where parts overlap).
2. **Doc change** → numbers must cite their source line or script; update `00_index.md` and any dependent docs.
3. **BOM change** → update cost, note single-source items, verify link not dead.
4. **Analysis change** → commit the script (`tools/` dir) that produced it, not just the number.

## 5. Environment

- CadQuery env (pinned): `python@3.12` + `cadquery==2.8.0`. Do NOT use system Python 3.14 (OCP not available).
- OpenSCAD: render `.scad` before relying on it; STEP files are authoritative for manufacture.
- DXF: generated from the corrected rib/mould equations in `18 §7` dispositions.

## 6. Status board (update after each session)

Reviewed 2026-09-16: see `25_readiness_review.md` for original R01–R16 and
`28_closure_tracker.md` / docs 29–37 for delegated implementation and review.
2026-11-08: AB CAD is now import-validated and the STEP gate runs in CI (36);
cooling schedule and CG fuel-station inputs updated. R02/R04 fit-first box-spar
candidate added (37). Subsystem statuses below are unchanged — no physical
evidence has been added.
2026-11-13: repository verification — 199 tests pass, CI green at `57e57b0`,
all relative document links resolve. Analysis regression tests are separate
from physical qualification. Requirements and controlled mating dimensions
above are unchanged; no release is implied.
2026-11-17: stabilator net-section candidate added (38); fit only, pending
clevis/laminate/flutter evidence.
2026-12-27: design reviewed against the published prize terms (39). Rules table in
18 §1 corrected; findings F1–F12 opened. No finding closed, no interface changed.

| Subsystem | Owner | Status | Next action |
|---|---|---|---|
| A. Airframe | E1 | 🟡 candidate geometry/load/CG tools reviewed | design frames, joints and mould data for the 41 layout; get JetCat mount drawing; material/flutter evidence open |
| B. Propulsion/AB | E2 | 🟡 matching/thermal/rig models reviewed | obtain nozzle/engine pressure map and qualified pump/rig; 32/35 |
| C. Systems/M&V | E3 | 🟡 offline bench/calibration/pair tools reviewed | bench-test 6S supply and abort chain, calibrate nose boom; 33/34, 50/52/53 |
| D. Launch/Recovery | E4 | 🟡 lift/braking/chute loads quantified | get Boom's ruling on a ground cradle; measure stall speed, skid and drogue loads; 51 |
| E. Manufacturing/QC | E5 | 🟡 record integrity checker implemented | generate reviewed matched CAD; obtain physical process/inspection evidence per 35 |

Legend: 🔴 needs work · 🟡 in progress · 🟢 complete/verified

2026-12-27: Luke approved the integrated layout (41) as the baseline. 18 and
INTERFACES now carry it. Docs 19–23, 29–31, 37 and 38 analyse the earlier 13.6 kg
aircraft. No finding is closed and nothing is released for manufacture.
