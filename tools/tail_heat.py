#!/usr/bin/env python3
"""Heat at the tail: burner shell, insulation, skin, pivots, rods and drogue,
lit, unlit and soaking after shutdown, plus the heat growth the joints must
take. Screening estimate for the 110 mm burner (46) in layout 41. Write-up: 48.

Radial nodes in each axial cell: liner, shell, three insulation layers with a
foil face, skin; ventilation air marches aft. Stdlib only.
Run: python3 tools/tail_heat.py
"""
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

if __package__:
    from .ab_candidate import G, SIGMA
else:
    from ab_candidate import G, SIGMA

SNAPSHOT = Path(__file__).resolve().parents[1] / "proposals/propulsion/layout_snapshot.json"
STATION = 1625.0      # body station of the engine flange, mm
SKIN_T = .4           # mm titanium aft of the engine (41)

# Sources are listed in 48. Temperatures in K here.
TI_MAX = 672.         # 6Al-4V, 750 F, Rolled Alloys data sheet
EPOXY_MAX = 394.      # 121 C, HexPly 8552 data sheet
GRAPHITE_MAX = 673.   # 400 C in air, Graphalloy
KEVLAR_MAX = 422.     # 149 C, lower end of DuPont's long-term range in air
STEEL_MAX = 589.      # 17-4PH, 316 C, Cleveland-Cliffs
MELT_625 = 1563.      # 1290 C, start of the 625 melting range

# Mean expansion of 625 from 20 C, 1e-6/K (High Temp Metals table)
ALPHA_625 = [(477, 13.1), (589, 13.5), (700, 13.9), (811, 14.4), (922, 15.1), (1033, 15.7), (1144, 16.6), (1255, 17.3)]
ALPHA_TI = 9.7e-6     # 5.4e-6 per F, Rolled Alloys
K_MICRO = [(473, .025), (673, .029), (873, .035), (1073, .044)]   # Microtherm Slatted 1000R


def interp(x, table):
    if x <= table[0][0]:
        return table[0][1]
    for (a, ya), (b, yb) in zip(table, table[1:]):
        if x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)
    (a, ya), (b, yb) = table[-2:]
    return yb + (yb - ya) * (x - b) / (b - a)


def growth_625(T):
    """Free strain of Inconel 625 from 20 C."""
    return interp(T, ALPHA_625) * 1e-6 * (T - 293.)


@dataclass(frozen=True)
class Shield:
    """Insulation thickness (mm) on the burner section and behind the cone."""
    burner: float = 3.0
    tail: float = 3.0
    foil: float = .05          # mm, 625 foil on the outside
    eps_foil: float = .30      # bright 625 is 0.13-0.23 spectral at 873 K; ASSUMED allowance
    k_scale: float = 1.0


OLD = Shield(burner=4.0, tail=0.0, foil=0.0, eps_foil=.8, k_scale=3.0)   # 46: 4 mm at about 0.10 W/mK


@dataclass(frozen=True)
class Phase:
    """One operating state. vent in kg/s; h_out, Tr are the outside air."""
    name: str
    secs: float
    T7: float          # core gas behind the flameholder
    T5: float          # turbine exit gas
    flow: float        # share of full engine flow; 0 = stopped
    vent: float
    h_out: float
    Tr: float
    Tair: float


HOT, LIT_T5 = 303., 1118.
SORTIE = [
    Phase("start and checks", 45, 800, 800, .30, .003, 12, HOT, HOT),
    Phase("take-off run", 6, 868, 868, 1.0, .006, 90, HOT, HOT),
    Phase("climb", 21, 817, 817, .95, .015, 220, 296, 296),
    Phase("position", 40, 780, 780, .70, .015, 220, 281, 281),
    Phase("accelerate, unlit", 9, 799, 799, .95, .018, 250, 285, 285),
    Phase("lit", 20, 1700, LIT_T5, 1.0, .033, 360, 322, 322),
    Phase("return", 45, 780, 780, .60, .015, 220, 281, 281),
    Phase("circuit and approach", 60, 750, 750, .35, .008, 130, 298, 298),
    Phase("go-around", 60, 760, 760, .40, .008, 130, 298, 298),
]
SOAK = Phase("soak after shutdown", 1500, 0, 0, 0., 0., 10, HOT, HOT)


