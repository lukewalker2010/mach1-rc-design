#!/usr/bin/env python3
"""Candidate 110 mm afterburner: dimensions, matching, fuel, flame, cooling.

Single source of dimensions for proposals/propulsion/ab_candidate/ CAD.
PROPOSAL ONLY (46). Correlations are textbook screens; items that only a stand
test can settle are listed in 46. Stdlib only.
Run: python3 tools/ab_candidate.py
"""
import math
from dataclasses import dataclass, replace

if __package__:
    from .flight_performance import (CPA, CPT, GT, GW, R, CycleParams, DragParams, Engine,
                                     atmos, configs, convergent_nozzle, drag, flow_parameter,
                                     heat_in_duct, subsonic_mach)
else:
    from flight_performance import (CPA, CPT, GT, GW, R, CycleParams, DragParams, Engine,
                                    atmos, configs, convergent_nozzle, drag, flow_parameter,
                                    heat_in_duct, subsonic_mach)

SIGMA = 5.67e-8


@dataclass(frozen=True)
class Geometry:
    """Millimetres. z = 0 at the engine turbine-exit flange, +z aft.
    Envelope agreed with the airframe layout (41): 975 mm long, 133 mm clear to
    z = 675, 94 mm outside from z = 805 to the exit. Station = 1625 + z. Dimensions are COLD: the exit moves about 15 mm aft when
    lit (48), so the cold unit is 960 mm long and ends near station 2600 hot."""
    inlet_d: float = 95.0        # ASSUMED turbine-exit duct bore, stock nozzle removed
    diffuser_len: float = 125.0  # diffuser grows to the shell bore; liner starts here
    bore: float = 110.0          # liner inside diameter
    liner_t: float = 0.3         # carries only the cooling pressure drop
    gap: float = 4.0             # turbine-gas cooling annulus
    exit_gap: float = 1.3
    shell_t: float = 0.4
    blanket: float = 4.0
    burner_end: float = 675.0    # start of the convergent closure
    cone_len: float = 130.0      # short cone, then a straight tailpipe beside the tail hubs
    pipe_d: float = 90.0         # tailpipe bore; also the largest throat that fits
    total_len: float = 960.0
    ring_len: float = 36.0       # exchangeable throat ring, socket included
    socket_len: float = 16.0     # parallel part of the ring the liner slides in
    slip_gap: float = 1.0        # radial, cold; also lets the tailpipe cooling gas out
    engage: float = 5.0          # liner inside the socket when cold
    throat_d: float = 88.0
    spray_z: float = 18.0
    gutter_z: float = 122.0      # gutter trailing edge
    gutter_w: float = 15.0       # width across the open end
    gutter_r: float = 31.0       # mean radius of the ring
    gutter_deg: float = 30.0     # included angle (RM E56D10 used 30)
    gutter_t: float = 0.8
    arms: int = 4
    arm_w: float = 6.0
    bars: int = 6
    bar_od: float = 2.5
    holes_per_bar: int = 3
    hole_d: float = 0.33
    cool_rows: int = 24
    cool_per_row: int = 24
    cool_d: float = 2.0
    pipe_rows: int = 4           # film rows in the tailpipe
    pipe_hole_d: float = 1.5

    @property
    def shell_id(self):
        return self.bore + 2 * (self.liner_t + self.gap)

    @property
    def shell_od(self):
        return self.shell_id + 2 * self.shell_t

    @property
    def envelope(self):
        return self.shell_od + 2 * self.blanket

    @property
    def exit_od(self):
        return self.pipe_d + 2 * (self.liner_t + self.exit_gap + self.shell_t)

    @property
    def neck_z(self):
        return self.burner_end + self.cone_len

    @property
    def burner_len(self):
        return self.total_len - self.gutter_z

    def diffuser_d(self, z):
        return self.inlet_d + (self.shell_id - self.inlet_d) * z / self.diffuser_len

    @property
    def gutter_len(self):
        return self.gutter_w / 2 / math.tan(math.radians(self.gutter_deg / 2))

    @property
    def blockage(self):
        D = self.diffuser_d(self.gutter_z)
        ring = 2 * math.pi * self.gutter_r * self.gutter_w
        outer = D / 2 - (self.gutter_r + self.gutter_w / 2)
        return (ring + self.arms * self.arm_w * outer) / (math.pi / 4 * D ** 2)


