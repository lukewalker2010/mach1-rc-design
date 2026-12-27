#!/usr/bin/env python3
"""Coupled engine-cycle, afterburner, drag and mission screen (R07/R08/R14).

Python stdlib only. A first-order screen, NOT qualification: the engine is
calibrated to JetCat catalogue static data and everything not published by
JetCat is an explicit assumption with a range (see 44_flight_performance.md).

Method
  * Engine: component cycle calibrated so static thrust = catalogue thrust.
    Choked turbine nozzle guide vane + choked, fixed exhaust nozzle, so the
    turbine temperature ratio is constant and T4 follows compressor work.
    Compressor work follows rpm^2 (centrifugal impeller), rpm is capped.
  * Afterburner: cold loss + constant-area heat addition (Rayleigh), which
    limits the reachable temperature when the duct is too narrow.
  * Nozzle: convergent, choked or not, WITH the pressure-thrust term.
  * Drag: compressible turbulent friction on the real wetted area, wave drag,
    wing/body interference, base, inlet spillage, cooling scoop, excrescences.

Run: python3 tools/flight_performance.py [--samples N] [--seed S] [--json]
"""
import argparse
import json
import math
import random
from dataclasses import dataclass, replace

if __package__:
    from .fuselage_profile import KNOTS
    from .area_rule import power_law, smoothstep_law
else:
    from fuselage_profile import KNOTS
    from area_rule import power_law, smoothstep_law

R = 287.05
GA, CPA = 1.4, 1004.7          # air
GT, CPT = 1.333, 1150.0        # turbine and dry exhaust products
GW, CPW = 1.29, 1280.0         # reheated products; mean cp 1000-1800 K
LHV = 43.0e6
P0, T0 = 101325.0, 288.15
RHO_FUEL = 0.80                # kg/L; 1650 ml/min == 0.144 kg/N/h * 550 N


# ---------------------------------------------------------------- atmosphere
def atmos(alt_m, dT=0.0):
    """ISA troposphere pressure with a temperature offset. T, p, rho, a."""
    if not 0 <= alt_m <= 11000:
        raise ValueError("altitude outside troposphere model")
    Tisa = T0 - 0.0065 * alt_m
    p = P0 * (Tisa / T0) ** 5.2561
    T = Tisa + dT
    return T, p, p / (R * T), math.sqrt(GA * R * T)


# ------------------------------------------------------------- compressible
def flow_parameter(M, g):
    """mdot sqrt(R Tt) / (A pt) at Mach M."""
    return math.sqrt(g) * M * (1 + (g - 1) / 2 * M * M) ** (-(g + 1) / (2 * (g - 1)))


def subsonic_mach(fp, g):
    """Subsonic Mach for a flow parameter; None if the duct cannot pass it."""
    if fp >= flow_parameter(1.0, g):
        return None
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if flow_parameter(mid, g) < fp else (lo, mid)
    return (lo + hi) / 2


def rayleigh_tt_ratio(M, g):
    """Tt/Tt* for constant-area heat addition."""
    return 2 * (g + 1) * M * M * (1 + (g - 1) / 2 * M * M) / (1 + g * M * M) ** 2


def rayleigh_pt_ratio(M, g):
    """pt/pt* for constant-area heat addition."""
    return ((g + 1) / (1 + g * M * M)
            * ((2 + (g - 1) * M * M) / (g + 1)) ** (g / (g - 1)))


def heat_in_duct(M1, tau, g):
    """Rayleigh heating by Tt ratio tau. Returns (M2, pt2/pt1) or None if it
    would thermally choke the duct."""
    target = rayleigh_tt_ratio(M1, g) * tau
    if target >= 1:
        return None
    lo, hi = M1, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if rayleigh_tt_ratio(mid, g) < target else (lo, mid)
    M2 = (lo + hi) / 2
    return M2, rayleigh_pt_ratio(M2, g) / rayleigh_pt_ratio(M1, g)


def convergent_nozzle(m, pt, Tt, pa, g, cv):
    """Area needed to pass m, and gross thrust. cv multiplies stream thrust."""
    crit = ((g + 1) / 2) ** (g / (g - 1))
    if pt <= pa:
        raise ValueError("nozzle total pressure does not exceed ambient")
    if pt / pa >= crit:
        Me, pe = 1.0, pt / crit
    else:
        Me, pe = math.sqrt(2 / (g - 1) * ((pt / pa) ** ((g - 1) / g) - 1)), pa
    A = m * math.sqrt(R * Tt) / (pt * flow_parameter(Me, g))
    Ve = Me * math.sqrt(g * R * Tt / (1 + (g - 1) / 2 * Me * Me))
    return A, cv * (m * Ve + (pe - pa) * A), Ve, pt / pa