def body_inner():
    raw = json.loads(SNAPSHOT.read_text())
    r, step = raw["cases"]["layout"]["radius_m"], raw["step_m"] * 1e3

    def f(x):
        i = min(int(x / step), len(r) - 2)
        t = min(x / step - i, 1.0)
        return 1e3 * (r[i] + t * (r[i + 1] - r[i])) - SKIN_T
    return f


INNER = body_inner()


def shell_r(z, g=G):
    """Outside radius of the shell, mm."""
    r0, r1 = g.shell_od / 2, g.exit_od / 2
    return r0 + (r1 - r0) * min(1., max(0., (z - g.burner_end) / g.cone_len))


def simulate(phases, sh=Shield(), covered=False, dz=40., dt=.25, record=None, g=G):
    """March all cells through the phases. covered=True removes outside
    cooling of the skin (under the drogue housing or shoe) behind the cone.
    Returns a list of dicts per cell with peak and end temperatures."""
    n = round((g.total_len - g.diffuser_len) / dz)
    cells = []
    for i in range(n):
        z = g.diffuser_len + (i + .5) * dz
        tail = z > g.neck_z - 25
        t_ins = (sh.tail if tail else sh.burner)
        rs = shell_r(z)
        rf, rk = rs + t_ins + sh.foil, INNER(STATION + z)
        cells.append(dict(z=z, tail=tail, t=t_ins / 1e3, rs=rs / 1e3, rf=rf / 1e3, rk=rk / 1e3, gap=(rk - rf) / 1e3,
                          rl=(rs - g.shell_t - (g.exit_gap if z > g.neck_z else g.gap)) / 1e3,
                          T=[HOT] * 6, peak=[HOT] * 6, when=[""] * 6, air=HOT, air_peak=HOT))
    rho_ins, cp_ins, clock = 240., 1000., 0.0
    for ph in phases:
        steps = max(1, round(ph.secs / dt))
        for s in range(steps):
            air = ph.Tair
            for c in cells:
                L, S, a, b, F, K = c["T"]
                # gas side: tube flow, scaled from the lit design point in 46
                hg = 340. * ph.flow ** .8 * (.055 / c["rl"]) ** 1.8
                ha = 310. * ph.flow ** .8
                film = .35 if ph.T7 > ph.T5 else 0.
                Tg = ph.T7 - film * (ph.T7 - ph.T5)
                flame = .25 * SIGMA * (ph.T7 ** 4 - L ** 4) if ph.T7 > ph.T5 else 0.
                qLS = .667 * SIGMA * (L ** 4 - S ** 4)
                still = 0. if ph.flow else 8.
                dL = hg * (Tg - L) + flame + ha * (ph.T5 - L) - qLS - still * (L - S)
                dS = ha * (ph.T5 - S) + qLS + still * (L - S)
                # outside: air in the gap, radiation from the face to the skin
                Dh = 2 * c["gap"]
                area = math.pi * (c["rk"] ** 2 - c["rf"] ** 2)
                Re = ph.vent / area * Dh / 2.4e-5
                h = max(4.0, .030 / Dh * max(5., .023 * Re ** .8 * .87)) if ph.vent else max(4.0, .035 / c["gap"])
                hc = h if ph.vent else h / 2
                eo = (.8 if c["t"] == 0 else sh.eps_foil)
                eff = 1 / (1 / eo + c["rf"] / c["rk"] * (1 / .4 - 1))
                face = S if c["t"] == 0 else F
                rad = eff * SIGMA * (face ** 4 - K ** 4)
                Ta = air if ph.vent else (face + K) / 2
                out = hc * (face - Ta) if ph.vent else hc * (face - K)
                skin_in = hc * (Ta - K) if ph.vent else out
                h_out = (3. if covered and c["tail"] else ph.h_out)
                h_rad = 4 * .4 * SIGMA * ((K + ph.Tr) / 2) ** 3
                Cl, Cs = 8440 * .0003 * 560, 8440 * .0004 * 560
                if c["t"] == 0:
                    dS -= rad + out
                    F2 = S
                else:
                    m, C = c["t"] / 3, rho_ins * cp_ins * c["t"] / 3
                    k = lambda T: interp(T, K_MICRO) * sh.k_scale
                    q0, q1 = k((S + a) / 2) / (m / 2) * (S - a), k((a + b) / 2) / m * (a - b)
                    q2 = k((b + F) / 2) / (m / 2 + m / 2) * (b - F)
                    dS -= q0
                    a2 = a + dt * (q0 - q1) / C
                    b2 = b + dt * (q1 - q2) / C
                    F2 = F + dt * (q2 - rad - out) / (C + 8440 * sh.foil / 1e3 * 500 + 1.)
                    a, b = a2, b2
                r = c["rf"] / c["rk"]
                K2 = K + dt * ((rad * r + skin_in) - (h_out + h_rad) * (K - ph.Tr)) / (4430 * SKIN_T / 1e3 * 560)
                if ph.vent:
                    A1, A2 = 2 * math.pi * c["rf"] * dz / 1e3, 2 * math.pi * c["rk"] * dz / 1e3
                    air += (hc * (face - air) * A1 - hc * (air - K) * A2) / (ph.vent * 1005)
                    c["air"] = air
                else:
                    c["air"] = (face + K) / 2
                c["T"] = [L + dt * dL / Cl, S + dt * dS / Cs, a, b, F2, K2]
                for j, T in enumerate(c["T"]):
                    if T > c["peak"][j]:
                        c["peak"][j], c["when"][j] = T, ph.name
                c["air_peak"] = max(c["air_peak"], c["air"])
            clock += dt
            if record is not None and (s % max(1, round(1 / dt)) == 0):
                record.append((clock, ph.name, [list(c["T"]) for c in cells], [c["air"] for c in cells]))
    return cells


