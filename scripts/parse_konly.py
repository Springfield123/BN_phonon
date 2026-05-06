#!/usr/bin/env python3
import csv
import os
import re
from collections import defaultdict
from pathlib import Path

# Optional conduction-band tracking. Set both values to enable, for example:
# E_ref = 11.5
# window_eV = 1.0
E_ref = None
window_eV = None


ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def parse_metadata(path):
    stem = path.stem
    if not stem.startswith("konly_"):
        raise ValueError(f"not a konly output: {path.name}")

    prefix = stem.removeprefix("konly_")
    if "A2u" in prefix:
        mode = "A2u"
    elif "ctrlB1" in prefix:
        mode = "ctrlB1"
    else:
        mode = ""

    match = re.search(r"_u(\d{3})([pm])$", prefix)
    if not match:
        raise ValueError(f"could not parse u/sign from filename: {path.name}")

    u_ang = int(match.group(1)) / 1000.0
    sign = match.group(2)
    return prefix, mode, u_ang, sign


def parse_bands(path):
    bands = []
    collecting = False
    for line in path.read_text(errors="replace").splitlines():
        if "bands (ev):" in line.lower():
            collecting = True
            continue

        if not collecting:
            continue

        if not line.strip():
            if bands:
                break
            continue

        vals = [float(x) for x in re.findall(r"[-+]?\d+\.\d+", line)]
        if vals:
            bands.extend(vals)

    return bands


def ref_pair(bands):
    if E_ref is None or window_eV is None:
        return None

    candidates = [e for e in bands if abs(e - E_ref) < window_eV]
    if len(candidates) < 2:
        return None

    pair = sorted(candidates, key=lambda e: abs(e - E_ref))[:2]
    pair.sort()
    return pair


def mean(values):
    vals = [v for v in values if v != ""]
    if not vals:
        return ""
    return sum(vals) / len(vals)


def raw_row(path):
    prefix, mode, u_ang, sign = parse_metadata(path)
    bands = parse_bands(path)

    row = {
        "file": path.name,
        "prefix": prefix,
        "mode": mode,
        "u_A": u_ang,
        "sign": sign,
        "n_bands": len(bands),
        "split_VBM": "",
        "center_VBM": "",
        "split_CBM": "",
        "center_CBM": "",
        "split_ref": "",
        "center_ref": "",
    }

    if len(bands) >= 10:
        e7, e8, e9, e10 = bands[6], bands[7], bands[8], bands[9]
        row["split_VBM"] = e8 - e7
        row["center_VBM"] = 0.5 * (e7 + e8)
        row["split_CBM"] = e10 - e9
        row["center_CBM"] = 0.5 * (e9 + e10)

    pair = ref_pair(bands)
    if pair is not None:
        row["split_ref"] = pair[1] - pair[0]
        row["center_ref"] = 0.5 * (pair[0] + pair[1])

    return row


def write_raw(rows):
    fields = [
        "file",
        "prefix",
        "mode",
        "u_A",
        "sign",
        "n_bands",
        "split_VBM",
        "center_VBM",
        "split_CBM",
        "center_CBM",
        "split_ref",
        "center_ref",
    ]
    with Path("konly_raw.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["mode"], row["u_A"])].append(row)

    fields = [
        "mode",
        "u_A",
        "n_rows",
        "avg_abs_split_VBM",
        "avg_center_VBM",
        "avg_abs_split_CBM",
        "avg_center_CBM",
        "avg_abs_split_ref",
        "avg_center_ref",
    ]
    with Path("konly_summary.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for mode, u_ang in sorted(grouped):
            group = grouped[(mode, u_ang)]
            writer.writerow(
                {
                    "mode": mode,
                    "u_A": u_ang,
                    "n_rows": len(group),
                    "avg_abs_split_VBM": mean(abs(r["split_VBM"]) for r in group if r["split_VBM"] != ""),
                    "avg_center_VBM": mean(r["center_VBM"] for r in group),
                    "avg_abs_split_CBM": mean(abs(r["split_CBM"]) for r in group if r["split_CBM"] != ""),
                    "avg_center_CBM": mean(r["center_CBM"] for r in group),
                    "avg_abs_split_ref": mean(abs(r["split_ref"]) for r in group if r["split_ref"] != ""),
                    "avg_center_ref": mean(r["center_ref"] for r in group),
                }
            )


def main():
    files = sorted(Path(".").glob("konly_*.out"))
    if not files:
        raise SystemExit("No konly_*.out files found.")

    rows = [raw_row(path) for path in files]
    write_raw(rows)
    write_summary(rows)
    print(f"Wrote {len(rows)} rows to konly_raw.csv and {len(set((r['mode'], r['u_A']) for r in rows))} rows to konly_summary.csv")


if __name__ == "__main__":
    main()
