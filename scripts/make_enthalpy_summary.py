#!/usr/bin/env python3
import csv
import re
from pathlib import Path


ROOT = Path("/home/huha/Documents/BN")
RY_TO_EV = 13.605693122994

RUNS = [
    ("hBN", 5, ROOT / "h-bn_vcrelax" / "P5" / "hbn_vc_relax.out", 2),
    ("hBN", 10, ROOT / "h-bn_vcrelax" / "P10" / "hbn_vc_relax.out", 2),
    ("hBN", 15, ROOT / "h-bn_vcrelax" / "P15" / "hbn_vc_relax.out", 2),
    ("cBN", 5, ROOT / "c-bn" / "5GPa" / "c-bn_pw.output", 1),
    ("cBN", 10, ROOT / "c-bn" / "10GPa" / "c-bn_pw.output", 1),
    ("cBN", 15, ROOT / "c-bn" / "15GPa" / "c-bn_pw.output", 1),
    ("wBN", 5, ROOT / "w-bn" / "P5" / "wbn_vc_relax.out", 2),
    ("wBN", 10, ROOT / "w-bn" / "P10" / "wbn_vc_relax.out", 2),
    ("wBN", 15, ROOT / "w-bn" / "P15" / "wbn_vc_relax.out", 2),
]


def final_enthalpy_ry(path):
    text = path.read_text(encoding="ascii", errors="replace")
    matches = re.findall(r"Final enthalpy\s*=\s*([-+]?\d+\.\d+)\s+Ry", text)
    if not matches:
        raise ValueError(f"No Final enthalpy found in {path}")
    return float(matches[-1])


def main():
    rows = []
    for phase, pressure, path, bn_pairs in RUNS:
        h_ry = final_enthalpy_ry(path)
        rows.append(
            {
                "phase": phase,
                "P_GPa": pressure,
                "H_eV_per_BN": h_ry * RY_TO_EV / bn_pairs,
            }
        )

    rows.sort(key=lambda row: (row["phase"], row["P_GPa"]))
    out = ROOT / "enthalpy_vs_P.csv"
    with out.open("w", newline="", encoding="ascii") as f:
        writer = csv.DictWriter(f, fieldnames=["phase", "P_GPa", "H_eV_per_BN"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