# -------------------------------------------------------------------- engine
@dataclass(frozen=True)
class EngineSpec:
    """Catalogue static sea-level data (JetCat PRO catalogue 2024)."""
    name: str
    thrust: float      # N
    pr: float
    mdot: float        # kg/s
    fuel_lpm: float    # L/min at max rpm
    egt_max: float     # K
    mass: float        # kg
    diameter: float    # m


P550 = EngineSpec("P550-PRO", 550, 3.8, 0.93, 1.650, 1023.15, 4.90, 0.1786)
P1000 = EngineSpec("P1000-PRO", 1100, 4.0, 1.80, 2.900, 993.15, 11.35, 0.234)


@dataclass(frozen=True)
class CycleParams:
    """Unpublished quantities. Defaults are the nominal assumptions."""
    eta_c: float = 0.75        # compressor efficiency
    eta_b: float = 0.93        # burner efficiency; with catalogue fuel sets T4
    recovery: float = 0.96     # flight inlet + duct, excluding shock (~1)
    cv: float = 0.97           # nozzle stream-thrust coefficient
    burner_pt: float = 0.95
    eta_c_flight: float = 1.0  # flight/static compressor efficiency ratio
    rpm: float = 1.0           # fraction of catalogue max rpm
    fuel_cap: float = 0.0      # if >0, cap fuel at this multiple of static max
    ab_cold_loss: float = 0.05 # pt loss of gutters/spray ring/liner, unlit