def near(cells, station):
    return min(cells, key=lambda c: abs(c["z"] + STATION - station))


def growth(record, dz=40., g=G):
    """Free growth of liner and shell (mm) aft of the diffuser through time,
    with the diffuser taken at the shell temperature of the first cell."""
    out = []
    for t, name, T, _ in record:
        d = g.diffuser_len * growth_625(T[0][1])
        out.append((t, name, d + dz * sum(growth_625(x[0]) for x in T), d + dz * sum(growth_625(x[1]) for x in T)))
    return out


def rod(air, face, skin, eps=.4, h=30.):
    """Steady temperature of a thin rod between the hot face and the skin."""
    lo, hi = 250., max(face, air) + 1
    for _ in range(50):
        T = (lo + hi) / 2
        q = h * (air - T) + eps * SIGMA * (.5 * face ** 4 + .5 * skin ** 4 - T ** 4)
        lo, hi = (T, hi) if q > 0 else (lo, T)
    return T


def mass(sh=Shield(), g=G):
    """Insulation and foil, kg, from the diffuser to the throat ring."""
    m = 0.
    for i in range(200):
        z = g.diffuser_len + (i + .5) * (g.total_len - g.ring_len - g.diffuser_len) / 200
        t = sh.tail if z > g.neck_z - 25 else sh.burner
        dA = 2 * math.pi * shell_r(z) / 1e3 * (g.total_len - g.ring_len - g.diffuser_len) / 200e3
        m += dA * (t / 1e3 * 240 + sh.foil / 1e3 * 8440)
    return m


