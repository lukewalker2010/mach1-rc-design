import math
import random
import unittest
from dataclasses import replace

from tools import ab_rematch, area_rule as ar, flight_performance as fp


class AreaRule(unittest.TestCase):
    def test_sears_haack_is_recovered(self):
        L, R = 2.6, .0925
        area = lambda x: math.pi * R * R * max(0, 4 * x / L * (1 - x / L)) ** 1.5
        self.assertAlmostEqual(ar.wave_drag_area(area, L) / ar.sears_haack(L, R), 1, delta=.01)

    def test_waist_costs_drag(self):
        law = ar.smoothstep_law(ar.KNOTS)
        flat = ar.smoothstep_law([k for k in ar.KNOTS if k[0] not in (1.05, 1.39)])
        self.assertGreater(ar.body_factor(law, 2.6, .0925), ar.body_factor(flat, 2.6, .0925) + .4)

    def test_config_shape_factors_match_the_integral(self):
        self.assertAlmostEqual(ar.body_factor(ar.smoothstep_law(ar.KNOTS), 2.6, .0925),
                               fp.Airframe().wave_shape, delta=.05)
        af = fp.configs()[1].af
        self.assertAlmostEqual(1.24 * ar.body_factor(af.law, af.length, af.radius), af.wave_shape, delta=.03)


class Gas(unittest.TestCase):
    def test_textbook_values(self):
        self.assertAlmostEqual(fp.rayleigh_tt_ratio(1, 1.4), 1)
        self.assertAlmostEqual(fp.rayleigh_tt_ratio(.5, 1.4), .6914, places=3)
        self.assertAlmostEqual(fp.rayleigh_pt_ratio(.5, 1.4), 1.1141, places=3)
        self.assertAlmostEqual(fp.shock_recovery(1.5), .9298, places=3)

    def test_heating_beyond_choke_is_rejected(self):
        self.assertIsNone(fp.heat_in_duct(.6, 1.9, 1.3))

    def test_additive_drag_vanishes_at_full_capture(self):
        _, _, rho, a = fp.atmos(3048)
        d = .08
        self.assertAlmostEqual(fp.additive_drag(1, 3048, .9999 * rho * a * math.pi / 4 * d * d, d)[0], 0, delta=1)


class Cycle(unittest.TestCase):
    def setUp(self):
        self.e = fp.Engine()

    def test_reproduces_catalogue_static_point(self):
        s = fp.Engine(c=fp.CycleParams(recovery=1)).dry(0, 0)
        self.assertAlmostEqual(s["net"], 550, delta=1)
        self.assertAlmostEqual(s["mair"], .93, delta=.003)
        self.assertAlmostEqual(s["fuel"], .022, delta=.0002)

    def test_mass_and_ram_bookkeeping(self):
        s = self.e.wet(1.05, 3048, 1700, .11)
        self.assertAlmostEqual(s["net"], s["gross"] - s["mair"] * s["V"])

    def test_documented_hardware_does_not_match(self):
        self.assertLess(self.e.capacity(1, 3048, .045)[0], .5)
        self.assertTrue(self.e.wet(1, 3048, 1800, .08)["thermally_limited"])
        self.assertFalse(self.e.wet(1, 3048, 1800, .11)["thermally_limited"])

    def test_open_nozzle_matches_dry_at_engine_area(self):
        d = self.e.dry(.9, 3048, ab_hardware=True)
        self.assertAlmostEqual(self.e.open_nozzle(.9, 3048, d["A8"])["net"], d["net"], delta=3)

    def test_fuel_cap_is_respected(self):
        e = fp.Engine(c=fp.CycleParams(fuel_cap=1.0))
        self.assertLessEqual(e.dry(1.05, 3048)["fuel"], e.fuel0 * 1.0001)


class DragModel(unittest.TestCase):
    def test_against_naca_l53c31_body(self):
        # Fineness-12 body alone: about .10 at M.99 and .167 at M1.05 (frontal),
        # inferred from the interference percentages stated in that memo.
        R, L = .125, 3.0
        af = replace(fp.Airframe(), length=L, radius=R, wave_shape=1.1,
                     law=ar.power_law(L, .001, R, .05, .5 * L, 1.8, 1.8))
        for M, expect in ((.99, .10), (1.05, .167)):
            d = fp.drag(M, 9000, af, fp.DragParams(cf_factor=1.05), 1.0)
            cd = (d["body_friction"] + d["body_wave"]) / (d["q"] * math.pi * R * R)
            self.assertAlmostEqual(cd, expect, delta=.02)

    def test_parts_sum(self):
        d = fp.drag(1.05, 3048)
        self.assertAlmostEqual(d["total"], sum(v for k, v in d.items() if k not in ("total", "q")))


class Programme(unittest.TestCase):
    def test_conclusions(self):
        c = {x.name: x for x in fp.configs()}
        dry = fp.monte_carlo(c["P550 dry, smooth body"], 300)
        wet = fp.monte_carlo(c["P550 reheat 1700 K, smooth body"], 300)
        self.assertLess(dry["p_close"], .1)
        self.assertGreater(wet["p_close"], .9)
        rows = fp.mission(c["P550 reheat 1700 K, smooth body"], fp.Engine())
        self.assertTrue(all(r["ok"] for r in rows))
        self.assertGreater(rows[-1]["total_kg"], 1.62)   # documented 2.0 L

    def test_sampling_is_reproducible_and_plausible(self):
        a, b = (fp.sample(random.Random(4), fp.P1000)[0] for _ in range(2))
        self.assertEqual(a.c, b.c)
        self.assertTrue(.68 <= a.eta_t <= .90)

    def test_burner_envelope_fits_smooth_body(self):
        af = fp.configs()[3].af
        self.assertGreaterEqual(af.law(af.length - .30), .0665)
        self.assertGreater(sum(m for _, m in ab_rematch.masses()), .83)


if __name__ == "__main__":
    unittest.main()