G = Geometry()


# ------------------------------------------------ engine + fixed nozzle match
def match(e, M, alt, T7, throat_d=G.throat_d, flow_limit=1.05, eta=.80, dT=0.0, bore=G.bore):
    """Engine at max rpm behind a FIXED throat. T7=None is unlit.

    flow_limit caps airflow at that multiple of the normal matched value,
    because the compressor choke line is unpublished. Returns T4 ratio > 1 when the
    throat is too small for the heat added (surge / over-temperature side)."""
    s = e.core(M, alt, dT)
    A = math.pi / 4 * (throat_d / 1e3) ** 2
    A6 = math.pi / 4 * (bore / 1e3) ** 2
    dTc = e.dTc0 * s["rpm"] ** 2
    p4max = s["pt2"] * s["pr"] * e.c.burner_pt

    def at(T4):
        m4 = min(e.kngv * p4max / math.sqrt(T4), flow_limit * s["m9"])
        p4 = m4 * math.sqrt(T4) / e.kngv
        T5 = T4 - dTc * CPA / CPT * s["mair"] / s["m9"]
        x = 1 - (1 - T5 / T4) / e.eta_t
        if x <= .05:
            return None
        p6 = p4 * x ** (GT / (GT - 1)) * (1 - e.c.ab_cold_loss)
        if p6 <= s["pa"] * 1.001:
            return None
        mf, g, Tt = 0.0, GT, T5
        if T7 and T7 > T5:
            M6 = subsonic_mach(m4 * math.sqrt(R * T5) / (A6 * p6), GT)
            h = M6 and heat_in_duct(M6, T7 / T5, GW)
            if not h:
                return None
            p6 *= h[1]
            mf = m4 * 1280. * (T7 - T5) / (eta * 43e6 - 1280. * (T7 - 298.15))
            g, Tt = GW, T7
            if p6 <= s["pa"]:
                return None
        need, Fg, _, _ = convergent_nozzle(m4 + mf, p6, Tt, s["pa"], g, e.c.cv)
        return dict(T4=T4, T5=T5, p6=p6, m9=m4, ab_fuel=mf, area=need, gross=Fg)
    lo, hi = .55 * e.T4d, 1.35 * e.T4d
    for _ in range(50):
        mid = (lo + hi) / 2
        r = at(mid)
        lo, hi = (mid, hi) if r is None or r["area"] > A else (lo, mid)
    r = at(hi)
    if r is None:
        raise ValueError("no matched operating point")
    fuel = e.kfuel * r["m9"] * CPT * (r["T4"] - s["Tt2"] - dTc)
    r.update(net=r["gross"] - (r["m9"] - fuel) * s["V"], fuel=fuel, T7=T7 or r["T5"],
             T4_ratio=r["T4"] / (e.T4d * s["rpm"] ** 2), flow_ratio=r["m9"] / s["m9"],
             mair=r["m9"] - fuel)
    return r


def light_up_run(e, af, T7=1700., light=0.60, target=1.05, alt=3048., flow_limit=1.05, dt=.05):
    """Level run from M0.5 with the fixed throat, unlit then lit."""
    M, t, f, m = .5, 0.0, 0.0, af.mass - .9
    a = atmos(alt)[3]
    least = {"unlit": 1e9, "lit": 1e9}
    while M < target and t < 120:
        lit = M >= light
        r = match(e, M, alt, T7 if lit else None, flow_limit=flow_limit)
        ex = r["net"] - drag(M, alt, af, DragParams(), r["mair"])["total"]
        k = "lit" if lit else "unlit"
        least[k] = min(least[k], ex)
        if ex <= 0:
            return dict(ok=False, stall=M, time=t, fuel=f, least=least)
        M += ex / m / a * dt
        t += dt
        f += (r["fuel"] + r["ab_fuel"]) * dt
    return dict(ok=M >= target, stall=M, time=t, fuel=f, least=least)