GROUND = [Phase("idle", 45, 800, 800, .30, .0, 8, HOT, HOT), Phase("full, unlit", 10, 868, 868, 1.0, .0, 8, HOT, HOT),
          Phase("lit", 20, 1700, LIT_T5, 1.0, .0, 8, HOT, HOT)]
STATIONS = ((1800, "burner"), (2300, "cone start"), (2414, "pivot"), (2550, "drogue and shoe"))


def engine_skin(case, h_out, Tr, vent=0., shield=True, gap=.0055, r=.0875):
    """Steady skin temperature beside the engine for an ASSUMED case
    temperature; shield is one 0.05 mm bright foil in the gap."""
    A = 2 * math.pi * (r + gap / 2) * gap
    h = max(4., .03 / (2 * gap) * max(5., .023 * (vent / A * 2 * gap / 2.4e-5) ** .8 * .87))
    res = 1 / .8 + 1 / .85 - 1 + ((2 / .3 - 1) if shield else 0)
    lo, hi = 250., case
    for _ in range(60):
        T = (lo + hi) / 2
        q = SIGMA * (case ** 4 - T ** 4) / res - (h_out + 5) * (T - Tr)
        q += h * (Tr + 20 - T) if vent else .035 / gap * (case - T) / (2 if shield else 1)
        lo, hi = (T, hi) if q > 0 else (lo, T)
    return T


def spindle_run_out(T_hub, limit=EPOXY_MAX, T_air=HOT, d=.010, k=20., h=25.):
    """Length of 17-4PH spindle, mm, before it cools below limit (long fin)."""
    if T_hub <= limit:
        return 0.
    return 1e3 * math.sqrt(k * d / (4 * h)) * math.log((T_hub - T_air) / (limit - T_air))


def rod_growth(record, end=2400., dz=40., horn=25.):
    """Rod growth minus skin growth between the flange and the pivot, as
    (time, phase, hottest rod K, mm, degrees of tail) for each record."""
    out = []
    for t, name, T, air in record:
        g = hot = 0.
        for i, (a, x) in enumerate(zip(air, T)):
            if STATION + G.diffuser_len + (i + .5) * dz < end:
                R = rod(a, x[4], x[5])
                hot = max(hot, R)
                g += dz * ALPHA_TI * (R - x[5])
        out.append((t, name, hot, g, math.degrees(g / horn)))
    return out


def clearance(aft=12., radial=.8, boss=6.):
    """Smallest gap, mm, from hot insulation to the sunk pivot boss (41)."""
    return min(INNER(STATION + z) - boss - (shell_r(z - aft) + radial + .1 + Shield().tail + Shield().foil) for z in range(774, 805, 2))


AL_SOLIDUS, AL_LIQUIDUS = 923., 933.   # 1350 aluminium, 650 to 660 C


def loop_wire(gas, start=670., h=2000., d=.0005):
    """Seconds for a bare aluminium wire in a gas jet to reach melting, and to
    melt through. h is an ASSUMED jet coefficient, not a measured one."""
    rho, cp, latent = 2703., 900., 4.0e5
    warm = rho * cp * d / (4 * h) * math.log((gas - start) / (gas - AL_SOLIDUS))
    return warm, warm + rho * latent * d / (4 * h * (gas - AL_LIQUIDUS))


def skin_overheat(gas, start=320., h=2000., t=SKIN_T / 1e3):
    """Seconds for the titanium skin to pass its limit in the same jet."""
    return 4430. * 560. * t / h * math.log((gas - start) / (gas - TI_MAX))


def loop_run(pitch=40.):
    """Length of the loop in metres: spiral 1750 to 2370, two straight runs
    past the pivots, spiral 2450 to 2540, and a straight return."""
    turn = lambda x: 2 * math.pi * (shell_r(x - STATION) + 3.05 + .7) / 1e3
    fwd = (2370 - 1750) / pitch * turn(1900.)
    aft = (2540 - 2450) / pitch * turn(2500.)
    return fwd + aft + .08 + (2540 - 1750) / 1e3


