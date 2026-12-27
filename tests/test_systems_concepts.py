import unittest

from tools import launch_landing as ll
from tools import mach_error_budget as mb
from tools import power_architecture as pa
from tools import prize_run_check as pr

HEAD = ",".join(pr.FIELDS) + "\n"


def log(n=601, mach=lambda t: 0.75 + 0.1 * t if t < 3 else 1.05, alt=lambda t: 3000 + t,
        track=90, valid=lambda i: 1, unc=0.015):
    return [HEAD] + [f"{i},{i*.02:.2f},{mach(i*.02)},{unc},{alt(i*.02)},{track},{valid(i)}\n" for i in range(n)]


def run(**kw):
    return pr.check_run(pr.read_rows(log(**kw)), 2.0)


class PowerTests(unittest.TestCase):
    def test_pack_windows(self):
        self.assertFalse(pa.compatible(2, pa.ENGINE_V))
        self.assertFalse(pa.compatible(3, pa.ENGINE_V))
        self.assertFalse(pa.compatible(4, pa.BUCK_V))
        self.assertTrue(pa.compatible(6, pa.ENGINE_V) and pa.compatible(6, pa.BUCK_V))
        self.assertFalse(pa.compatible(9, pa.ENGINE_V))
        self.assertLess(pa.required_ah(pa.propulsion_energy_wh(), 6), 1.8)


class LandingTests(unittest.TestCase):
    def test_stop_distance_limits(self):
        self.assertAlmostEqual(ll.stop_distance(12, 50, .3, 1.0, delay_s=0), 50**2 / (.6 * ll.G))
        near = ll.stop_distance(12, 50, .3, 1.0, cds=1e-9, delay_s=0)
        self.assertAlmostEqual(near, ll.stop_distance(12, 50, .3, 1.0, delay_s=0), places=3)

    def test_chute_speed_inverts_load(self):
        v = ll.chute_max_speed(1000, 1.1)
        self.assertAlmostEqual(ll.chute_peak_load(.5 * 1.1 * v * v), 1000)

    def test_present_dolly_points_do_not_support_the_cg(self):
        self.assertLess(ll.support_check((0.9748, 1.0458), (0.60, 0.90)), 0)
        self.assertAlmostEqual(ll.support_check((1.0, 1.1), (0.5, 1.4)), 0.3)


    def test_tail_first_slap_limits(self):
        flat = ll.tail_first_slap(1.0, 0, 0)
        d = 2.53 - 1.233
        self.assertAlmostEqual(flat["nose_m_s"], 2.53 * d / (2.6**2 / 12 + d * d))
        self.assertGreater(ll.tail_first_slap(1.0, 10, 0)["nose_m_s"], flat["nose_m_s"])


    def test_front_skid_energy_balance(self):
        still = ll.front_skid_loads(19, 0, efficiency=1)["shoe_n"]
        self.assertAlmostEqual(still, 19 * ll.G * (2.53 - 1.233) / (2.53 - 1.065))
        self.assertAlmostEqual(ll.pitchover_mu(1.0, 1.2, 0.2), 1.0)
        self.assertGreater(ll.front_skid_loads(19, 2)["shoe_n"], still)


class MachBudgetTests(unittest.TestCase):
    ERR = dict(static_err=259.0, impact_err=862.0, position_frac=0.01)

    def test_bounds_bracket_and_required_mach_closes(self):
        b = mb.air_data_bounds(1.05, 69682, **self.ERR)
        self.assertTrue(b["low"] < 1.05 < b["high"])
        need = mb.required_indicated(69682, **self.ERR)
        self.assertAlmostEqual(mb.air_data_bounds(need, 69682, **self.ERR)["low"], 1.0, places=6)

    def test_static_error_reads_as_altitude_loss(self):
        self.assertLess(mb.apparent_altitude_error(1.0, 69682, 268.3, 0.04), -200)


class PrizeRunTests(unittest.TestCase):
    def test_climbing_run_passes(self):
        self.assertEqual(run()["problems"], [])

    def test_failures(self):
        cases = {
            "short": dict(n=300),
            "low margin": dict(mach=lambda t: 0.75 + 0.1 * t if t < 2.6 else 1.01),
            "uncertainty": dict(unc=0.06),
            "descent": dict(alt=lambda t: 3000 - 2 * t),
            "level is not proven": dict(alt=lambda t: 3000),
            "dropout before Mach 1": dict(valid=lambda i: int(i != 100)),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.assertFalse(run(**kw)["ok"])

    def test_zoom_and_dive_is_caught_mid_phase(self):
        r = run(alt=lambda t: 3000 + 10 * t if t < 3 else 3030 - 4 * (t - 3) if t < 7 else 3014 + 10 * (t - 7))
        self.assertFalse(r["ok"])
        self.assertGreater(r["max_drop_m"], 10)

    def test_heading_pair_wraps(self):
        a, b = run(track=5), run(track=182)
        self.assertTrue(pr.check_pair(a, b)["ok"])
        self.assertAlmostEqual(pr.check_pair(a, b)["heading_error_deg"], 3, places=6)
        self.assertFalse(pr.check_pair(a, run(track=200))["ok"])

    def test_bad_input_rejected(self):
        for bad in ("0,0,nan,.01,1,1,1\n", "0,0,1,0,1,1,1\n", "0,0,1,.01,1,1,2\n"):
            with self.assertRaises(ValueError):
                pr.read_rows([HEAD, bad])


if __name__ == "__main__":
    unittest.main()
