"""Host tests of firmware/ab_safety. Proves logic only, not hardware."""
import ctypes as C
import math
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "firmware" / "ab_safety"
CC = shutil.which("cc") or shutil.which("gcc")
OFF, ARMED, OPENING, LIGHTING, BURN, PURGE = range(6)
(OK, PILOT, RC_LOST, BAD_SENSOR, LOW_RPM, LOW_THROTTLE, OVERTEMP, NO_LIGHT, FLAMEOUT,
 PRESSURE, PUMP, LOW_V, NOZZLE, TIMING, NOT_READY, ENGINE_EGT, BURN_THROUGH) = range(17)
F, U, B = C.c_float, C.c_uint32, C.c_bool


class Limits(C.Structure):
    _fields_ = [(n, F) for n in ("min_rpm_pct", "min_throttle_pct", "min_mach", "max_egt_k", "max_wall_k",
                                 "min_fuel_pa", "max_fuel_pa", "max_pump_a", "min_bus_v",
                                 "nozzle_open_min")] + \
               [(n, U) for n in ("max_rc_age_ms", "max_sensor_age_ms", "max_tick_ms",
                                 "nozzle_timeout_ms", "light_timeout_ms", "pressure_grace_ms",
                                 "flameout_ms", "max_burn_ms", "purge_ms", "rest_ms")]


class Inputs(C.Structure):
    _fields_ = [(n, B) for n in ("abort_cmd", "arm_cmd", "fire_cmd", "flame", "burn_loop_ok")] + \
               [(n, U) for n in ("rc_age_ms", "sensor_age_ms")] + \
               [(n, F) for n in ("rpm_pct", "throttle_pct", "mach", "egt_k", "wall_k", "fuel_pa",
                                 "pump_a", "bus_v", "nozzle_pos")]


class Outputs(C.Structure):
    _fields_ = [(n, B) for n in ("valve_open", "pump_on", "igniter_on", "nozzle_open")]


class Ctx(C.Structure):
    _fields_ = [("state", C.c_int), ("reason", C.c_int)] + \
               [(n, U) for n in ("in_state_ms", "no_flame_ms", "last_ms", "last_burn_ms")] + \
               [(n, B) for n in ("started", "burned", "need_recycle")]


# Test values only; not approved operating limits.
LIMITS = dict(min_rpm_pct=80, min_throttle_pct=80, min_mach=0.5, max_egt_k=1000, max_wall_k=1100,
              min_fuel_pa=1e5, max_fuel_pa=1e6, max_pump_a=4, min_bus_v=18, nozzle_open_min=0.9,
              max_rc_age_ms=100, max_sensor_age_ms=50, max_tick_ms=30, nozzle_timeout_ms=1000,
              light_timeout_ms=1000, pressure_grace_ms=300, flameout_ms=100, max_burn_ms=20000,
              purge_ms=2000, rest_ms=300000)
GOOD = dict(burn_loop_ok=True, rpm_pct=100, throttle_pct=100, mach=0.95, egt_k=950, wall_k=700, fuel_pa=4e5, pump_a=2,
            bus_v=22, nozzle_pos=1.0)


