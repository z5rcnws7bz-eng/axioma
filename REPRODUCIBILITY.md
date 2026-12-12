# Reproducibility Guide (Version 0.3)

This document specifies how to independently reproduce all computational results, figures, tables, and formal proof checks for *Identifiability from Partition Information in Finite Boolean Dynamical Systems* (Version 0.3).

## 1. Software & Toolchain Requirements

- **Operating System / Reference Hardware:** Tested on macOS 27.0 (Apple M5, 16 GiB unified memory).
- **Python:** `3.12.16`
- **Pinned Python Packages (`requirements.lock.txt`):**
  - `sympy==1.14.0`
  - `z3-solver==5.5.0.0`
  - `networkx==3.7`
  - `numpy==2.5.5`
  - `scipy==1.18.1`
  - `matplotlib==3.11.2`
  - `psutil==7.2.2`
- **Formal Verification:** Lean `4.19.0` (`arm64-apple-darwin23.6.0`), installed locally via `scripts/install_lean.sh` or available on `PATH`.
- **Figures & Typesetting:** `tectonic`, Graphviz (`neato`), `librsvg` (`rsvg-convert`), `R` with `ggplot2`, Poppler (`pdftocairo`).

## 2. Environment Setup

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
```

Optional Lean 4.19.0 installation:
```bash
bash scripts/install_lean.sh
```

## 3. Deterministic Reproduction Commands

All principal results can be reproduced from the repository root using the `Makefile`:

1. **Unit tests (~0.04 s):**
   ```bash
   make test
   ```
   Runs `tests/test_exact.py` and `tests/test_memory.py`.

2. **Primary censuses & $n=3$ all-lag census:**
   ```bash
   make replicate
   ```
   Executes `scripts/replicate.py` and `scripts/temporal_census.py`, comparing freshly computed exact enumerations against `datasets/synthetic/identifiability.json` and `datasets/synthetic/all_lag.json`.

3. **Rank-profile fibers, $n=4$ censuses, & Lean 4.19.0 formal check (~17 s):**
   ```bash
   make followup
   ```
   Executes `scripts/followup_census.py` and `scripts/verify_followup.py`:
   - Recomputes `rank_fibers_n3.json` (168 matrices, 29 fibers, 28 connected under both move rules, unique 80-matrix disconnected fiber with component sizes 62 and 18) and `rank_fibers_n4.json` (20,160 matrices, 594 fibers, 503 vs. 469 connected).
   - Recomputes `all_lag_n4_linear_affine.json` (11,658 linear maps $\to$ 11,466 classes; 186,528 affine maps $\to$ 11,466 classes) and `all_lag_n4_antipodal.json`.
   - Recomputes the supplementary involution sweep (`all_lag_n4_involutions.json`) using `Random(72437)` (exhaustive for 1–2 transpositions; 512 draws per transposition count for 3–8 transpositions).
   - Independently verifies all tables, the $n=3$ linear collision, and compiles `verification/lean/Witness.lean` with Lean 4.19.0.

4. **Figure & LaTeX table regeneration:**
   ```bash
   make figures
   ```
   Runs `scripts/figures.py` to regenerate `figures/*.pdf`, `figures/*.png`, `figures/*.svg`, `manuscript/figures/*`, and `manuscript/tables/*.tex`.

5. **Manuscript PDF compilation:**
   ```bash
   make manuscript
   ```
   Compiles `manuscript/manuscript.pdf`, `supplementary/supplementary.pdf`, and the release PDFs in `manuscript/releases/`.

## 4. Original vs. Regenerated Artifacts

Archived exact JSON outputs reside in `datasets/synthetic/`. By default, `scripts/replicate.py`, `scripts/temporal_census.py`, and `scripts/followup_census.py` recompute all results from scratch and assert exact equality against the archived JSON files (pass `--write` to overwrite).