class Engine:
    def __init__(self, spec=P550, c=CycleParams()):
        self.spec, self.c = spec, c
        self.fuel0 = spec.fuel_lpm / 60 * RHO_FUEL
        self.dTc0 = T0 * (spec.pr ** ((GA - 1) / GA) - 1) / c.eta_c
        m9 = spec.mdot + self.fuel0
        # T4 from the catalogue fuel flow, T5 from the shaft power balance.
        # T5 is the mixed-out mean; the 750 C EGT limit is a local probe value.
        self.T4d = T0 + self.dTc0 + c.eta_b * self.fuel0 * LHV / (m9 * CPT)
        self.T5d = self.T4d - spec.mdot * CPA * self.dTc0 / (m9 * CPT)
        self.tau_t = self.T5d / self.T4d
        # turbine exit pressure that reproduces catalogue static thrust
        lo, hi = 1.05 * P0, 3.5 * P0
        for _ in range(60):
            mid = (lo + hi) / 2
            F = convergent_nozzle(m9, mid, self.T5d, P0, GT, c.cv)[1]
            lo, hi = (mid, hi) if F < spec.thrust else (lo, mid)
        p5 = (lo + hi) / 2
        p4 = spec.pr * P0 * c.burner_pt
        self.pi_t = p5 / p4
        self.npr0 = p5 / P0
        self.A8 = convergent_nozzle(m9, p5, self.T5d, P0, GT, c.cv)[0]
        # NGV constant: m4 sqrt(T4)/p4
        self.kngv = m9 * math.sqrt(self.T4d) / p4
        # implied turbine efficiency: plausibility filter for sampling
        self.eta_t = (1 - self.tau_t) / (1 - self.pi_t ** ((GT - 1) / GT))
        self.kfuel = 1 / (c.eta_b * LHV)

    def core(self, M, alt, dT=0.0, rpm=None):
        """Dry turbine-exit state at flight condition."""
        c = self.c
        T, p, _, a = atmos(alt, dT)
        Tt2 = T * (1 + 0.2 * M * M)
        rec = c.recovery * (shock_recovery(M) if M > 1 else 1.0)
        pt2 = p * (1 + 0.2 * M * M) ** 3.5 * rec
        n = c.rpm if rpm is None else rpm

        def state(n):
            dTc = self.dTc0 * n * n
            pr = (1 + c.eta_c * c.eta_c_flight * dTc / Tt2) ** (GA / (GA - 1))
            T4 = self.T4d * n * n
            p4 = pt2 * pr * c.burner_pt
            m4 = self.kngv * p4 / math.sqrt(T4)
            fuel = self.kfuel * m4 * CPT * (T4 - Tt2 - dTc)
            return dict(m9=m4, mair=m4 - fuel, fuel=fuel, T5=T4 * self.tau_t,
                        p5=p4 * self.pi_t, pr=pr, rpm=n)
        s = state(n)
        if c.fuel_cap and s["fuel"] > c.fuel_cap * self.fuel0:
            lo, hi = 0.6, n
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if state(mid)["fuel"] < c.fuel_cap * self.fuel0 else (lo, mid)
            s = state(lo)
        s.update(V=M * a, pa=p, Tt2=Tt2, pt2=pt2)
        s["corrected_flow"] = s["mair"] * math.sqrt(Tt2 / T0) / (pt2 / P0)
        return s

    def dry(self, M, alt, dT=0.0, ab_hardware=False, rpm=None):
        s = self.core(M, alt, dT, rpm)
        p7 = s["p5"] * (1 - self.c.ab_cold_loss) if ab_hardware else s["p5"]
        A, Fg, Ve, npr = convergent_nozzle(s["m9"], p7, s["T5"], s["pa"], GT, self.c.cv)
        ram = s["mair"] * s["V"]
        s.update(A8=A, d8=math.sqrt(4 * A / math.pi), gross=Fg, ram=ram,
                 net=Fg - ram, Ve=Ve, npr=npr, ab_fuel=0.0, T7=s["T5"])
        return s

    def wet(self, M, alt, T7, d_liner, eta_ab=0.80, dT=0.0):
        """Reheat to bulk T7 in a liner of bore d_liner. If the duct thermally
        chokes first, T7 is reduced to 98% of the Rayleigh limit."""
        s = self.core(M, alt, dT)
        p6 = s["p5"] * (1 - self.c.ab_cold_loss)
        A6 = math.pi / 4 * d_liner ** 2
        M6 = subsonic_mach(s["m9"] * math.sqrt(R * s["T5"]) / (A6 * p6), GT)
        if M6 is None:
            raise ValueError("liner bore cannot pass the engine flow even unlit")
        T7max = s["T5"] / rayleigh_tt_ratio(M6, GW)
        limited = T7 > 0.98 * T7max
        T7 = min(T7, 0.98 * T7max)
        M7, ptr = heat_in_duct(M6, T7 / s["T5"], GW)
        mf = s["m9"] * CPW * (T7 - s["T5"]) / (eta_ab * LHV - CPW * (T7 - 298.15))
        m9 = s["m9"] + mf
        A, Fg, Ve, npr = convergent_nozzle(m9, p6 * ptr, T7, s["pa"], GW, self.c.cv)
        ram = s["mair"] * s["V"]
        V6 = M6 * math.sqrt(GT * R * s["T5"] / (1 + (GT - 1) / 2 * M6 ** 2))
        s.update(A8=A, d8=math.sqrt(4 * A / math.pi), gross=Fg, ram=ram,
                 net=Fg - ram, Ve=Ve, npr=npr, ab_fuel=mf, T7=T7, T7max=T7max,
                 thermally_limited=limited, M6=M6, V6=V6, M7=M7, pt_heat=ptr)
        return s

    def open_nozzle(self, M, alt, area, dT=0.0):
        """Unlit thrust with a FIXED nozzle larger than the engine's own.
        T4 falls until turbine work again equals compressor work at max rpm.
        The compressor flow rise is reported; its choke limit is unpublished."""
        s = self.core(M, alt, dT)
        dTc = self.dTc0 * s["rpm"] ** 2
        p4 = s["pt2"] * s["pr"] * self.c.burner_pt

        def at(T4):
            m4 = self.kngv * p4 / math.sqrt(T4)
            T5 = T4 - dTc * CPA / CPT * s["mair"] / s["m9"]
            x = 1 - (1 - T5 / T4) / self.eta_t
            p7 = p4 * max(x, 1e-3) ** (GT / (GT - 1)) * (1 - self.c.ab_cold_loss)
            if p7 <= s["pa"]:
                return None
            return (m4, T5) + convergent_nozzle(m4, p7, T5, s["pa"], GT, self.c.cv)
        lo, hi = 600.0, 1.2 * self.T4d
        for _ in range(60):           # required area falls as T4 (and p7) rises
            mid = (lo + hi) / 2
            res = at(mid)
            lo, hi = (mid, hi) if res is None or res[2] > area else (lo, mid)
        m4, T5, _, Fg, _, npr = at(hi)
        fuel = self.kfuel * m4 * CPT * (hi - s["Tt2"] - dTc)
        mair = m4 - fuel
        return dict(net=Fg - mair * s["V"], T4=hi, T5=T5, fuel=fuel, npr=npr,
                    flow_ratio=mair / s["mair"], mair=mair)

    def capacity(self, M, alt, d_throat, Tt=None, g=GT):
        """Choked flow a throat passes at the available turbine-exit pressure."""
        s = self.core(M, alt)
        Tt = Tt or s["T5"]
        return (flow_parameter(1.0, g) * s["p5"] * math.pi / 4 * d_throat ** 2
                / math.sqrt(R * Tt)), s


def shock_recovery(M):
    """Normal-shock total-pressure recovery."""
    if M <= 1:
        return 1.0
    g = GA
    return (((g + 1) * M * M / ((g - 1) * M * M + 2)) ** (g / (g - 1))
            * ((g + 1) / (2 * g * M * M - (g - 1))) ** (1 / (g - 1)))


