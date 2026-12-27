"""Side and plan view of the integrated layout, drawn from the model.

    python3 proposals/geometry/integrated_layout/draw_layout.py   (needs matplotlib)
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools import integrated_layout as il  # noqa: E402

C = il.candidate()
S, BODY, G = il.stations(C), il.Body(C["knots"]), il.cg_sweep(C)
NP = min(il.neutral_point(C, m)["np"] for m in (.15, .9, 1.1))
INK, MUTED = "#22272e", "#6b7280"
FILL = dict(engine="#c8ccd3", ab="#eda100", tank="#2a78d6", avionics="#1baa7a", ballast="#4a3aa7",
            wing="#9db7d8", wheel="#e87ba4")
xs = [C["length"] * i / 260 for i in range(261)]
out = [BODY.radius(x) * 1000 for x in xs]
mm = [x * 1000 for x in xs]
fig, (a, b) = plt.subplots(2, 1, figsize=(13, 8.2), height_ratios=[1, 1.75])
box = lambda ax, x0, x1, z0, z1, c, **k: ax.add_patch(Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], fc=c, ec=INK, lw=.8, **k))


def tail(area, height, xm, r0):
    c0 = 2 * area / (height * (1 + il.TAIL_TAPER))
    le = xm - .25 * area / height - .45 * height * math.tan(il.TAIL_SWEEP)
    dx = height * math.tan(il.TAIL_SWEEP)
    return [(1000 * x, 1000 * z) for x, z in ((le, r0), (le + dx, r0 + height), (le + dx + il.TAIL_TAPER * c0, r0 + height), (le + c0, r0))]


for ax in (a, b):
    ax.fill_between(mm, out, [-v for v in out], color="#f4f5f7", zorder=0)
    ax.plot(mm, out, color=INK, lw=1.4); ax.plot(mm, [-v for v in out], color=INK, lw=1.4)
    dx = [x for x in xs if x <= S["engine_front"] - .015]
    for sgn in (1, -1):
        ax.plot([1000 * x for x in dx], [sgn * 1000 * il.duct_ro(C, x) for x in dx], color=MUTED, lw=1, ls="--")
    box(ax, 1000 * S["engine_front"], 1000 * S["engine_aft"], -87.5, 87.5, FILL["engine"])
    e, r0, r1 = 1000 * (S["exit"] - il.AB["cone"]), 500 * il.AB["clear_od"], 500 * il.AB["exit_od"]
    ax.add_patch(Polygon([(1000 * S["ab_front"], r0), (e, r0), (e + 130, r1), (2600, r1), (2600, -r1), (e + 130, -r1), (e, -r0), (1000 * S["ab_front"], -r0)], fc=FILL["ab"], ec=INK, lw=.8, alpha=.75))
    ax.set_aspect("equal"); ax.set_xlim(-60, 2680)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.set_yticks([])
ro = 1000 * il.duct_ro(C, 1)
top = [1000 * (BODY.radius(x) - C["skin"] - .005) for x in (S["tank_front"], S["tank_aft"])]
a.add_patch(Polygon([(1000 * S["tank_front"], ro + 5), (1000 * S["tank_aft"], ro + 5), (1000 * S["tank_aft"], top[1]), (1000 * S["tank_front"], top[0])], fc=FILL["tank"], ec=INK, lw=.8))
box(a, 690, 810, ro + 1, ro + 38, FILL["avionics"])
for s in (1, -1):
    box(a, 102, 147, s * 43, s * 51, FILL["ballast"])
box(a, 1155, 1235, 1000 * il.box_z(C) - 3, 1000 * il.box_z(C) + 3, "#17457f")
for x in (890, 980):
    box(a, x, x + 80, -ro - 31, -ro - 1, FILL["wheel"])
a.add_patch(Polygon(tail(C["fin"]["area"], C["fin"]["height"], C["fin_x"], BODY.radius(2.36)), fc=FILL["wing"], ec=INK, lw=.8))
for x, lab, dy in ((1000 * G["full_cg"], "CG full", -150), (1000 * G["empty_cg"], "CG empty", -190), (1000 * NP, "Neutral point (Mach 0.9)", -150)):
    a.plot([x, x], [-100, dy + 14], color=INK, lw=1)
    a.text(x + (8 if "full" not in lab else -8), dy, f"{lab} {x:.0f}", ha="left" if "full" not in lab else "right", fontsize=9, color=INK)
for x, z, t, tx, tz in ((120, 47, "Ballast 1.8 kg", 60, 150), (750, 70, "Avionics, batteries", 640, 150), (1000, 70, "Fuel 3.5 L", 1000, 150),
                        (1455, 60, "Engine 419 mm", 1455, 150), (2050, 45, "Afterburner envelope 925 mm", 2000, 150), (930, -60, "Wheels, stowed", 780, -150), (300, -20, "Intake duct 88 mm", 330, -150)):
    a.annotate(t, (x, z), (tx, tz), ha="center", fontsize=9, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=.8))
a.set_ylim(-205, 250); a.set_title("Side view", loc="left", fontsize=11, color=INK)
ch = lambda y: il.WING_ROOT_CHORD_M + (il.WING_TIP_CHORD_M - il.WING_ROOT_CHORD_M) * y / (il.B / 2)
for s in (1, -1):
    y0, y1, t = .078, il.B / 2, math.tan(il.SWEEP)
    b.add_patch(Polygon([(1000 * x, s * 1000 * y) for x, y in ((S["root_le"] + y0 * t, y0), (S["root_le"] + y1 * t, y1), (S["root_le"] + y1 * t + ch(y1), y1), (S["root_le"] + y0 * t + ch(y0), y0))], fc=FILL["wing"], ec=INK, lw=.8, zorder=0))
    b.add_patch(Polygon([(x, s * z) for x, z in tail(C["stab"]["area"] / 2, C["stab"]["semi"], C["stab_x"], BODY.radius(2.36))], fc=FILL["wing"], ec=INK, lw=.8))
box(b, 1155, 1235, -95, 95, "#17457f", alpha=.85)
b.annotate("Spar runs straight through,\nunder the duct and ahead of the engine", (1190, 60), (820, 300), fontsize=9, color=INK, ha="center", arrowprops=dict(arrowstyle="-", color=MUTED, lw=.8))
b.set_ylim(-490, 490); b.set_title("Plan view", loc="left", fontsize=11, color=INK); b.set_xlabel("Fuselage station, mm from intake lip")
fig.tight_layout()
fig.savefig(Path(__file__).with_name("integrated_layout.png"), dpi=130)
