import unittest
from dataclasses import replace

from tools import tail_heat as th


class TailHeat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = []
        cls.cells = th.simulate(th.SORTIE + [th.SOAK], record=cls.rec)

    def test_insulation_beats_the_bare_tail(self):
        old = th.near(th.simulate(th.SORTIE, th.OLD), 2550)
        new = th.near(th.simulate(th.SORTIE), 2550)
        self.assertLess(new["peak"][5], old["peak"][5] - 30)
        self.assertLess(new["peak"][4], old["peak"][1] - 400)

    def test_skin_is_hottest_after_shutdown(self):
        for c in self.cells:
            self.assertEqual(c["when"][5], "soak after shutdown")
            self.assertLess(c["peak"][5], th.TI_MAX)

    def test_burn_through_wire_survives_normal_heat(self):
        worst = th.simulate(th.SORTIE + [th.SOAK], th.Shield(k_scale=1.5), covered=True)
        self.assertLess(max(c["peak"][4] for c in worst), th.AL_SOLIDUS - 150)

    def test_burn_through_wire_melts_in_either_gas(self):
        for gas in (th.LIT_T5, 1700.):
            warm, through = th.loop_wire(gas)
            self.assertLess(0, warm)
            self.assertLess(warm, through)
            self.assertLess(through, 1.0)
        # the loop limits damage; it does not beat the skin straight under a jet
        self.assertGreater(th.loop_wire(1700.)[1], .5 * th.skin_overheat(1700.))

    def test_time_step_is_converged(self):
        a = th.simulate(th.SORTIE, dt=.25)
        b = th.simulate(th.SORTIE, dt=.125)
        for x, y in zip(a, b):
            for p, q in zip(x["peak"], y["peak"]):
                self.assertAlmostEqual(p, q, delta=5)

    def test_soak_conserves_direction_of_heat(self):
        """With no source, nothing ends hotter than the hottest start."""
        start = max(max(T) for T in self.rec[-1501][2])
        self.assertLess(max(max(T) for T in self.rec[-1][2]), start)

    def test_expansion_table(self):
        self.assertAlmostEqual(th.growth_625(293.), 0)
        self.assertAlmostEqual(th.growth_625(1255.), 17.3e-6 * 962, places=6)

    def test_slip_joint_covers_the_travel(self):
        gr = [liner - shell for _, _, liner, shell in th.growth(self.rec)]
        room = th.G.socket_len - th.G.engage
        self.assertGreater(room, 1.5 * max(gr))
        self.assertGreater(th.G.engage, 1.5 * -min(gr))

    def test_hot_unit_clears_the_pivot_boss(self):
        self.assertGreater(th.clearance(), 1.0)

    def test_blower_saves_a_ground_run(self):
        none = th.simulate(th.GROUND + [th.SOAK])
        fan = th.simulate([replace(p, vent=.033) for p in th.GROUND] + [replace(th.SOAK, vent=.033, secs=360), th.SOAK])
        self.assertGreater(th.near(none, 2414)["peak"][5], th.EPOXY_MAX + 100)
        self.assertLess(th.near(fan, 2414)["peak"][5], th.EPOXY_MAX)

    def test_engine_case_can_overheat_carbon_skin(self):
        self.assertGreater(th.engine_skin(600, 10, 303), th.EPOXY_MAX)
        self.assertLess(th.engine_skin(700, 360, 322, .033), th.EPOXY_MAX)


if __name__ == "__main__":
    unittest.main()
