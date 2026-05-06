# BN Phonon and Phase Stability Artifacts

This repository collects small, reproducible artifacts for the BN pressure study. Large Quantum ESPRESSO and EPW scratch files are intentionally excluded.

## Contents

- `inputs/5GPa`, `inputs/10GPa`, `inputs/15GPa`: representative QE/PH/dynmat/EPW input decks for the h-BN A2u workflow.
- `results/epw/`: A2u EPW summaries at 5, 10, and 15 GPa, including `epw_A2u_summary_5_10_15GPa.csv`, pressure-resolved linewidth tables, and text summaries.
- `results/enthalpy/`: h-BN, w-BN, and c-BN enthalpy comparison in `enthalpy_vs_P.csv`, plus the c-BN interpretation note.
- `results/k_splitting/`: K-point degeneracy validation CSVs and one small example output.
- `figures/`: SI figures for A2u center shifts, control B1 splitting, and relative enthalpy.
- `scripts/`: parsing and plotting scripts used to generate the CSVs and figures.

## EPW A2u Validation

The pressure-dependent EPW A2u summary is stored in:

```bash
results/epw/epw_A2u_summary_5_10_15GPa.csv
```

The source workflow is SCF -> NSCF -> PH/DFPT -> dynmat Gamma IR identification -> EPW with `lpolar=.true.` and `specfun_ph=.true.`. The pressure-specific linewidth files are copied as `results/epw/linewidth_*GPa_300K.dat`.

## Enthalpy Comparison

The h-BN, w-BN, and c-BN enthalpy table is:

```bash
results/enthalpy/enthalpy_vs_P.csv
```

The relative enthalpy figure is:

```bash
figures/SI_deltaH_vs_P.png
```

To regenerate the figure from the CSV:

```bash
python scripts/plot_deltaH.py
```

## K-Degeneracy Validation

K-point degeneracy and symmetry-breaking checks are summarized in:

```bash
results/k_splitting/K_splitting_raw.csv
results/k_splitting/K_splitting_summary.csv
```

The key figures are:

```bash
figures/A2u_center_shift.png
figures/ctrlB1_splitting.png
```

The workflow uses exact-K NSCF outputs to show that A2u shifts the doublet center at K without splitting it, while the B1-only x-displacement control splits the K doublets.

## Reproduction Notes

High-level commands used in the source workspace:

```bash
# EPW pressure workflow, run inside each pressure input folder
mpirun -np 32 pw.x -npool 2 -in h-bn_*_pw.in > scf.out 2>&1
mpirun -np 32 pw.x -npool 2 -in h-bn_*_nscf.in > nscf.out 2>&1
mpirun -np 32 ph.x -npool 2 -in h-bn_*_ph.in > ph.out 2>&1
dynmat.x -in dynmat.in > dynmat.out 2>&1
mpirun -np 32 epw.x -npool 32 -in epw.in > epw.out 2>&1

# K splitting
python scripts/make_kplots.py

# Enthalpy figure
python scripts/plot_deltaH.py
```

The repository `.gitignore` excludes QE/EPW scratch artifacts such as `.save/`, `_ph0/`, `dvscf*`, `*.epb*`, `*.epmat*`, wavefunctions, and XML scratch data.
