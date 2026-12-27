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
| Origin | fuselage nose tip = (0,0,0); +X aft, +Z up |
| Fuselage | 185 mm max OD, 2.60 m long (baseline per 18 §3.1) |
| Wing | b 0.95 m, S 0.14 m², λ 0.4, Λ_LE 30°, t/c 4% (18 §3.2) |
| Wing carry-through | stations 0.95–1.15 m |
| Engine mount ring | station 1.20 m (18 §3.1) |
| Afterburner | stations 1.39–1.80 m (z-stack in `ab_assembly_step.py`) |
| Stabilator | station 2.30–2.45 m |
| Target CG | 0.975 m ±20 mm (all fuel loads) |
| Static margin | ≥ 12% MAC |

## 3. Propulsion facts (do not re-derive differently)

- Engine: JetCat P550-PRO. ṁ at M1/10 kft = **1.10 kg/s** (corrected-flow model, 13 Method B). **NOT 0.69** (see 18 §2.1 — that value breaks the program).
- Net dry thrust @ M1/10 kft ≈ **257 N**; wet (AB, 1800 K) ≈ **465 N** (450–475 N band).
  **Disputed 2026-12-27:** both omit nozzle pressure thrust. Independent screen: about
  440 N dry; present AB bores cannot pass the engine flow. M1.05 drag is also about
  480–530 N, not 338 N, so dry flight does not close with the current shape. See 39 F1/F3 before using these.
- Design contracts: wet ≥ 450 N, hump drag ≤ 430 N, dash at 10–12 kft.
- AB fuel: dedicated Speck ZY-4S-12V pump (tapping the engine pump is impossible).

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
| A. Airframe | E1 | 🟡 candidate geometry/load/CG tools reviewed | resolve coupled packaging/mass decision in 29–31; material/trim/flutter evidence open |
| B. Propulsion/AB | E2 | 🟡 matching/thermal/rig models reviewed | obtain nozzle/engine pressure map and qualified pump/rig; 32/35 |
| C. Systems/M&V | E3 | 🟡 offline bench/calibration/pair tools reviewed | bench-test 6S supply and abort chain, calibrate nose boom; 33/34, 50/52/53 |
| D. Launch/Recovery | E4 | 🟡 lift/braking/chute loads quantified | get Boom's ruling on a ground cradle; measure stall speed, skid and drogue loads; 51 |
| E. Manufacturing/QC | E5 | 🟡 record integrity checker implemented | generate reviewed matched CAD; obtain physical process/inspection evidence per 35 |

Legend: 🔴 needs work · 🟡 in progress · 🟢 complete/verified

2026-12-27: integrated layout proposed (41) and wing stiffness screened (40).
The engine envelope in §2 (190 mm) is wrong: JetCat lists 419 mm. Controlled
values above are unchanged until Luke approves the interface list in 41.
