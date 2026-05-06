#!/usr/bin/env python3
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path("/home/huha/Documents/BN")


def main():
    data = defaultdict(dict)
    with (ROOT / "enthalpy_vs_P.csv").open(newline="", encoding="ascii") as f:
        for row in csv.DictReader(f):
            data[row["phase"]][float(row["P_GPa"])] = float(row["H_eV_per_BN"])

    pressures = sorted(data["hBN"])
    plt.figure()
    for phase in sorted(data):
        delta = [data[phase][p] - data["hBN"][p] for p in pressures]
        plt.plot(pressures, delta, marker="o", label=phase)

    plt.xlabel("P (GPa)")
    plt.ylabel("Delta H relative to h-BN (eV/BN)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(ROOT / "SI_deltaH_vs_P.png", dpi=200)
    print(f"Wrote {ROOT / 'SI_deltaH_vs_P.png'}")


if __name__ == "__main__":
    main()
