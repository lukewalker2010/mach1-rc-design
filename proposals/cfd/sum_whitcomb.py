"""Print the drag coefficient (on 1 ft2) of every Report 1273 run found in runs/."""
import glob
from post3d import drag_area

if __name__ == "__main__":
    for d in sorted(glob.glob("runs/whit_*")):
        r = drag_area(d, float(d.split("_M")[1]))
        on_body = r["c"][:, 0] < 43 * 0.0254
        print(f"{d:32s} CD {r['cda'][on_body].sum() / 0.09290304:.5f}")
