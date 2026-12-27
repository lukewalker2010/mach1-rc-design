import math
import unittest

from tools import area_rule as ar, flight_performance as fp, integrated_performance as ip


class IntegratedPerformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e, cls.lay, cls.d = fp.Engine(), ip.load(), fp.DragParams()

    def test_table_interpolation(self):
        f = ip.smooth_table([2 * x + 1 for x in (0, .1, .2, .25)], .1, .25)
        for x in (0, .04, .17, .23, .25):
            self.assertAlmostEqual(f(x), 2 * x + 1)

    def test_snapshot_clears_the_engine(self):
        self.assertAlmostEqual(self.lay.af.length, 2.60)
        self.assertGreater(min(self.lay.af.law(1.246 + .419 * i / 20) for i in range(21)), .0915)

    def test_blend_limits(self):
        none, full = (ip.drag(1.05, 3048, self.lay, self.d, 1.05, cancel=c) for c in (0, 1))
        self.assertAlmostEqual(none["cancellation"], 0)
        for D in (none, full):
            self.assertAlmostEqual(sum(v for k, v in D.items() if k not in ("q", "total")), D["total"])
        wave = sum(full[k] for k in ("body_wave", "wing_wave", "tail_wave", "interference", "fairing_wave", "cancellation"))
        area = ar.sears_haack(self.lay.af.length, self.lay.af.radius) * (self.lay.together + ip.LIP)
        self.assertTrue(math.isclose(wave, full["q"] * area, rel_tol=.01))

    def test_spare_thrust_depends_on_the_cancellation(self):
        x = [ip.excess(self.e, self.lay, self.d, 1.05, cancel=c)[0] for c in (0, .6, 1)]
        self.assertTrue(x[0] < 0 < x[1] < x[2])

    def test_larger_wing_costs_margin_and_longer_closure_helps(self):
        x = {k: ip.excess(self.e, ip.load(k), self.d, 1.05)[0] for k in ("search_base", "wing_018", "closure_300")}
        self.assertTrue(x["wing_018"] < x["search_base"] < x["closure_300"])

    def test_lit_state_fits_the_throat_and_temperature(self):
        t = ip.limited_lit(self.e, 1.05, 3048., 1700.)
        self.assertLessEqual(t["T7"], 1700)
        self.assertGreater(t["net"], 550)

    def test_small_throat_limits_burner_temperature(self):
        self.assertTrue(ip.limited_lit(self.e, 1.05, 3048., 1800., throat=.088)["limited"])
        self.assertFalse(ip.limited_lit(self.e, 1.05, 3048., 1800., throat=.090)["limited"])

    def test_fill_does_not_cover_a_go_around(self):
        r = ip.sortie(self.e, self.lay)
        self.assertTrue(all(q.get("ok", True) for q in r))
        self.assertTrue(r[-2]["total"] < 3.5 * ip.RHO_FUEL < r[-1]["total"])
        self.assertGreater(next(q for q in r if "distance" in q)["distance"], 100)


if __name__ == "__main__":
    unittest.main()
