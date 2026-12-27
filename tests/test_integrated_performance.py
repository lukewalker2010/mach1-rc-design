import math
import unittest

from tools import area_rule as ar, flight_performance as fp, integrated_performance as ip


class IntegratedPerformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e, cls.af, cls.d = fp.Engine(), ip.airframe(), fp.DragParams()

    def test_body_law_passes_through_the_table(self):
        self.assertAlmostEqual(ip.LENGTH, 2.60, places=2)
        self.assertAlmostEqual(ip.R_MAX, .0976, places=3)
        self.assertGreater(min(ip.LAW(1.246 + .419 * i / 20) for i in range(21)), .089)

    def test_tail_section_volume(self):
        """Integral of the section area equals 2/3 tc c^2 over the panels."""
        n, h = 4000, .5 / 4000
        vol = sum(ip.tail_section_area(2.2 + (i + .5) * h) for i in range(n)) * h
        exact = sum(k * 2 / 3 * .05 * s * (a * a + a * b + b * b) / 3
                    for k, s, a, b in ((2, .17, .15, .075), (1, .19, .17, .09)))
        self.assertTrue(math.isclose(vol, exact, rel_tol=.01))

    def test_layout_bumps_cancel_the_wing_and_tail(self):
        self.assertLess(ip.TOGETHER, ip.SHAPE)

    def test_blend_limits(self):
        base = fp.drag(1.05, 3048, self.af, self.d, 1.05)
        none = ip.drag(1.05, 3048, self.af, self.d, 1.05, cancel=0)
        full = ip.drag(1.05, 3048, self.af, self.d, 1.05, cancel=1)
        self.assertAlmostEqual(none["total"], base["total"])
        wave = sum(full[k] for k in ("body_wave", "wing_wave", "tail_wave", "interference", "cancellation"))
        area = ar.sears_haack(ip.LENGTH, ip.R_MAX) * (ip.TOGETHER + ip.LIP)
        self.assertTrue(math.isclose(wave, full["q"] * area, rel_tol=.01))

    def test_closure_depends_on_the_cancellation(self):
        x = [ip.excess(self.e, self.af, self.d, 1.05, cancel=c)[0] for c in (0, .6, 1)]
        self.assertLess(x[0], 20)
        self.assertGreater(x[2] - x[0], 100)
        self.assertTrue(x[0] < x[1] < x[2])

    def test_lit_state_fits_the_throat_and_temperature(self):
        t = ip.limited_lit(self.e, 1.05, 3048., 1700.)
        self.assertLessEqual(t["T7"], 1700)
        self.assertGreater(t["net"], 550)

    def test_sortie_fits_the_tank(self):
        r = ip.sortie(self.e, self.af)
        self.assertTrue(all(q.get("ok", True) for q in r))
        self.assertLess(r[-1]["total"], 3.5 * ip.RHO_FUEL)
        self.assertGreater(next(q for q in r if "distance" in q)["distance"], 100)


if __name__ == "__main__":
    unittest.main()
