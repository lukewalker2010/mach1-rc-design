from pathlib import Path
import tempfile
import unittest

from tools import integrated_layout as il
from tools.design_checks import ROOT, CG_MAX_M, CG_MIN_M, evaluate, legacy_mass_rows, mass_rows, mass_state, point_inside, read_polylines, semispan_load


class DesignTests(unittest.TestCase):
    def test_mass_conservation_and_fuel_excursion(self):
        rows = legacy_mass_rows()
        full, empty = mass_state(rows), mass_state(rows, 0)
        self.assertAlmostEqual(full["mass_kg"], 13.6)
        self.assertAlmostEqual(full["moment_kg_m"], 13.2574)
        self.assertAlmostEqual(full["mass_kg"] - empty["mass_kg"], 1.62)
        self.assertAlmostEqual(full["moment_kg_m"] - empty["moment_kg_m"], 1.62 * 0.45)
        self.assertGreater(empty["cg_m"], 0.995)

    def test_baseline_table_matches_layout_model(self):
        """18 §3.4 is hand-entered; it must stay equal to the model behind it."""
        layout = il.cg_sweep(il.candidate())
        full, empty = mass_state(mass_rows()), mass_state(mass_rows(), 0)
        self.assertAlmostEqual(full["mass_kg"], layout["full_kg"], delta=0.005)
        self.assertAlmostEqual(empty["mass_kg"], layout["dry_kg"], delta=0.005)
        self.assertAlmostEqual(full["cg_m"], layout["full_cg"], delta=0.0005)
        self.assertAlmostEqual(empty["cg_m"], layout["empty_cg"], delta=0.0005)
        for state in (full, empty):
            self.assertTrue(CG_MIN_M <= state["cg_m"] <= CG_MAX_M)

    def test_interface_stations_match_layout_model(self):
        c = il.candidate()
        s = {k: round(1000 * v) for k, v in il.stations(c).items()}
        inventory = (ROOT / "INTERFACES.md").read_text(encoding="utf-8").split("## 2.", 1)[0]
        rows = {line.split("|")[1].strip(): line for line in inventory.splitlines() if line.startswith("| I-")}
        for ifc, a, b in (("I-01", s["engine_front"], s["engine_aft"]), ("I-03", s["ab_front"], s["exit"]),
                          ("I-04", s["box_front"], s["box_aft"]), ("I-05", s["box_front"], s["box_aft"]),
                          ("I-06", s["tank_front"], s["tank_aft"]),
                          ("I-10", *(round(1000 * il.SKID_BAY[k]) for k in ("x0", "x1"))),
                          ("I-11", *(round(1000 * x) for x in il.DROGUE["bay"]))):
            self.assertIn(f"{a}–{b} mm", rows[ifc], ifc)
        self.assertIn(f"Ø{round(1000 * c['lip_d'])} mm", rows["I-02"])
        self.assertIn(f"{round(1000 * c['stab_x'])} mm", rows["I-05"])

    def test_wing_equilibrium_reference_cases(self):
        # Uniform half-wing: centroid at b/4. Triangular: at b/6.
        for taper, centroid in [(1, 0.95 / 4), (0, 0.95 / 6)]:
            load = semispan_load(13.6, 6, taper=taper)
            self.assertAlmostEqual(2 * load["shear_n"], 6 * 13.6 * 9.81)
            self.assertAlmostEqual(load["moment_nm"], load["shear_n"] * centroid)

    def test_containment_boundary_and_outside(self):
        polygon = [(0, 0), (2, 0), (2, 2), (0, 2)]
        for point in [(1, 1), (0, 1), (2, 2)]:
            self.assertTrue(point_inside(point, polygon))
        self.assertFalse(point_inside((3, 1), polygon))

    def test_actual_artifacts_expose_known_blockers(self):
        checks = {c.id: c for c in evaluate()}
        for id in ("FUSE-CONTINUITY", "FUSE-MOULD-SIZE", "HOLE-wing_rib_R5", "HOLE-STA_TIP", "SPAR-FIT", "PITOT-M1.0"):
            self.assertFalse(checks[id].passed, id)
        for id in ("CG-FULL", "CG-EMPTY", "MTOW"):
            self.assertTrue(checks[id].passed, id)

    def test_truncated_dxf_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.dxf"
            path.write_text("0\nSECTION\n2\nENTITIES\n0\nLWPOLYLINE\n10\n")
            with self.assertRaises(ValueError):
                read_polylines(path)

    def test_empty_closed_dxf_is_not_a_valid_part(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.dxf"
            path.write_text("0\nSECTION\n2\nENTITIES\n0\nLWPOLYLINE\n90\n0\n70\n1\n0\nENDSEC\n0\nEOF\n")
            with self.assertRaises(ValueError):
                read_polylines(path)


if __name__ == "__main__":
    unittest.main()