# ------------------------------------------------------------- flame holding
def stability_loading(V, p_bar, w_mm, T):
    """Relative bluff-body loading V/(p^0.95 w^0.85 T^1.5), DeZubay-type
    exponents. Only RATIOS between cases are used; lower is easier to hold."""
    return V / (p_bar ** .95 * w_mm ** .85 * (T / 1000) ** 1.5)


PSF = 47.88e-5      # bar
REFERENCES = [      # speed m/s, pressure bar, gutter mm, K, observed
    ("NACA RM E56D10, 2700 psf", 190.5, 2700 * PSF, 38.1, 944, "95% efficiency"),
    ("NACA RM E56D10, 1200 psf", 190.5, 1200 * PSF, 38.1, 944, "90%"),
    ("NACA RM E56D10, 800 psf", 190.5, 800 * PSF, 38.1, 944, "80-82%"),
]


def droplet_life_ms(d_um, K_mm2_s):
    return (d_um / 1e3) ** 2 / K_mm2_s * 1e3


# ----------------------------------------------------------------- injection
def injection(mf, dp_bar=4.0, cd=.65, rho=800., g=G):
    """Flow capacity and jet behaviour of the plain orifices."""
    n = g.bars * g.holes_per_bar
    A = n * math.pi / 4 * (g.hole_d / 1e3) ** 2
    need = mf / (cd * A)
    return dict(holes=n, capacity=cd * A * math.sqrt(2 * rho * dp_bar * 1e5),
                dp_needed_bar=need ** 2 / (2 * rho) / 1e5)


# ------------------------------------------------------------------- cooling
def liner(Tg, T5, mdot, mcool, eta_film, g=G, eps_g=.25, eps_w=.8):
    """Steady liner and shell metal temperatures. Coolant is TURBINE GAS at T5
    drawn into the annulus, because ram air is below duct pressure. Blanket
    k is 0.10 W/mK (hot value). Uncertain: film, gas emissivity, h (+/-30%)."""
    D, gap = g.bore / 1e3, g.gap / 1e3
    Re = 4 * mdot / (math.pi * D * 5.5e-5)
    hg = .023 * Re ** .8 * .7 ** .4 * .10 / D
    Aa = math.pi * (D + 2 * g.liner_t / 1e3 + gap) * gap
    Rea = mcool / Aa * 2 * gap / 4.4e-5
    ha = .023 * Rea ** .8 * .7 ** .4 * .075 / (2 * gap)
    Taw = Tg - eta_film * (Tg - T5)
    eff = 1 / (2 / eps_w - 1)

    def shell(Tw):
        lo, hi = 300., Tw + 1
        for _ in range(60):
            Ts = (lo + hi) / 2
            q = ha * (T5 - Ts) + eff * SIGMA * (Tw ** 4 - Ts ** 4) - .10 / (g.blanket / 1e3) * (Ts - 400)
            lo, hi = (Ts, hi) if q > 0 else (lo, Ts)
        return Ts
    lo, hi = T5 - 200, Tg
    for _ in range(60):
        Tw = (lo + hi) / 2
        Ts = shell(Tw)
        q = hg * (Taw - Tw) + eps_g * SIGMA * (Tg ** 4 - Tw ** 4) - ha * (Tw - T5) - eff * SIGMA * (Tw ** 4 - Ts ** 4)
        lo, hi = (Tw, hi) if q > 0 else (lo, Tw)
    return dict(liner=Tw, shell=Ts, hg=hg, ha=ha)


