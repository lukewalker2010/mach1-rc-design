import contextlib
import io
import math
import unittest

from tools import front_skid as fs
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


    def test_landing_script_runs(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ll.main()
            fs.main()
        self.assertIn("Drop rig", out.getvalue())

    def test_takeoff_run_matches_doc_47(self):
        self.assertAlmostEqual(ll.takeoff_roll(22.15, 63, 300), 210, delta=2)


class FrontSkidTests(unittest.TestCase):
    def test_travel_and_fit(self):
        reach, closed, swing = fs.linkage()
        drop = reach * (math.sin(closed + swing) - math.sin(closed))
        self.assertAlmostEqual(drop, fs.TRAVEL)
        self.assertGreater(min(fs.fit().values()), 0)

    def test_hinge_energy_is_moment_times_angle(self):
        r = fs.simulate()
        angle = r["travel_used"] * fs.linkage()[2]
        # Slightly under, because slow creep is resisted by less than the full moment.
        self.assertAlmostEqual(r["energy_j"] / (fs.PACK["slip_nm"] * angle), 1, delta=0.05)

    def test_design_case_and_failure_to_extend(self):
        down, up = fs.simulate(), fs.simulate(skid=False)
        self.assertEqual(down["front pad"], 0)
        self.assertLess(down["travel_used"], 0.8)
        self.assertGreater(up["cg_g"], 2 * down["cg_g"])

    def test_time_step_converged(self):
        a, b = fs.simulate(), fs.simulate(dt=1e-5)
        for key in ("cg_g", "nose_g", "skid_n", "travel_used", "tail shoe"):
            self.assertAlmostEqual(a[key] / b[key], 1, delta=0.03)

    def test_invalid_inputs(self):
        for bad in (dict(sink=-1), dict(pitch_deg=0), dict(fuel_kg=-1), dict(dt=0)):
            with self.assertRaises(ValueError):
                fs.simulate(**bad)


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