# ---------------------------------------------------------------------- drag
@dataclass(frozen=True)
class Airframe:
    length: float = 2.60
    radius: float = 0.0925
    tail_radius: float = 0.055   # outer radius at the exit plane
    nozzle_d: float = 0.070      # exhaust stream diameter there
    inlet_d: float = 0.105       # lip (capture) diameter
    wing_s: float = 0.14
    wing_s_exposed: float = 0.1033
    wing_mac: float = 0.156
    wing_tc: float = 0.04
    wing_span: float = 0.95
    tail_s: float = 0.035        # stabilators + fin, exposed (25% of wing, 18)
    tail_mac: float = 0.08
    tail_tc: float = 0.05
    scoop_flow: float = 0.033    # kg/s cooling air (17/21)
    mass: float = 13.6
    law: object = smoothstep_law(KNOTS)   # radius(x), m
    wave_shape: float = 2.7      # x Sears-Haack from tools/area_rule.py


@dataclass(frozen=True)
class DragParams:
    """Uncertain coefficients; defaults are the modes of the sampled ranges."""
    cf_factor: float = 1.10      # form + roughness over a smooth flat plate
    body_wave: float = 1.00      # multiple of the area-rule body result
    wing_wave: float = 0.85      # multiple of sonic-similarity biconvex drag
    interference: float = 0.30   # multiple of NACA RM L53C31 increment
    base_cp: float = 0.15        # -Cp on the annular base
    spill: float = 0.25          # additive drag NOT recovered by lip suction
    excr_frac: float = 0.08      # gaps/steps, fraction of friction drag
    excr_area: float = 0.00035   # m2, D/q of probe, antennas, skid, latches
    scoop: float = 0.75          # fraction of scoop momentum lost


def interp(x, pts):
    if x <= pts[0][0]:
        return pts[0][1]
    for (a, ya), (b, yb) in zip(pts, pts[1:]):
        if x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)
    return pts[-1][1]


# Transonic rise shapes: assumed, see 44 sec 4 (checked against RM L53C31).
BODY_RISE = [(0.90, 0), (0.95, .08), (0.98, .20), (1.00, .45), (1.02, .80), (1.05, 1), (1.10, 1), (1.20, .95)]
WING_RISE = [(0.88, 0), (0.95, .25), (1.00, .75), (1.05, 1), (1.10, .95), (1.20, .80)]
INTERF = [(0.90, 0), (0.96, .03), (0.99, .10), (1.05, .03), (1.15, 0)]


def body_wetted_area(af, n=520):
    """Lateral area of the airframe's own radius law."""
    h, area = af.length / n, 0.0
    for i in range(n):
        r1, r2 = af.law(i * h), af.law((i + 1) * h)
        area += math.pi * (r1 + r2) * math.hypot(h, r2 - r1)
    return area


def cf_turbulent(Re, M):
    """Prandtl-Schlichting with the usual compressibility correction."""
    return 0.455 / (math.log10(Re) ** 2.58 * (1 + 0.144 * M * M) ** 0.65)


def additive_drag(M, alt, mdot, d_inlet, dT=0.0):
    """Pre-entry (additive) drag of a pitot inlet, and its capture ratio."""
    T, p, rho, a = atmos(alt, dT)
    V, A1 = M * a, math.pi / 4 * d_inlet ** 2
    Tt = T * (1 + .2 * M * M)
    pt = p * (1 + .2 * M * M) ** 3.5 * shock_recovery(M)
    M1 = subsonic_mach(mdot * math.sqrt(R * Tt) / (A1 * pt), GA)
    ratio = mdot / (rho * V * A1)
    if M1 is None:
        raise ValueError("inlet choked")
    p1 = pt / (1 + .2 * M1 * M1) ** 3.5
    return A1 * (p1 - p) + A1 * GA * p1 * M1 * M1 - mdot * V, ratio, M1


_WET_CACHE = {}