def skin(Ts, air_kg_s, blanket_mm=G.blanket, k=.10, g=G, Tair=322., gap_mm=3.0):
    """Tail skin at the aft end: shell -> blanket -> ram-air gap -> skin.
    Outer skin face sheds heat to the M1 boundary layer (recovery ~316 K)."""
    r, L = g.shell_od / 2e3 + blanket_mm / 1e3, g.total_len / 1e3
    area = 2 * math.pi * r * L
    Aa = 2 * math.pi * r * gap_mm / 1e3
    h = .023 * (air_kg_s / Aa * 2 * gap_mm / 1e3 / 2.2e-5) ** .8 * .87 * .030 / (2 * gap_mm / 1e3)
    T, n = Tair, 60
    for _ in range(n):
        lo, hi = T, Ts
        for _ in range(50):            # blanket outer face
            Tb = (lo + hi) / 2
            Tsk = _skin_node(Tb, T, h)
            q = k / (blanket_mm / 1e3) * (Ts - Tb) - h * (Tb - T) - .7 * SIGMA * (Tb ** 4 - Tsk ** 4)
            lo, hi = (Tb, hi) if q > 0 else (lo, Tb)
        T += (h * (Tb - T) + h * (Tsk - T)) * area / n / (air_kg_s * 1005)
    return dict(blanket_face=Tb, skin=Tsk, air_out=T, heat_W=air_kg_s * 1005 * (T - Tair))


def _skin_node(Tb, T, h, h_out=300., Tr=316.):
    lo, hi = 250., Tb + 1
    for _ in range(40):
        s = (lo + hi) / 2
        q = h * (T - s) + .7 * SIGMA * (Tb ** 4 - s ** 4) - h_out * (s - Tr)
        lo, hi = (s, hi) if q > 0 else (lo, s)
    return s


def liner_buckling_margin(p6=2.0e5, dp_frac=.025, E=1.3e11, knock=.5, g=G):
    """Annulus pressure exceeds core pressure, so the liner can buckle inwards.
    Short-cylinder elastic formula, assumed hot modulus and knockdown."""
    t, D, L = g.liner_t / 1e3, g.bore / 1e3, (g.burner_end - g.diffuser_len) / 1e3
    pcr = 2.6 * E * (t / D) ** 2.5 / (L / D - .45 * math.sqrt(t / D)) * knock
    return pcr / (dp_frac * p6)


def tailpipe(T7=1700., T5=1118., p6=1.95e5, w=1.1, cd=.62, slip=.6, eta_film=.35, h_scale=1.0, g=G):
    """Wall of the straight tailpipe. Annulus gas leaves through film rows in
    the pipe and the slip joint at the ring; both see a near-choked pressure ratio.
    eta_film is ASSUMED; 0 is no film. slip is the hot radial gap, mm (48). Returns K, kg/s and the pipe's friction loss as a
    fraction of total pressure with the design throat behind it."""
    r, L = g.pipe_d / 2e3, (g.total_len - g.ring_len - g.neck_z) / 1e3
    choked = cd * p6 * flow_parameter(1.0, GT) / math.sqrt(R * T5)
    slots = choked * math.pi * (g.pipe_d + 2 * g.liner_t + slip) * slip * 1e-6
    film = choked * g.pipe_rows * g.cool_per_row * math.pi / 4 * (g.pipe_hole_d / 1e3) ** 2
    m = slots + film / 2       # mean over the pipe length
    gap = math.pi * ((g.exit_od / 2 - g.shell_t) ** 2 - (g.pipe_d / 2 + g.liner_t) ** 2) * 1e-6
    mu, k, Pr = 4.5e-5, .075, .7

    def h(flux, D):
        return .023 * (flux * D / mu) ** .8 * Pr ** .4 * k / D
    hg = h_scale * h(w / (math.pi * r * r), 2 * r)
    ha = h(m / gap, 2 * g.exit_gap / 1e3)
    Tg, Tc, A = T7 - eta_film * (T7 - T5), T5, 2 * math.pi * r * L
    for _ in range(50):        # downstream end, where the annulus gas is hottest
        Tw = (hg * Tg + ha * Tc) / (hg + ha)
        Tc = T5 + hg * A * (Tg - Tw) / (m * 1150.)
    M = subsonic_mach(flow_parameter(1.0, GW) * (g.throat_d / g.pipe_d) ** 2, GW) or 1.0
    return dict(wall=Tw, slots=slots, film=film, loss=.5 * GW * M * M * 4 * .004 * L / (2 * r))


def cooling_holes(mcool, p6=2.0e5, T5=1118., dp_frac=.025, d_mm=2.0, cd=.62):
    """Liner holes needed to pass the annulus flow at the available drop."""
    rho = p6 / (R * T5)
    per = cd * math.pi / 4 * (d_mm / 1e3) ** 2 * math.sqrt(2 * rho * dp_frac * p6)
    return mcool / per, per


