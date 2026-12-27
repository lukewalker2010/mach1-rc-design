"""Integrated layout and stiffness screens: method checks and candidate gates."""
import csv
import math
import unittest

from tools import airframe_loads as al
from tools import integrated_layout as il
from tools import wing_stiffness as ws


class MethodTests(unittest.TestCase):
    def test_wave_drag_reproduces_sears_haack(self):
        r, length = 0.0925, 2.6
        area = lambda x: math.pi * r * r * max(0.0, 4 * x / length * (1 - x / length)) ** 1.5
        exact = 4.5 * math.pi ** 2 * (r / length) ** 2 * math.pi * r * r
        self.assertAlmostEqual(il.wave_drag_area(area, length) / exact, 1.0, places=3)

    def test_panel_cut_integrates_to_panel_volume(self):
        # parabolic section area is (2/3) tc c^2
        c0, c1, tc, span = 0.2, 0.1, 0.04, 0.5
        exact = 2 / 3 * tc * span * (c0 * c0 + c0 * c1 + c1 * c1) / 3
        got = il._integrate(lambda x: il.panel_cut(x, 0.0, 0.0, span, c0, c1, 0.5, tc), 0, 0.6, 1200)
        self.assertAlmostEqual(got / exact, 1.0, places=2)

    def test_inlet_flow_matches_program_value_and_static_rating(self):
        self.assertAlmostEqual(il.inlet(0.082, 1.0, 3048)["mass_flow"], 1.10, delta=0.03)
        self.assertAlmostEqual(il.inlet(0.082, 0.0, 0)["mass_flow"], 0.93)
        self.assertIsNone(il.inlet(0.065, 0.0, 0)["lip_mach"])  # choked

    def test_oversized_lip_costs_drag(self):
        drags = [il.inlet(d, 1.05, 3048)["additive_n"] for d in (0.078, 0.082, 0.105)]
        self.assertEqual(drags, sorted(drags))
        self.assertGreater(drags[2], 200)

    def test_shock_recovery_textbook(self):
        self.assertAlmostEqual(il.shock_recovery(1.5), 0.9298, places=4)

    def test_body_area_spline_is_smooth(self):
        body = il.Body(il.candidate()["knots"])
        for x, _ in il.candidate()["knots"][1:-1]:
            self.assertAlmostEqual(body.slope(x - 1e-7), body.slope(x + 1e-7), places=4)
        with self.assertRaises(ValueError):
            il.Body([(0, .1), (0, .1), (1, .1)])

    def test_moving_tail_aft_or_ballast_forward_raises_margin(self):
        c, d = il.candidate(), il.candidate()
        d["ballast_kg"] += 0.5
        self.assertLess(il.cg_sweep(d)["empty_cg"], il.cg_sweep(c)["empty_cg"])
        d["stab"] = dict(area=0.050, semi=0.216)
        self.assertGreater(il.neutral_point(d)["np"], il.neutral_point(c)["np"])


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = il.evaluate(il.candidate())

    def test_expected_gates(self):
        failed = [k for k, v in self.r["checks"].items() if not v]
        self.assertEqual(failed, ["worst-case unweighed build tolerance inside +/-20 mm",
                                  "static margin >= 12% MAC, worst CG and inviscid boat-tail"])

    def test_under_rules_mass_limit(self):
        self.assertLess(self.r["cg"]["full_kg"], 25.0)

    def test_mass_rows_match_reported_cg(self):
        rows = self.r["rows"].values()
        self.assertAlmostEqual(sum(m * x for m, x, *_ in rows) / sum(r[0] for r in rows), self.r["cg"]["empty_cg"])

    def test_documented_layout_cannot_be_assembled(self):
        d = il.documented_layout()
        self.assertGreater(d["overlap_with_wing_box_mm"], 150)
        self.assertLess(d["waist_gap_mm"], 0)
        self.assertGreater(d["moved_engine_dry_cg"], il.CG_MAX_18)

    def test_committed_station_table_is_current(self):
        with (il.OUT_DIR / "body_stations.csv").open() as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual([[str(v) for v in r] for r in il.station_rows()], rows)


    def test_drag_range_brackets_the_reported_value(self):
        d = self.r["drag"][1.05]
        self.assertLess(d["total_full_cancel"], d["total"])
        self.assertLess(d["total"], d["total_no_cancel"])

    def test_main_case_has_no_wheels_and_fallback_checks_wheel_space(self):
        self.assertNotIn("landing gear", self.r["rows"])
        c = il.candidate()
        c["gear_kg"] = 1.1
        self.assertIn("80x30 mm wheel stowed beside duct", il.fits(c, il.Body(c["knots"])))


