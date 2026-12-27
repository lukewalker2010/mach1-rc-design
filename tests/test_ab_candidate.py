import csv
import math
import unittest
from pathlib import Path

from tools import ab_candidate as ab
from tools.flight_performance import Engine

HERE = Path(__file__).resolve().parents[1] / "proposals/propulsion/ab_candidate"


class Candidate(unittest.TestCase):
    def setUp(self):
        self.e, self.g = Engine(), ab.G

    def test_agreed_envelope(self):
        self.assertEqual(self.g.total_len, 960)
        self.assertLessEqual(self.g.envelope, 130)
        self.assertEqual(self.g.neck_z + 1625, 2430)
        self.assertLessEqual(round(self.g.exit_od, 3), 94)
        self.assertTrue(.27 <= self.g.blockage <= .33)

    def test_fixed_throat_reproduces_normal_match(self):
        w = self.e.wet(1.05, 3048, 1700, .110)
        r = ab.match(self.e, 1.05, 3048, 1700, throat_d=1e3 * w["d8"])
        self.assertAlmostEqual(r["net"], w["net"], delta=2)
        self.assertAlmostEqual(r["T4_ratio"], 1, delta=.005)

    def test_open_throat_unloads_and_overfuel_loads_the_engine(self):
        self.assertLess(ab.match(self.e, .6, 3048, None)["T4_ratio"], .9)
        self.assertGreater(ab.match(self.e, 1.05, 3048, 1800)["T4_ratio"], 1.01)

    def test_flow_cap(self):
        self.assertLessEqual(ab.match(self.e, .6, 3048, None, flow_limit=1.0)["flow_ratio"], 1.0001)

    def test_early_light_accelerates_late_light_stalls(self):
        from dataclasses import replace
        from tools.flight_performance import configs
        af = replace(configs()[3].af, mass=20.0)
        self.assertTrue(ab.light_up_run(self.e, af, light=.6)["ok"])
        self.assertFalse(ab.light_up_run(self.e, af, light=.85)["ok"])

    def test_injection_and_cooling_round_trip(self):
        i = ab.injection(.025)
        self.assertAlmostEqual(ab.injection(.025, dp_bar=i["dp_needed_bar"])["capacity"], .025)
        n, per = ab.cooling_holes(.08)
        self.assertAlmostEqual(n * per, .08)
        self.assertGreater(ab.liner_buckling_margin(), 2)

    def test_liner_temperature_is_bracketed(self):
        c = ab.liner(1700, 1118, 1.05, .085, .45)
        self.assertTrue(1118 < c["shell"] < c["liner"] < 1700)

    def test_tailpipe_needs_its_film(self):
        self.assertLess(ab.tailpipe()["wall"], 1450)
        self.assertGreater(ab.tailpipe(eta_film=0)["wall"], ab.tailpipe()["wall"] + 80)
        self.assertLess(ab.tailpipe()["loss"], .02)

    def test_committed_cad_and_hole_table(self):
        for part in ("diffuser", "spray_ring", "gutter", "liner", "shell", "throat_ring_88", "insulation", "links", "assembly"):
            self.assertTrue((HERE / f"abc_{part}.step").exists(), part)
        rows = list(csv.DictReader((HERE / "abc_cooling_holes.csv").open()))
        self.assertEqual(sum(int(r["holes"]) for r in rows), (self.g.cool_rows + self.g.pipe_rows) * self.g.cool_per_row)
        self.assertLess(max(float(r["z_mm"]) for r in rows), self.g.total_len - self.g.ring_len)

    def test_step_solids_when_ocp_available(self):
        from tools import step_validate as sv
        ocp = sv._ocp()
        if ocp is None:
            self.skipTest("OCP not installed")
        for part, z0, z1 in (("diffuser", 0, 125), ("spray_ring", 15.5, 20.5), ("gutter", 94, 122),
                             ("liner", 126, 929), ("shell", 125, 924), ("throat_ring_88", 916, 960), ("insulation", 128, 914)):
            r = sv.inspect(HERE / f"abc_{part}.step", ocp)
            self.assertEqual((r["solids"], r["zero_volume"]), (1, 0), part)
            self.assertTrue(math.isclose(r["zmin"], z0, abs_tol=.75) and math.isclose(r["zmax"], z1, abs_tol=.75), part)


if __name__ == "__main__":
    unittest.main()