def drag(M, alt, af=Airframe(), d=DragParams(), mdot=1.05, dT=0.0):
    T, p, rho, a = atmos(alt, dT)
    V = M * a
    q = 0.5 * rho * V * V
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)
    if af not in _WET_CACHE:
        _WET_CACHE[af] = body_wetted_area(af)
    Sb = _WET_CACHE[af]
    Sf = math.pi * af.radius ** 2

    def cf(L):
        return cf_turbulent(rho * V * L / mu, M) * d.cf_factor
    f_body = q * Sb * cf(af.length)
    f_wing = q * 2 * af.wing_s_exposed * cf(af.wing_mac)
    f_tail = q * 2 * af.tail_s * cf(af.tail_mac)
    sh = 4.5 * math.pi ** 2 * (af.radius / af.length) ** 2
    w_body = q * Sf * sh * af.wave_shape * d.body_wave * interp(M, BODY_RISE)
    # Sonic similarity for a biconvex section, with cos^2(30 deg) sweep relief.
    k = 4.77 * 2.4 ** (-1 / 3) * math.cos(math.radians(30)) ** 2 * d.wing_wave * interp(M, WING_RISE)
    w_wing = q * af.wing_s_exposed * k * af.wing_tc ** (5 / 3)
    w_tail = q * af.tail_s * k * af.tail_tc ** (5 / 3)
    inter = q * Sf * d.interference * interp(M, INTERF)
    base = q * d.base_cp * max(0.0, math.pi * (af.tail_radius ** 2 - af.nozzle_d ** 2 / 4))
    try:
        add = max(0.0, additive_drag(M, alt, mdot, af.inlet_d, dT)[0])
    except ValueError:
        add = 0.0  # inlet choked: thrust, not drag, is then the limit
    spill = d.spill * add
    scoop = d.scoop * af.scoop_flow * V * (p / atmos(3048)[1])
    CL = af.mass * 9.81 / (q * af.wing_s)
    AR = af.wing_span ** 2 / af.wing_s
    induced = q * af.wing_s * CL * CL / (math.pi * AR * 0.75)
    fric = f_body + f_wing + f_tail
    excr = d.excr_frac * fric + d.excr_area * q
    parts = dict(body_friction=f_body, wing_friction=f_wing, tail_friction=f_tail,
                 body_wave=w_body, wing_wave=w_wing, tail_wave=w_tail,
                 interference=inter, base=base, spillage=spill, scoop=scoop,
                 excrescence=excr, induced=induced)
    parts["total"] = sum(parts.values())
    parts["q"] = q
    return parts


# ------------------------------------------------------------- configurations
@dataclass(frozen=True)
class Config:
    name: str
    spec: EngineSpec
    af: Airframe
    liner_d: float = 0.0      # 0 = dry
    T7: float = 0.0


def smooth_airframe(length, r_max, tail_radius, nozzle_d, inlet_d, **kw):
    """Open-nosed body, one smooth maximum, no waist, tail closed to the
    nozzle. The maximum sits at 55% length so a 133 mm burner envelope still
    fits until 0.30 m ahead of the exit. wave_shape 1.22 = area_rule's 0.98
    times 1.24, an allowance for the lip slope the slender theory omits."""
    law = power_law(length, inlet_d / 2 + .002, r_max, tail_radius, .55 * length, 1.8, 1.8)
    return Airframe(length=length, radius=r_max, tail_radius=tail_radius, nozzle_d=nozzle_d,
                    inlet_d=inlet_d, law=law, wave_shape=1.22, **kw)


def configs():
    doc = replace(Airframe(), scoop_flow=.015)
    dry = smooth_airframe(2.60, .0945, .041, .075, .082, scoop_flow=.015)
    wet = smooth_airframe(2.60, .0945, .048, .087, .082, mass=16.5)
    big = smooth_airframe(3.30, .1235, .053, .097, .115, wing_s=.22, wing_s_exposed=.160,
                          wing_mac=.196, wing_span=1.19, tail_s=.055, tail_mac=.10,
                          scoop_flow=.025, mass=23.0)
    return [
        Config("P550 dry, documented shape", P550, doc),
        Config("P550 dry, smooth body", P550, dry),
        Config("P550 reheat 1500 K, smooth body", P550, wet, .110, 1500.),
        Config("P550 reheat 1700 K, smooth body", P550, wet, .110, 1700.),
        Config("P550 reheat 1700 K, documented shape", P550,
               replace(Airframe(), inlet_d=.082, mass=16.5, nozzle_d=.087), .110, 1700.),
        Config("P1000 dry, 247 mm smooth body", P1000, big),
    ]


def thrust(cfg, eng, M, alt, dT=0.0, eta_ab=.80):
    if cfg.liner_d:
        return eng.wet(M, alt, cfg.T7, cfg.liner_d, eta_ab, dT)
    return eng.dry(M, alt, dT)


# --------------------------------------------------------------- uncertainty
def tri(rng, lo, mode, hi):
    return rng.triangular(lo, hi, mode)


def sample(rng, spec):
    """One draw. Rejects cycles needing an implausible turbine efficiency."""
    for _ in range(500):
        c = CycleParams(
            eta_c=tri(rng, .70, .75, .79), eta_b=tri(rng, .86, .93, .98),
            recovery=tri(rng, .92, .96, .98), cv=tri(rng, .94, .97, .985),
            eta_c_flight=tri(rng, .94, .99, 1.01), rpm=tri(rng, .97, 1.0, 1.0),
            fuel_cap=rng.choice((0.0, 0.0, 1.0)), ab_cold_loss=tri(rng, .03, .05, .09))
        e = Engine(spec, c)
        if .68 <= e.eta_t <= .90:
            break
    else:
        raise ValueError("no plausible cycle for this engine data")
    d = DragParams(
        cf_factor=tri(rng, 1.0, 1.10, 1.25), body_wave=tri(rng, .75, 1.0, 1.3),
        wing_wave=tri(rng, .60, .85, 1.15), interference=tri(rng, 0, .3, .8),
        base_cp=tri(rng, .08, .15, .22), spill=tri(rng, .10, .25, .45),
        excr_frac=tri(rng, .05, .08, .13), excr_area=tri(rng, .0002, .00035, .0007),
        scoop=tri(rng, .5, .75, 1.0))
    return e, d, tri(rng, -60, 0, 40)