@unittest.skipUnless(CC, "no C compiler")
class AbSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        lib = Path(cls.tmp.name) / "ab.so"
        subprocess.run([CC, "-std=c99", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC",
                        str(SRC / "ab_safety.c"), "-o", str(lib), "-lm"], check=True)
        cls.lib = C.CDLL(str(lib))
        cls.lib.ab_step.restype = Outputs
        cls.lib.ab_step.argtypes = [C.POINTER(Ctx), C.POINTER(Limits), C.POINTER(Inputs), U]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.now, self.ctx, self.lim = 0, Ctx(), Limits(**LIMITS)
        self.lib.ab_init(C.byref(self.ctx))

    def step(self, dt=10, **kw):
        self.now = (self.now + dt) % 2**32
        inputs = Inputs(**{**GOOD, **kw})
        return self.lib.ab_step(C.byref(self.ctx), C.byref(self.lim), C.byref(inputs), self.now)

    def goto(self, state):
        self.step()
        self.step(arm_cmd=True)
        if state >= OPENING:
            self.step(arm_cmd=True, fire_cmd=True, nozzle_pos=0.2)
        if state >= LIGHTING:
            self.step(arm_cmd=True, fire_cmd=True)
        if state >= BURN:
            self.step(arm_cmd=True, fire_cmd=True, flame=True)
        self.assertEqual(self.ctx.state, state)

    def test_no_fuel_until_nozzle_is_open(self):
        self.goto(OPENING)
        out = self.step(arm_cmd=True, fire_cmd=True, nozzle_pos=0.5)
        self.assertTrue(out.nozzle_open)
        self.assertFalse(out.valve_open or out.pump_on or out.igniter_on)

    def test_every_fault_cuts_fuel_in_the_same_tick(self):
        faults = [({"abort_cmd": True}, PILOT), ({"rc_age_ms": 101}, RC_LOST),
                  ({"sensor_age_ms": 51}, BAD_SENSOR), ({"wall_k": math.nan}, BAD_SENSOR),
                  ({"fuel_pa": math.inf}, BAD_SENSOR), ({"wall_k": 1101}, OVERTEMP),
                  ({"egt_k": 1001}, ENGINE_EGT), ({"burn_loop_ok": False}, BURN_THROUGH), ({"egt_k": math.nan}, BAD_SENSOR),
                  ({"rpm_pct": 79}, LOW_RPM), ({"throttle_pct": 79}, LOW_THROTTLE),
                  ({"pump_a": 4.1}, PUMP), ({"fuel_pa": 1.1e6}, PRESSURE),
                  ({"fuel_pa": 1e4}, PRESSURE), ({"bus_v": 17}, LOW_V),
                  ({"nozzle_pos": 0.5}, NOZZLE), ({"dt": 31}, TIMING),
                  ({"fire_cmd": False}, OK), ({"arm_cmd": False}, OK)]
        for kw, reason in faults:
            with self.subTest(kw):
                self.setUp()
                self.goto(BURN)
                out = self.step(**{"arm_cmd": True, "fire_cmd": True, "flame": True, **kw})
                self.assertFalse(out.valve_open or out.pump_on or out.igniter_on)
                self.assertTrue(out.nozzle_open)
                self.assertEqual((self.ctx.state, self.ctx.reason), (PURGE, reason))

    def test_no_light_flameout_and_time_limit(self):
        self.goto(LIGHTING)
        for _ in range(100):
            out = self.step(arm_cmd=True, fire_cmd=True)
        self.assertFalse(out.valve_open)
        self.assertEqual(self.ctx.reason, NO_LIGHT)
        self.setUp(); self.goto(BURN)
        for _ in range(10):
            out = self.step(arm_cmd=True, fire_cmd=True)
        self.assertFalse(out.valve_open)
        self.assertEqual(self.ctx.reason, FLAMEOUT)
        self.setUp(); self.goto(BURN)
        for _ in range(2000):
            out = self.step(arm_cmd=True, fire_cmd=True, flame=True)
        self.assertFalse(out.valve_open)

    def test_purge_holds_while_flame_persists(self):
        self.goto(BURN)
        self.step(abort_cmd=True, flame=True)
        for _ in range(500):
            self.assertTrue(self.step(flame=True).nozzle_open)
        for _ in range(199):
            self.assertTrue(self.step().nozzle_open)
        self.assertFalse(self.step().nozzle_open)

    def test_no_relight_without_switch_recycle_and_rest(self):
        self.goto(BURN)
        self.step(arm_cmd=True, fire_cmd=True, flame=True, abort_cmd=True)
        for _ in range(1000):
            self.assertFalse(self.step(arm_cmd=True, fire_cmd=True).valve_open)
        self.step(); self.step(arm_cmd=True); self.step(arm_cmd=True, fire_cmd=True)
        self.assertEqual(self.ctx.reason, NOT_READY)

    def test_reset_with_switches_on_or_stale_link_stays_off(self):
        for kw in ({}, {"rc_age_ms": 101}):
            self.setUp()
            self.step(**kw) if kw else None
            for _ in range(20):
                self.step(arm_cmd=True)
            self.assertEqual(self.ctx.state, OFF)

    def test_bad_limits_refuse_to_arm(self):
        for name in LIMITS:
            with self.subTest(name):
                self.setUp()
                setattr(self.lim, name, 0)
                self.step(); self.step(arm_cmd=True)
                self.assertEqual(self.ctx.state, OFF)

    def test_clock_wrap_does_not_drop_a_burn(self):
        self.now = 2**32 - 45
        self.goto(BURN)
        self.assertTrue(self.step(arm_cmd=True, fire_cmd=True, flame=True).valve_open)

    def test_random_inputs_never_break_the_fuel_invariants(self):
        rng = random.Random(1)
        opened = 0
        for _ in range(200):
            self.setUp()
            self.lim.rest_ms = 1
            for _ in range(400):
                kw = dict(arm_cmd=rng.random() < .9, fire_cmd=rng.random() < .8,
                          flame=rng.random() < .5, abort_cmd=rng.random() < .02,
                          rc_age_ms=rng.choice([0] * 40 + [101]),
                          wall_k=rng.choice([700] * 40 + [1101, math.nan]),
                          nozzle_pos=rng.choice([1.0] * 20 + [0.0]))
                out = self.step(**kw)
                opened += out.valve_open
                if out.valve_open:
                    self.assertTrue(kw["arm_cmd"] and kw["fire_cmd"] and not kw["abort_cmd"])
                    self.assertTrue(kw["rc_age_ms"] == 0 and kw["wall_k"] == 700
                                    and kw["nozzle_pos"] == 1.0 and out.nozzle_open)
                self.assertEqual(out.valve_open, out.pump_on)
        self.assertGreater(opened, 100)


if __name__ == "__main__":
    unittest.main()
