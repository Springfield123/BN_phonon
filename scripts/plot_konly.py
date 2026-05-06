#!/usr/bin/env python3
import csv
import os
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def read_summary(path):
    rows = []
    with path.open(newline="", encoding="ascii") as f:
        for row in csv.DictReader(f):
            rows.append(
                {
                    "mode": row["mode"],
                    "u_A": float(row["u_A"]),
                    "avg_abs_split_VBM": float(row["avg_abs_split_VBM"]) if row["avg_abs_split_VBM"] else None,
                    "avg_center_VBM": float(row["avg_center_VBM"]) if row["avg_center_VBM"] else None,
                    "avg_abs_split_CBM": float(row["avg_abs_split_CBM"]) if row["avg_abs_split_CBM"] else None,
                    "avg_center_CBM": float(row["avg_center_CBM"]) if row["avg_center_CBM"] else None,
                }
            )
    return rows


def rows_for(rows, mode):
    return sorted((row for row in rows if row["mode"] == mode), key=lambda row: row["u_A"])


def baseline(rows, field):
    zero_rows = [row for row in rows if row["u_A"] == 0.0]
    base_row = zero_rows[0] if zero_rows else rows[0]
    return base_row[field]


def plot_a2u(rows):
    a2u = rows_for(rows, "A2u")
    if not a2u:
        raise SystemExit("No A2u rows found in konly_summary.csv")

    u = [row["u_A"] for row in a2u]
    vbm0 = baseline(a2u, "avg_center_VBM")
    cbm0 = baseline(a2u, "avg_center_CBM")
    vbm_shift = [row["avg_center_VBM"] - vbm0 for row in a2u]
    cbm_shift = [row["avg_center_CBM"] - cbm0 for row in a2u]

    plt.figure()
    plt.plot(u, vbm_shift, marker="o", label="VBM center")
    plt.plot(u, cbm_shift, marker="o", label="CBM center")
    plt.xlabel("u (Angstrom)")
    plt.ylabel("center shift (eV)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("A2u_center_shift.png", dpi=200)
    plt.close()


def plot_ctrl(rows):
    ctrl = rows_for(rows, "ctrlB1")
    if not ctrl:
        raise SystemExit("No ctrlB1 rows found in konly_summary.csv")

    u = [row["u_A"] for row in ctrl]
    vbm = [row["avg_abs_split_VBM"] for row in ctrl]
    cbm = [row["avg_abs_split_CBM"] for row in ctrl]

    plt.figure()
    plt.plot(u, vbm, marker="o", label="VBM split")
    plt.plot(u, cbm, marker="o", label="CBM split")
    plt.xlabel("u (Angstrom)")
    plt.ylabel("splitting (eV)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("ctrlB1_splitting.png", dpi=200)
    plt.close()


def main():
    rows = read_summary(Path("konly_summary.csv"))
    plot_a2u(rows)
    plot_ctrl(rows)
    print("Wrote A2u_center_shift.png and ctrlB1_splitting.png")


if __name__ == "__main__":
    main()