MACH_GATE = (0.95, 0.98, 1.00, 1.02, 1.05)


def pct(v, p):
    s = sorted(v)
    return s[min(len(s) - 1, int(p * len(s)))]


def monte_carlo(cfg, n=2000, seed=1, alt=3048.0, dT=0.0, gate=MACH_GATE):
    """P(thrust exceeds drag at every gate Mach) and M1.05 distributions.
    These are the author's subjective ranges, not measured statistics."""
    rng = random.Random(seed)
    ok, T, D, X = 0, [], [], []
    for _ in range(n):
        e, d, dT7 = sample(rng, cfg.spec)
        c = replace(cfg, T7=cfg.T7 + dT7) if cfg.liner_d else cfg
        worst = 1e9
        for M in gate:
            t = thrust(c, e, M, alt, dT)
            dr = drag(M, alt, c.af, d, t["mair"], dT)["total"]
            worst = min(worst, t["net"] - dr)
        ok += worst > 0
        T.append(t["net"]); D.append(dr); X.append(worst)
    return dict(p_close=ok / n, thrust=[pct(T, p) for p in (.1, .5, .9)],
                drag=[pct(D, p) for p in (.1, .5, .9)],
                worst_excess=[pct(X, p) for p in (.1, .5, .9)])


# ------------------------------------------------------------------- mission
def mission(cfg, eng, d=DragParams(), field=1500.0, dash=3048.0, M_hold=1.05,
            hold_s=8.0, dT=0.0, ab_light=0.88, dt=0.05):
    """Point-mass sortie. Part throttle fuel interpolates idle to max linearly.
    Returns phase rows, or a row with ok=False where the aircraft cannot
    accelerate. Phase lengths other than the dash are planning assumptions."""
    idle = 0.18 * eng.fuel0      # 300/1650 catalogue ratio
    fuel, rows = 0.0, []
    m0 = cfg.af.mass

    def add(name, t, f):
        nonlocal fuel
        fuel += f
        rows.append(dict(phase=name, time_s=t, fuel_kg=f, total_kg=fuel, ok=True))

    add("start, taxi, checks", 45, 45 * idle)
    add("take-off roll", 8, 8 * eng.fuel0 * atmos(field)[1] / P0)
    # climb at M0.5, full dry
    t = f = 0.0
    h = field
    while h < dash:
        s = eng.dry(.5, h, dT, ab_hardware=bool(cfg.liner_d))
        roc = (s["net"] - drag(.5, h, cfg.af, d, s["mair"], dT)["total"]) * s["V"] / ((m0 - fuel - f) * 9.81)
        if roc <= 0:
            raise ValueError("cannot climb")
        roc = min(roc, .5 * s["V"])     # 30 deg climb limit
        h += roc * .2; t += .2; f += s["fuel"] * .2
    add("climb M0.5", t, f)

    def loiter(name, M, secs, alt):
        s = eng.dry(M, alt, dT, ab_hardware=bool(cfg.liner_d))
        dr = drag(M, alt, cfg.af, d, s["mair"], dT)["total"] * 1.15   # manoeuvre
        idl = idle * s["pt2"] / P0
        add(name, secs, secs * (idl + (s["fuel"] - idl) * min(1, dr / s["net"])))
    loiter("position and turn M0.5", .5, 40, dash)
    # level acceleration
    M, t, f, held, dist = .5, 0.0, 0.0, 0.0, 0.0
    a = atmos(dash, dT)[3]
    while held < hold_s:
        lit = cfg.liner_d and M >= ab_light
        s = (eng.wet(M, dash, cfg.T7, cfg.liner_d, dT=dT) if lit
             else eng.dry(M, dash, dT, ab_hardware=bool(cfg.liner_d)))
        ex = s["net"] - drag(M, dash, cfg.af, d, s["mair"], dT)["total"]
        if M < M_hold:
            if ex < 5 or t > 90:
                rows.append(dict(phase=f"dash stalls at M{M:.3f}", time_s=t, fuel_kg=f,
                                 total_kg=fuel + f, ok=False))
                return rows
            M += ex / (m0 - fuel - f) / a * dt
        else:
            held += dt
        t += dt; dist += M * a * dt; f += (s["fuel"] + s["ab_fuel"]) * dt
    add(f"accelerate to M{M_hold:.2f}, hold {hold_s:.0f} s ({dist/1000:.1f} km)", t, f)
    loiter("decelerate, return M0.5", .5, 45, dash)
    loiter("circuit and approach M0.25", .25, 60, field)
    loiter("reserve: one go-around M0.3", .3, 60, field)
    return rows


