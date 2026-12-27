"""Keep doc 49's drag total consistent with the simulation results it quotes."""
import csv
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "proposals/cfd"
spec = importlib.util.spec_from_file_location("cfd_drag_total", HERE / "drag_total.py")
dt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dt)


class CfdDragTests(unittest.TestCase):
    def setUp(self):
        with open(HERE / "results.csv") as f:
            self.rows = {r["run"]: r for r in csv.DictReader(f)}

    def test_parts_add_up(self):
        for name, r in self.rows.items():
            with self.subTest(run=name):
                parts = sum(float(r[k]) for k in ("body", "lip", "additive", "wing", "stab", "fin"))
                self.assertAlmostEqual(parts, float(r["pressure_total_excl_base"]), delta=0.5)

    def test_aircraft_runs_converged(self):
        for name, r in self.rows.items():
            if name.startswith("air_") and float(r["mach"]) >= 1.0:  # Mach 0.95 is still settling, see 49
                with self.subTest(run=name):
                    self.assertLess(float(r["residual"]), -6.5)

    def test_replaced_terms_restore_doc47_totals(self):
        for mach, expect in ((0.95, 308), (1.0, 436), (1.05, 585.5), (1.1, 633)):
            self.assertAlmostEqual(dt.total(mach, dt.DOC47[mach]["replaced"]), expect, delta=1)

    def test_quoted_total(self):
        text = (HERE.parents[1] / "49_transonic_simulation.md").read_text()
        total = dt.total(1.05, dt.pressure_at(1.05, dt.simulated()))
        self.assertIn(f"**{total:.0f} N**", text)


if __name__ == "__main__":
    unittest.main()