class LoadsTests(unittest.TestCase):
    def test_spindle_rod_and_servo_margins(self):
        d = al.tail_drive(il.candidate())
        self.assertGreater(d["servo_stall_ratio"], 2.0)
        self.assertGreater(d["rod_buckling_ratio"], 1.5)
        self.assertAlmostEqual(d["root_moment_nm"] / d["bearing_n"], il.HUB["bearing_span"])

    def test_fuselage_stress_below_buckling(self):
        for v in al.fuselage_bending(il.candidate()).values():
            self.assertLess(v["ult_mpa"], v["buckling_mpa"])

    def test_tail_touches_before_belly_at_landing_attitude(self):
        g = al.ground_attitude(il.candidate())
        self.assertLess(g["tail_strike_deg"], g["alpha_deg"])

    def test_boom_mode_against_hand_value(self):
        # 8/6 mm tube, EI 16.5 N m2, 0.0352 + 0.0455 kg/m, 0.330 m
        self.assertAlmostEqual(al.boom_mode(), 0.5596 * (16.49 / (0.0807 * 0.330 ** 4)) ** 0.5, delta=1.0)


class StiffnessTests(unittest.TestCase):
    def test_isotropic_plate_limit(self):
        # with E1=E2 and G=E/2(1+nu) the formula must return 4 pi^2 E/(12(1-nu^2)) (t/b)^2
        old = ws.E1, ws.E2, ws.G12
        try:
            ws.E1 = ws.E2 = 70000.0
            ws.G12 = 70000.0 / 2.6
            exact = 4 * math.pi ** 2 * 70000 / (12 * (1 - 0.09)) * (1 / 50) ** 2
            self.assertAlmostEqual(ws.cap_buckling_mpa(1.0, 50.0) / exact, 1.0, places=6)
        finally:
            ws.E1, ws.E2, ws.G12 = old

    def test_hollow_box_cap_buckles_far_below_design_stress(self):
        self.assertLess(ws.cap_buckling_mpa(1.0, 74.3), 40)

    def test_flutter_scaling(self):
        base = ws.flutter_mach(10000, 2.9, 0.45, 0.04, 70000)
        self.assertAlmostEqual(ws.flutter_mach(40000, 2.9, 0.45, 0.04, 70000) / base, 2.0)
        self.assertAlmostEqual(ws.flutter_mach(10000, 2.9, 0.45, 0.04, 17500) / base, 2.0)
        self.assertAlmostEqual(ws.flutter_mach(10000, 2.9, 0.45, 0.08, 70000) / base, 8 ** 0.5)

    def test_half_mm_skin_misses_target_and_point_eight_meets_it(self):
        ar, tp, tc, ch = ws.surfaces()["wing"]
        p = il.isa(3048)[1]
        self.assertLess(ws.flutter_mach(ws.effective_modulus(0.5, tc * ch), ar, tp, tc, p), ws.TARGET)
        self.assertGreater(ws.flutter_mach(ws.effective_modulus(0.8, tc * ch), ar, tp, tc, p), ws.TARGET)


if __name__ == "__main__":
    unittest.main()