def main():
    e, g = Engine(), G
    print("CANDIDATE 110 mm AFTERBURNER - proposal, no hardware evidence (46)")
    print(f"  length {g.total_len:.0f} mm, station 1625-2600, shell OD {g.shell_od:.0f}, clear diameter with blanket {g.envelope:.0f}, "
          f"exit OD {g.exit_od:.0f}, flame length {g.burner_len:.0f} mm, blockage {100*g.blockage:.0f}%")
    m = match(e, 1.05, 3048, 1700)
    print("\n[1] FIXED THROAT, engine at max rpm (flow cap 1.05 / 1.15 of normal)")
    for M, h in ((0, 0), (0, 1500), (.5, 2500), (.6, 3048), (.8, 3048)):
        a, b = (match(e, M, h, None, flow_limit=x) for x in (1.05, 1.15))
        d = drag(M, h, configs()[3].af, mdot=a["mair"])["total"] if M else 0
        print(f"  unlit M{M:.2f} {h:4d} m: net {a['net']:.0f} / {b['net']:.0f} N, drag {d:.0f} N, T5 {a['T5']:.0f} / {b['T5']:.0f} K")
    for T7 in (1300, 1500, 1600, 1700, 1800):
        r = match(e, 1.05, 3048, T7)
        print(f"  lit {T7} K, M1.05: net {r['net']:.0f} N, T4 x{r['T4_ratio']:.3f}, flow x{r['flow_ratio']:.2f}, AB fuel {1e3*r['ab_fuel']:.1f} g/s"
              + ("   TOO MUCH HEAT: engine over-temperature" if r["T4_ratio"] > 1.02 else ""))
    for fl in (1.0, 1.05, 1.15):
        r = light_up_run(e, replace(configs()[3].af, mass=20.0), flow_limit=fl)
        print(f"  run M0.5 to 1.05, light at M0.60, flow cap {fl:.2f}: "
              + (f"{r['time']:.0f} s, {r['fuel']:.2f} kg, least spare unlit {r['least']['unlit']:.0f} N, lit {r['least']['lit']:.0f} N"
                 if r["ok"] else f"STALLS at M{r['stall']:.2f}"))
    def approach(x):
        """Gutter approach Mach, m/s, bar at a matched state."""
        D = g.diffuser_d(g.gutter_z) / 1e3
        M6 = subsonic_mach(x["m9"] * math.sqrt(R * x["T5"]) / (math.pi / 4 * D * D * x["p6"]), GT)
        return M6, M6 * math.sqrt(GT * R * x["T5"] / (1 + (GT - 1) / 2 * M6 * M6)), x["p6"] / 1e5
    M6, V6, p = approach(m)
    print(f"\n[2] FLAME: gutter approach M{M6:.2f}, {V6:.0f} m/s, {p:.2f} bar, {m['T5']:.0f} K, gutter {g.gutter_w:.0f} mm")
    ours = stability_loading(V6, p, g.gutter_w, m["T5"])
    for name, V, pb, w, T, note in REFERENCES:
        print(f"  loading vs {name} ({note}): x{ours/stability_loading(V, pb, w, T):.2f}")
    print(f"  loading vs same gutter at 1000 K turbine gas: x{ours/stability_loading(V6*math.sqrt(1000/m['T5']), p, g.gutter_w, 1000):.2f}")
    print("  LIGHT-UP states behind the open throat (loading against RM E56D10 at 800 psf):")
    for M, h in ((0, 0), (0, 1500), (.5, 3048), (.6, 3048), (.8, 3048)):
        x = match(e, M, h, None)
        _, Vx, px = approach(x)
        print(f"    M{M:.1f} {h:4d} m: {Vx:.0f} m/s, {px:.2f} bar, {x['T5']:.0f} K, loading x"
              f"{stability_loading(Vx, px, g.gutter_w, x['T5'])/stability_loading(*REFERENCES[2][1:5]):.2f}")
    ref_t = 57 * .0254 / 190.5 * 1e3
    print(f"  unlit transit of burner {g.burner_len/V6:.1f} ms x {p:.2f} bar = {g.burner_len/V6*p:.1f} ms.bar; "
          f"RM E56D10: {ref_t*800*PSF:.1f} (80-82%), {ref_t*1200*PSF:.1f} (90%), {ref_t*2700*PSF:.1f} (95%)")
    gap_max = max(g.gutter_r - g.gutter_w / 2, g.shell_id / 2 - g.gutter_r - g.gutter_w / 2)
    print(f"  widest unburnt gap {gap_max:.0f} mm: flame must spread at {math.degrees(math.atan(gap_max/g.burner_len)):.1f} deg half-angle")
    mix = (g.gutter_z - g.spray_z) / 1e3 / 1.15 / V6 * 1e3
    print(f"  spray to gutter {g.gutter_z-g.spray_z:.0f} mm = {mix:.2f} ms; droplet life at K 0.4-0.8 mm2/s: "
          + "; ".join(f"{d} um {droplet_life_ms(d,.8):.1f}-{droplet_life_ms(d,.4):.1f} ms" for d in (25, 40, 60)))
    print("\n[3] INJECTION")
    for mf in (.0165, .025, .034):
        i = injection(mf)
        print(f"  {1e3*mf:.1f} g/s through {i['holes']} x {g.hole_d} mm: {i['dp_needed_bar']:.1f} bar drop, pump {i['dp_needed_bar']+p-atmos(3048)[1]/1e5+.5:.1f} bar gauge")
    print("\n[4] COOLING (turbine gas in the annulus)")
    ram = atmos(3048)[1] * 1.2 ** 3.5 * .96 / 1e5
    print(f"  ram air total {ram:.2f} bar < duct {p:.2f} bar: ram air cannot film-cool the liner")
    for frac in (.06, .10):
        n, per = cooling_holes(frac * m["m9"], d_mm=g.cool_d)
        for ef in (.3, .6):
            c = liner(1700, m["T5"], m["m9"], frac * m["m9"], ef)
            hoop = (p * 1e5 - 6e4) * g.shell_id / 2 / g.shell_t / 1e6
            print(f"  {100*frac:.0f}% flow, film {ef:.1f}: liner {c['liner']:.0f} K, shell {c['shell']:.0f} K, shell hoop {hoop:.0f} MPa, {n:.0f} x 2 mm holes")
    print(f"  schedule {g.cool_rows} x {g.cool_per_row} = {g.cool_rows*g.cool_per_row} holes = {100*g.cool_rows*g.cool_per_row/cooling_holes(m['m9'], d_mm=g.cool_d)[0]:.1f}% of engine flow at 2.5% pressure drop")
    print(f"  liner inward-buckling margin at that drop: x{liner_buckling_margin():.1f} (assumed hot modulus, 0.5 knockdown)")
    u = match(e, .5, 3048, None)
    c = liner(u["T5"], u["T5"], u["m9"], .08 * u["m9"], 0)
    print(f"  unlit cruise M0.5: shell {c['shell']:.0f} K")
    for T7 in (1700, 1800):
        w = [tailpipe(T7, m["T5"], eta_film=ef, h_scale=hs)["wall"] for ef, hs in ((.45, 1), (.35, 1), (.25, 1.3), (0, 1))]
        print(f"  tailpipe wall at {T7} K: {w[0]:.0f} / {w[1]:.0f} / {w[2]:.0f} K good, nominal, poor film; {w[3]:.0f} K with none")
    q = tailpipe()
    print(f"  tailpipe cooling {1e3*q['slots']:.0f} g/s through the slip joint, {1e3*q['film']:.0f} g/s through film rows; friction loss {100*q['loss']:.1f}% of total pressure")
    c = liner(1700, m["T5"], m["m9"], .08 * m["m9"], .45)
    for air in (.015, .033, .06):
        for b in (4., 8.):
            s = skin(c["shell"], air, b)
            print(f"  tail skin, {1e3*air:.0f} g/s ram air, {b:.0f} mm blanket: skin {s['skin']:.0f} K, blanket face {s['blanket_face']:.0f} K, air out {s['air_out']:.0f} K, heat {s['heat_W']/1e3:.1f} kW")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