# ------------------------------------------------------------------- report
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--samples", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.samples < 1:
        ap.error("--samples must be positive")
    out = {}
    e = Engine()
    s = e.dry(1.0, 3048)
    out["calibration"] = dict(npr_static=e.npr0, eta_t=e.eta_t, nozzle_static_mm=1e3 * math.sqrt(4 * e.A8 / math.pi), T4=e.T4d, T5=e.T5d)
    out["dry_M1_10kft"] = s
    out["momentum_only_net"] = s["m9"] * 566 - s["mair"] * s["V"]
    out["throat_capacity"] = {}
    for d_, Tt, g in ((.035, None, GT), (.045, None, GT), (.055, 1800, GW)):
        cap, st = e.capacity(1.0, 3048, d_, Tt, g)
        out["throat_capacity"][f"{d_*1e3:.0f} mm"] = dict(passes=cap, engine_flow=st["m9"])
    out["liner"] = {}
    for dl in (.080, .090, .100, .110, .125, .140):
        w = e.wet(1.0, 3048, 1700, dl)
        out["liner"][f"{dl*1e3:.0f} mm"] = {k: w[k] for k in ("M6", "V6", "T7max", "T7", "net", "d8", "ab_fuel", "pt_heat")}
    out["inlet"] = {}
    for di in (.105, .090, .082, .076):
        ad, ratio, M1 = additive_drag(1.0, 3048, s["mair"], di)
        Ms = subsonic_mach(.93 * math.sqrt(R * T0) / (math.pi / 4 * di ** 2 * P0), GA)
        out["inlet"][f"{di*1e3:.0f} mm"] = dict(additive_N=ad, capture=ratio, lip_mach=M1, static_lip_mach=Ms)
    A_wet = {T7: e.wet(1.05, 3048, T7, .110)["A8"] for T7 in (1500, 1700)}
    out["open_nozzle"] = {f"sized for {T7} K": {f"M{M}": e.open_nozzle(M, h, A) for M, h in ((0, 1500), (.5, 2500), (.88, 3048), (.95, 3048))}
                          for T7, A in A_wet.items()}
    smooth = configs()[1]
    ref = drag(1.05, 3048, smooth.af, DragParams(), 1.05)["total"]
    out["drag_levers_N"] = {k: drag(1.05, 3048, af, DragParams(), 1.05)["total"] - ref for k, af in {
        "wing and tail 3% thick instead of 4/5%": replace(smooth.af, wing_tc=.03, tail_tc=.03),
        "wing area -20%": replace(smooth.af, wing_s=.112, wing_s_exposed=.0826),
        "105 mm lip instead of 82 mm": replace(smooth.af, inlet_d=.105),
        "flat base out to 110 mm": replace(smooth.af, tail_radius=.055),
        "documented body shape": replace(smooth.af, law=Airframe().law, wave_shape=2.7),
        "body 10 mm larger in diameter": smooth_airframe(2.60, .0995, .041, .075, .082, scoop_flow=.015),
        "body 0.3 m longer": smooth_airframe(2.90, .0945, .041, .075, .082, scoop_flow=.015),
    }.items()}
    smooth_wet = configs()[3]
    out["weather"] = {f"{dT:+d} K": monte_carlo(configs()[3], args.samples, args.seed, dT=dT) for dT in (-15, 0, 15)}
    out["reheat_level"] = {}
    for T7 in (1400, 1500, 1600, 1700, 1800):
        out["reheat_level"][T7] = dict(
            mc=monte_carlo(replace(smooth_wet, T7=T7), args.samples, args.seed),
            flight=e.wet(1.05, 3048, T7, .110), static_SL=e.wet(0, 0, T7, .110)["net"])
    thin = replace(smooth.af, wing_tc=.03, tail_tc=.03, wing_s=.112, wing_s_exposed=.0826)
    out["dry_stretch"] = {f"gate M{g[-1]}, {dT:+d} K": monte_carlo(replace(smooth, af=thin), args.samples, args.seed, dT=dT, gate=g)["p_close"]
                          for g in ((.95, .98, 1.0, 1.02), MACH_GATE) for dT in (0, -15)}
    out["configs"] = {}
    for cfg in configs():
        eng = Engine(cfg.spec)
        t = thrust(cfg, eng, 1.05, 3048)
        out["configs"][cfg.name] = dict(
            thrust_M105=t["net"], d8_mm=1e3 * t["d8"],
            drag={M: drag(M, 3048, cfg.af, DragParams(), t["mair"]) for M in (.95, 1.0, 1.02, 1.05, 1.10)},
            thrust={M: thrust(cfg, eng, M, 3048)["net"] for M in (.95, 1.0, 1.02, 1.05, 1.10)},
            mc=monte_carlo(cfg, args.samples, args.seed),
            mission=mission(cfg, eng))
    if args.json:
        print(json.dumps(out, indent=1))
        return 0
    c = out["calibration"]
    print("FLIGHT PERFORMANCE SCREEN - estimates, not qualification (44)")
    print(f"Static calibration: NPR {c['npr_static']:.2f}, implied turbine efficiency {c['eta_t']:.2f}, "
          f"T4 {c['T4']:.0f} K, T5 {c['T5']:.0f} K, exhaust nozzle {c['nozzle_static_mm']:.1f} mm")
    print(f"M1.0 / 3048 m dry: air {s['mair']:.3f} kg/s, corrected {s['corrected_flow']:.3f}, NPR {s['npr']:.2f}, "
          f"T5 {s['T5']:.0f} K, gross {s['gross']:.0f}, ram {s['ram']:.0f}, NET {s['net']:.0f} N, "
          f"fuel {1e3*s['fuel']:.1f} g/s, throat {1e3*s['d8']:.1f} mm")
    print("\nThroats at available turbine-exit pressure:")
    for k, v in out["throat_capacity"].items():
        print(f"  {k}: passes {v['passes']:.2f} of {v['engine_flow']:.2f} kg/s")
    print("\nLiner bore, target 1700 K (M6 = burner inlet Mach before heat):")
    for k, v in out["liner"].items():
        print(f"  {k}: M6 {v['M6']:.2f} ({v['V6']:.0f} m/s), limit {v['T7max']:.0f} K, reaches {v['T7']:.0f} K, "
              f"net {v['net']:.0f} N, nozzle {1e3*v['d8']:.0f} mm, AB fuel {1e3*v['ab_fuel']:.1f} g/s")
    print("\nInlet lip at M1.0:")
    for k, v in out["inlet"].items():
        print(f"  {k}: capture {v['capture']:.2f}, additive drag {v['additive_N']:.0f} N before lip suction, "
              f"lip Mach {v['lip_mach']:.2f} flight / {v['static_lip_mach']:.2f} static")
    print("\nUnlit thrust if the nozzle is FIXED at the reheat size:")
    for k, v in out["open_nozzle"].items():
        print(f"  {k}: " + "; ".join(f"{m} {x['net']:.0f} N (T5 {x['T5']:.0f} K, flow x{x['flow_ratio']:.2f})" for m, x in v.items()))
    print("\nDrag levers at M1.05 against the smooth dry body:")
    for k, v in out["drag_levers_N"].items():
        print(f"  {k:<42} {v:+.0f} N")
    print("\nReheat level, 110 mm bore (share of samples closing to M1.05; worst excess P10/50/90):")
    for k, v in out["reheat_level"].items():
        print(f"  {k} K: {v['mc']['p_close']:.2f}  " + "/".join(f"{x:+.0f}" for x in v["mc"]["worst_excess"])
              + f"  net {v['flight']['net']:.0f} N, nozzle {1e3*v['flight']['d8']:.0f} mm, AB fuel {1e3*v['flight']['ab_fuel']:.1f} g/s, "
              f"static sea level {v['static_SL']:.0f} N")
    print("Weather, 1700 K: " + "; ".join(f"{k} {v['p_close']:.2f} (P10 {v['worst_excess'][0]:+.0f} N)" for k, v in out["weather"].items()))
    print("Dry with 3% sections and 20% less wing: " + "; ".join(f"{k} {v:.2f}" for k, v in out["dry_stretch"].items()))
    for name, v in out["configs"].items():
        print(f"\n== {name} (nozzle {v['d8_mm']:.0f} mm)")
        print("  Mach  thrust  drag  excess")
        for M in v["thrust"]:
            print(f"  {M:.2f}  {v['thrust'][M]:6.0f} {v['drag'][M]['total']:5.0f} {v['thrust'][M]-v['drag'][M]['total']:+7.0f}")
        dd = v["drag"][1.05]
        print("  M1.05 drag: " + ", ".join(f"{k} {x:.0f}" for k, x in dd.items() if k not in ("total", "q")))
        m = v["mc"]
        print(f"  Uncertainty: share of samples closing M0.95-1.05 = {m['p_close']:.2f}; M1.05 thrust P10/50/90 "
              + "/".join(f"{x:.0f}" for x in m["thrust"]) + ", drag " + "/".join(f"{x:.0f}" for x in m["drag"])
              + ", worst excess " + "/".join(f"{x:+.0f}" for x in m["worst_excess"]))
        for r in v["mission"]:
            print(f"    {r['phase']:<52} {r['time_s']:6.1f} s {r['fuel_kg']:.3f} kg  cum {r['total_kg']:.3f}"
                  + ("" if r["ok"] else "  ** CANNOT REACH TARGET **"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
