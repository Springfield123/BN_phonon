#!/usr/bin/env python3
import csv
import os
import re
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

A2U_SPLIT_WARN_EV = 1.0e-3
CTRL_U020_VBM_EV = 0.0449
CTRL_U020_CBM_EV = 0.0539
CTRL_REL_TOL = 0.20


def output_files():
    files = set(Path(".").glob("K_*.out"))
    files.update(Path(".").glob("konly_*.out"))
    return sorted(files)


def parse_metadata(path):
    stem = path.stem
    if stem.startswith("konly_"):
        name = stem.removeprefix("konly_")
    elif stem.startswith("K_"):
        name = stem.removeprefix("K_")
    else:
        name = stem

    if "A2u" in name:
        mode = "A2u"
    elif "ctrlB1" in name:
        mode = "ctrlB1"
    else:
        raise ValueError(f"cannot determine mode from {path.name}")

    match = re.search(r"_u(\d{3})([pm])?$", name)
    if not match:
        raise ValueError(f"cannot parse amplitude/sign from {path.name}")

    u_ang = int(match.group(1)) / 1000.0
    sign = match.group(2) or "0"
    if u_ang != 0.0 and sign not in {"p", "m"}:
        raise ValueError(f"nonzero displacement needs trailing p/m sign: {path.name}")

    return mode, u_ang, sign


def parse_bands(path):
    bands = []
    collecting = False

    for line in path.read_text(errors="replace").splitlines():
        if "bands (ev):" in line.lower():
            collecting = True
            bands = []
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

    if len(bands) < 10:
        raise ValueError(f"need at least 10 bands in {path.name}; parsed {len(bands)}")

    return bands


def raw_row(path):
    mode, u_ang, sign = parse_metadata(path)
    bands = parse_bands(path)
    e7, e8, e9, e10 = bands[6], bands[7], bands[8], bands[9]
    return {
        "mode": mode,
        "u_A": u_ang,
        "sign": sign,
        "center_VBM": 0.5 * (e7 + e8),
        "center_CBM": 0.5 * (e9 + e10),
        "split_VBM": e8 - e7,
        "split_CBM": e10 - e9,
        "outfile": path.name,
    }


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def write_raw(rows):
    fields = [
        "mode",
        "u_A",
        "sign",
        "center_VBM",
        "center_CBM",
        "split_VBM",
        "split_CBM",
        "outfile",
    ]
    with Path("konly_raw.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["mode"], row["u_A"])].append(row)

    if ("A2u", 0.0) not in groups:
        nonzero_a2u = sorted(u for mode, u in groups if mode == "A2u" and u != 0.0)
        if nonzero_a2u:
            first = groups[("A2u", nonzero_a2u[0])][0]
            if first["split_VBM"] == 0.0 or first["split_CBM"] == 0.0:
                raise SystemExit("need K_A2u_u000 output")
        raise SystemExit("need K_A2u_u000 output")

    a2u_vbm0 = mean(row["center_VBM"] for row in groups[("A2u", 0.0)])
    a2u_cbm0 = mean(row["center_CBM"] for row in groups[("A2u", 0.0)])

    summary = []
    for mode, u_ang in sorted(groups):
        group = groups[(mode, u_ang)]
        avg_center_vbm = mean(row["center_VBM"] for row in group)
        avg_center_cbm = mean(row["center_CBM"] for row in group)
        summary.append(
            {
                "mode": mode,
                "u_A": u_ang,
                "avg_center_VBM": avg_center_vbm,
                "avg_center_CBM": avg_center_cbm,
                "avg_abs_split_VBM": mean(abs(row["split_VBM"]) for row in group),
                "avg_abs_split_CBM": mean(abs(row["split_CBM"]) for row in group),
                "shift_center_VBM": avg_center_vbm - a2u_vbm0 if mode == "A2u" else "",
                "shift_center_CBM": avg_center_cbm - a2u_cbm0 if mode == "A2u" else "",
            }
        )
    return summary


def write_summary(rows):
    fields = [
        "mode",
        "u_A",
        "avg_center_VBM",
        "avg_center_CBM",
        "avg_abs_split_VBM",
        "avg_abs_split_CBM",
        "shift_center_VBM",
        "shift_center_CBM",
    ]
    with Path("konly_summary.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def warn_sanity(raw_rows, summary_rows):
    for row in raw_rows:
        if row["mode"] != "A2u":
            continue
        if max(abs(row["split_VBM"]), abs(row["split_CBM"])) > A2U_SPLIT_WARN_EV:
            print("WARNING: A2u unexpectedly splits at K; check symmetry settings")
            break

    ctrl_u020 = [
        row for row in summary_rows
        if row["mode"] == "ctrlB1" and abs(row["u_A"] - 0.020) < 1.0e-12
    ]
    if ctrl_u020:
        row = ctrl_u020[0]
        vbm_ok = abs(row["avg_abs_split_VBM"] - CTRL_U020_VBM_EV) <= CTRL_REL_TOL * CTRL_U020_VBM_EV
        cbm_ok = abs(row["avg_abs_split_CBM"] - CTRL_U020_CBM_EV) <= CTRL_REL_TOL * CTRL_U020_CBM_EV
        if not (vbm_ok and cbm_ok):
            print(
                "WARNING: ctrlB1 u=0.020 splitting differs from expected "
                f"({CTRL_U020_VBM_EV:.4f}, {CTRL_U020_CBM_EV:.4f}) eV by more than 20%"
            )
    else:
        print("WARNING: no ctrlB1 u=0.020 summary row found for control validation")


def plot_a2u(summary_rows):
    rows = sorted((row for row in summary_rows if row["mode"] == "A2u"), key=lambda row: row["u_A"])
    if not rows:
        raise SystemExit("no A2u rows available for plotting")

    plt.figure()
    plt.plot([row["u_A"] for row in rows], [row["shift_center_VBM"] for row in rows], marker="o", label="VBM center")
    plt.plot([row["u_A"] for row in rows], [row["shift_center_CBM"] for row in rows], marker="o", label="CBM center")
    plt.xlabel("u (Angstrom)")
    plt.ylabel("center shift (eV)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("A2u_center_shift.png", dpi=200)
    plt.close()


def plot_ctrl(summary_rows):
    rows = sorted((row for row in summary_rows if row["mode"] == "ctrlB1"), key=lambda row: row["u_A"])
    if not rows:
        raise SystemExit("no ctrlB1 rows available for plotting")

    plt.figure()
    plt.plot([row["u_A"] for row in rows], [row["avg_abs_split_VBM"] for row in rows], marker="o", label="VBM split")
    plt.plot([row["u_A"] for row in rows], [row["avg_abs_split_CBM"] for row in rows], marker="o", label="CBM split")
    plt.xlabel("u (Angstrom)")
    plt.ylabel("splitting (eV)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("ctrlB1_splitting.png", dpi=200)
    plt.close()


def main():
    files = output_files()
    if not files:
        raise SystemExit("no K_*.out or konly_*.out files found")

    raw_rows = [raw_row(path) for path in files]
    summary_rows = summarize(raw_rows)
    write_raw(raw_rows)
    write_summary(summary_rows)
    warn_sanity(raw_rows, summary_rows)
    plot_a2u(summary_rows)
    plot_ctrl(summary_rows)
    print("Wrote konly_raw.csv, konly_summary.csv, A2u_center_shift.png, ctrlB1_splitting.png")


if __name__ == "__main__":
    main()
