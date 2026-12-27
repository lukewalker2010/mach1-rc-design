"""Offline screen of a flight pair against prize rules 3.4, 3.5 and 3.7.

NOT certification. Thresholds are the public rule-page values read 2026-12-27;
the Measurement & Verification Protocol itself was not available.

CSV columns: sample_id,t_s,mach,mach_uncertainty,altitude_m,track_deg,valid
mach and altitude_m are corrected for calibrated position error. Static error
near Mach 1 can shift pressure altitude by hundreds of metres (doc 52), so
uncorrected altitude is meaningless here.
"""
import argparse
import csv
import json
import math
from pathlib import Path

FIELDS = ("sample_id", "t_s", "mach", "mach_uncertainty", "altitude_m", "track_deg", "valid")
PHASE_START_MACH = 0.8
MIN_DURATION_S = 5.0
MIN_INDICATED = 1.02       # page: "nominally indicated Mach >= 1.02"
MAX_DROP_M = 10.0
HEADING_TOL_DEG = 10.0


def read_rows(lines):
    reader = csv.DictReader(lines)
    if not reader.fieldnames or set(FIELDS) - set(reader.fieldnames):
        raise ValueError(f"required columns: {','.join(FIELDS)}")
    rows = []
    for line, raw in enumerate(reader, 2):
        try:
            row = {k: float(raw[k]) for k in FIELDS[1:6]} if raw["valid"] == "1" else {"t_s": float(raw["t_s"])}
            row.update(sample_id=int(raw["sample_id"]), valid=raw["valid"] == "1")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
        if raw["valid"] not in ("0", "1") or not all(math.isfinite(v) for v in row.values()):
            raise ValueError(f"line {line}: invalid flag or nonfinite value")
        if row["valid"] and (row["mach"] < 0 or row["mach_uncertainty"] <= 0):
            raise ValueError(f"line {line}: Mach must be >= 0 with a positive uncertainty")
        if rows and (row["t_s"] <= rows[-1]["t_s"] or row["sample_id"] <= rows[-1]["sample_id"]):
            raise ValueError(f"line {line}: time or sequence not increasing")
        rows.append(row)
    if not rows:
        raise ValueError("empty log")
    return rows


def _mean_track(rows):
    s = sum(math.sin(math.radians(r["track_deg"])) for r in rows)
    c = sum(math.cos(math.radians(r["track_deg"])) for r in rows)
    return math.degrees(math.atan2(s, c)) % 360


def check_run(rows, altitude_uncertainty_m, max_gap_s=0.02):
    """Every sample in the phase must be valid and gap-free: a hole could hide
    a descent. altitude_uncertainty_m bounds the error of a height difference."""
    if altitude_uncertainty_m < 0 or max_gap_s <= 0:
        raise ValueError("invalid uncertainty or gap")
    problems = []
    first = next((i for i, r in enumerate(rows) if r["valid"] and r["mach"] > PHASE_START_MACH), None)
    if first is None:
        return {"ok": False, "problems": ["never exceeded Mach 0.8"]}

    def supersonic(r):
        return r["valid"] and r["mach"] >= MIN_INDICATED and r["mach"] - r["mach_uncertainty"] > 1.0

    def broken(i):
        a, b = rows[i - 1], rows[i]
        return b["sample_id"] != a["sample_id"] + 1 or b["t_s"] - a["t_s"] > max_gap_s + 1e-9

    best, start = None, None
    for i in range(first, len(rows)):
        if not supersonic(rows[i]):
            start = None
            continue
        if start is None or broken(i):
            start = i
        if best is None or rows[i]["t_s"] - rows[start]["t_s"] > rows[best[1]]["t_s"] - rows[best[0]]["t_s"]:
            best = (start, i)
    duration = rows[best[1]]["t_s"] - rows[best[0]]["t_s"] if best else 0.0
    if duration + 1e-9 < MIN_DURATION_S:
        problems.append(f"longest proven supersonic interval {duration:.2f} s")
    # The phase ends with the last sample still at or above Mach 1.
    end = max((i for i in range(first, len(rows)) if rows[i]["valid"] and rows[i]["mach"] >= 1.0), default=first)
    phase = rows[first:end + 1]
    if any(not r["valid"] for r in phase) or any(broken(i) for i in range(first + 1, end + 1)):
        problems.append("invalid or missing samples inside the acceleration phase")
    good = [r for r in phase if r["valid"]]
    peak, drop, speeding = good[0]["altitude_m"], 0.0, False
    low_mach = good[0]["mach"]
    for r in good:
        if r["altitude_m"] >= peak:
            peak, low_mach = r["altitude_m"], r["mach"]
        else:
            drop = max(drop, peak - r["altitude_m"])
            speeding |= r["mach"] > low_mach and peak - r["altitude_m"] > altitude_uncertainty_m
    net = good[-1]["altitude_m"] - good[0]["altitude_m"]
    if drop + altitude_uncertainty_m > MAX_DROP_M:
        problems.append(f"drop {drop:.1f} m plus uncertainty exceeds {MAX_DROP_M:.0f} m")
    if net - altitude_uncertainty_m < 0:
        problems.append(f"net altitude change {net:+.1f} m is not proven non-negative")
    window = rows[best[0]:best[1] + 1] if best else good
    return {"ok": not problems, "problems": problems, "duration_s": duration,
            "max_drop_m": drop, "net_altitude_m": net, "track_deg": _mean_track(window),
            "review_descent_while_accelerating": speeding}


def check_pair(first, second):
    if "track_deg" not in first or "track_deg" not in second:
        return {"ok": False, "heading_error_deg": None}
    diff = abs((second["track_deg"] - first["track_deg"] + 180) % 360 - 180)
    error = abs(180 - diff)
    return {"ok": first["ok"] and second["ok"] and error <= HEADING_TOL_DEG,
            "heading_error_deg": error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--altitude-uncertainty-m", type=float, required=True)
    args = parser.parse_args()
    try:
        runs = []
        for path in (args.first, args.second):
            with path.open(encoding="utf-8-sig", newline="") as f:
                runs.append(check_run(read_rows(f), args.altitude_uncertainty_m))
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    pair = check_pair(*runs)
    print(json.dumps({"scope": "screen only; same airframe, same day, landing, custody and "
                               "calibration need separate evidence",
                      "status": "CANDIDATE" if pair["ok"] else "INSUFFICIENT",
                      "runs": runs, "pair": pair}, indent=2, allow_nan=False))
    return int(not pair["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