def show(label, cells):
    print(f"\n{label}\n  station             liner  shell   face   skin    air   skin peak in")
    for x, n in STATIONS:
        c = near(cells, x)
        p = c["peak"]
        print(f"  {x} {n:<16}{p[0]:5.0f}  {p[1]:5.0f}  {(p[1] if c['t'] == 0 else p[4]):5.0f}  {p[5]:5.0f}  {c['air_peak']:5.0f}   {c['when'][5]}, gap {1e3*c['gap']:.1f} mm")


def main():
    print("TAIL HEAT, 110 mm burner in layout 41 - screening estimate, no test data (48). Peak temperatures, K")
    new = Shield()
    show("46 as drawn: 4 mm blanket, bare behind the cone; sortie, then soak", simulate(SORTIE + [SOAK], OLD))
    rec = []
    show("3 mm microporous to the throat ring; sortie, then soak", simulate(SORTIE + [SOAK], new, record=rec))
    show("same, skin covered by drogue housing or shoe", simulate(SORTIE + [SOAK], new, covered=True))
    lit_stop = [p for p in SORTIE[:6]] + [SOAK]
    show("same, uncovered, stopped dead straight after the burn", simulate(lit_stop, new))
    show("ground run 20 s lit, no blower, then soak", simulate(GROUND + [SOAK], new))
    blow = [replace(p, vent=.033) for p in GROUND]
    show("ground run 20 s lit with 33 g/s blower, blower kept on 3 min", simulate(blow + [replace(SOAK, vent=.033, secs=180), SOAK], new))
    show("worst insulation: conductivity x1.5 and dull foil, skin covered", simulate(SORTIE + [SOAK], Shield(k_scale=1.5, eps_foil=.8), covered=True))
    show("flight only, skin covered", simulate(SORTIE, new, covered=True))
    gr = growth(rec)
    diff = max(gr, key=lambda r: r[2] - r[3])
    least = min(gr, key=lambda r: r[2] - r[3])
    print(f"\nGROWTH aft of the engine flange: liner {max(r[2] for r in gr):.1f} mm, shell {max(r[3] for r in gr):.1f} mm; "
          f"liner leads shell by {diff[2]-diff[3]:.1f} mm ({diff[1]}) and trails by {least[3]-least[2]:.1f} mm ({least[1]})")
    rg = rod_growth(rec)
    fl = max((r for r in rg if not r[1].startswith("soak")), key=lambda r: r[3])
    so = max(rg, key=lambda r: r[3])
    print(f"control rod: in flight {fl[2]:.0f} K, {fl[3]:.2f} mm, {fl[4]:.1f} deg ({fl[1]}); in soak {so[2]:.0f} K, {so[3]:.2f} mm")
    print(f"insulation and foil {mass(new):.2f} kg; hot gap to the pivot boss {clearance():.1f} mm")
    print("spindle length to fall below 394 K: " + ", ".join(f"{T} K hub {spindle_run_out(T):.0f} mm" for T in (412, 433, 466)))
    L = loop_run()
    print(f"burn-through loop: {L:.1f} m of 0.5 mm aluminium, {.028*L/(math.pi*.25**2):.1f} ohm cold, {1e3*L*2703*math.pi*.00025**2:.0f} g of wire")
    for gas in (LIT_T5, 1700.):
        print(f"  jet at {gas:.0f} K: wire melts in {loop_wire(gas)[1]:.2f} s, skin passes 672 K in {skin_overheat(gas):.2f} s")
    print("skin beside the engine, K, against ASSUMED case temperature (bare / one foil):")
    for n, x in (("lit", (360, 322, .033)), ("circuit", (130, 298, .008)), ("stopped", (10, 303, 0.))):
        print(f"  {n:<8}" + "  ".join(f"{c} K: {engine_skin(c, *x, shield=False):.0f}/{engine_skin(c, *x):.0f}" for c in (500, 600, 700, 800)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
