import math
import unittest

from tools import review_screen as rs


class ReviewScreenTests(unittest.TestCase):
    def test_static_point_reproduces_datasheet(self):
        p = rs.dry_thrust(0.0, 0.0, recovery=1.0)
        self.assertAlmostEqual(p["net"], 550, delta=1)
        self.assertAlmostEqual(p["air"], 0.93, places=3)

    def test_static_exhaust_speed_matches_catalogue(self):
        # 550 N over total flow should sit near the listed 2129 km/h (591 m/s).
        speed = 550 / (rs.M_SLS + rs.FUEL_SLS) / 0.98
        self.assertAlmostEqual(speed, 2129 / 3.6, delta=10)

    def test_pressure_thrust_is_not_negligible(self):
        p = rs.dry_thrust(1.0)
        self.assertGreater(p["pressure"], 150)
        self.assertGreater(p["net"], 350)
        self.assertLess(p["net"], 480)

    def test_same_nozzle_static_and_flight(self):
        static = rs.dry_thrust(0.0, 0.0, recovery=1.0)["throat_mm"]
        self.assertAlmostEqual(static, rs.dry_thrust(1.0)["throat_mm"], delta=1)

    def test_every_afterburner_bore_chokes_the_engine(self):
        p = rs.dry_thrust(1.0)
        for d, t in ((35, 1000), (40, 1000), (45, 1000), (55, 1800)):
            self.assertLess(rs.bore_capacity(d, t, p["p5"]), 0.6 * p["air"])

    def test_rayleigh_limit(self):
        p = rs.dry_thrust(1.0)
        self.assertLess(rs.thermal_choke(80, p)[1], 1800)
        self.assertGreater(rs.thermal_choke(110, p)[1], 1800)

    def test_pre_entry_drag_vanishes_at_full_flow(self):
        air = 1.0
        t, pa = rs.isa(3048)
        rho_v = pa / (rs.R * t) * math.sqrt(rs.GA * rs.R * t)
        d = 2000 * math.sqrt(air / rho_v / math.pi)
        self.assertAlmostEqual(rs.pre_entry_drag(d * 1.0005, air), 0, delta=1)
        self.assertGreater(rs.pre_entry_drag(105, 1.04), 200)

    def test_documented_fin_is_unstable(self):
        self.assertLess(rs.yaw_balance(0.0089), 0)
        self.assertGreater(rs.yaw_balance(0.045), 0)

    def test_wave_ratio_of_sears_haack_is_one(self):
        def radius(x):
            u = x / 2.6
            return 0.0925 * max(0.0, 4 * u * (1 - u)) ** 0.75
        self.assertAlmostEqual(rs.wave_ratio(radius), 1.0, places=2)

    def test_current_shape_does_not_close_dry(self):
        self.assertGreater(rs.revised_drag_m105(False), rs.dry_thrust(1.05)["net"])

    def test_dash_is_marginal(self):
        self.assertTrue(rs.level_dash()["closes"])
        self.assertFalse(rs.level_dash(0.85)["closes"])


if __name__ == "__main__":
    unittest.main()
