# Identifiability from Partition Information in Finite Boolean Dynamical Systems

**Version 0.3** (12 December 2026) — Jace E. Roman

## Abstract

This work investigates which structural and dynamical features of a synchronous deterministic Boolean network $F:\mathbb{F}_2^V \to \mathbb{F}_2^V$ are determined by mutual information across all labeled bipartitions under the uniform input distribution. For each nontrivial cut $(A,B)$, we record output–output mutual information $s_1(A)=I(Y_A;Y_B)$, directed input–output mutual information $s_2(A)=I(X_A;Y_B)$, and target-conditioned directed mutual information $s_3(A)=I(X_A;Y_B\mid X_B)$. For affine maps, all three signatures admit exact expressions in terms of binary submatrix ranks, and a dimension-independent subspace identity establishes invariance under inversion and invertible diagonal updates as well as a rank criterion for strong connectivity. Explicit counterexamples demonstrate structural and dynamical non-identifiability in both one-step and all-lag regimes, while full-context conditional mutual information reconstructs the labeled essential interaction graph.

## Mathematical Problem Statement

Given a synchronous Boolean map $F:\mathbb{F}_2^V \to \mathbb{F}_2^V$ observed under uniform $X \sim \mathrm{Unif}(\mathbb{F}_2^V)$ with $Y=F(X)$, let $S(F)=(S_1(F), S_2(F), S_3(F))$ denote the ordered collection of labeled cut-information vectors over all nontrivial bipartitions $(A,B)$ of $V=\{0,\dots,n-1\}$. The central question is whether $S(F)$ (or the all-lag sequence $\{S(F^k)\}_{k\ge 1}$) identifies:
1. The essential directed interaction graph $\Gamma(F)$ (labeled or up to coordinate-permutation isomorphism, with loops retained).
2. The state-transition dynamics (up to functional-digraph conjugacy or cycle-type multiset).

## Principal Contributions & Established Theoretical Results

- **Affine cut-rank formulas (Lemma 9.1):** Exact expressions for $s_1(A), s_2(A), s_3(A)$ in terms of $\operatorname{rank}_{\mathbb{F}_2}$ of submatrices of $M$, with $s_3(A) = \operatorname{rank}_{\mathbb{F}_2} M[B,A]$.
- **Dimension-independent rank-profile theorems (Propositions 9.2–9.4):** Subspace identity $r_M(A) = \dim(E_A + ME_A) - |A| = |A| - \dim(E_A \cap ME_A)$ for $M\in\mathrm{GL}(n,\mathbb{F}_2)$; invariance under inversion and invertible diagonal updates; exact equivalence between strong connectivity of $\Gamma(M)$ and $r_M(A)>0$ for all nonempty proper $A$; and a sufficient paired-column-matroid isomorphism condition.
- **Reversible one-step non-identifiability (Theorem 9.5):** Explicit $n=3$ invertible linear pair $F(a,b,c)=(a,a\oplus c,b)$ and $G(a,b,c)=(a,a\oplus c,a\oplus b)$ with identical $S_1,S_2,S_3$, distinct arc counts (4 vs.\ 5), and distinct cycle types $((1,1,2,4)$ vs.\ $(1,1,1,1,2,2))$, separated at lag 2 and extended to all $n\ge 3$ by decoupled identity factors.
- **All-lag obstructions (Proposition 9.6, Theorem 9.7, Proposition 9.8):**
  - Coordinatewise maps give $S(F^k)=0$ for all $k\ge 1$ while varying in essential graphs and cycle types.
  - Explicit $n=3$ strongly connected period-3 reversible pair $P,Q$ with identical all-lag signatures and nonisomorphic essential graphs (9 vs.\ 8 arcs).
  - Strongly connected nonlinear antipodal involutions in all $n\ge 3$ sharing the complete essential graph and all-lag signatures while differing in cycle types.
- **Coordinate-level recovery (Theorem 9.9, Corollary 9.10):** Exact formula $I(X_i;Y_j\mid X_{V\setminus\{i\}}) = 2^{-(n-1)}\#\{z: F_j(0,z)\ne F_j(1,z)\}$ and an $n^2$ binary-query lower bound for labeled essential-graph identification.
- **Exact finite censuses:** Exhaustive enumerations at $n=1,2$ (all maps), $n=3$ (affine and reversible), rank-profile fibers on $\mathrm{GL}(n,\mathbb{F}_2)$ at $n=3$ (29 fibers; unique disconnected 80-matrix fiber splitting into components of sizes 62 and 18) and $n=4$ (594 fibers; 503 vs.\ 469 connected under the two diagonal+inversion move rules), and strongly connected all-lag censuses at $n=3,4$.

## Computational Verification Methodology

Verification is organized into five distinct layers:
1. **Analytical proofs** for all general, dimension-independent theorems in the manuscript.
2. **Exact integer/rational Python enumeration** (`experiments/` and `verification/exact/`) using exponentiated-entropy ratios $R_Z = 2^{N H(Z)}$ and independent likelihood-ratio / orbit-walk checkers.
3. **Symbolic verification** (`SymPy 1.14.0`) reproducing binary submatrix ranks over $\mathbb{F}_2$.
4. **Satisfiability verification** (`Z3 5.5.0.0`) checking equivalence of finite predicate encodings of two-variable essential edge dependence.
5. **Machine-checked formal proofs** (`Lean 4.19.0`, [verification/lean/Witness.lean](verification/lean/Witness.lean)).

## Scope of Lean 4.19.0 Formalization

`verification/lean/Witness.lean` compiles under Lean 4.19.0 using only Lean core libraries (without Mathlib, and with zero `sorry`, `admit`, or custom axioms beyond `propext`). It machine-checks nine finite combinatorial theorems on explicit 3- and 4-variable witness truth tables (`differentArcCounts`, `twoStepDifference`, `sameEncodedCuts`, `differentFixedCounts`, `periodThree`, `allLagGraphWitness`, `antipodalPeriodTwo`, `antipodalCutEquality`, `antipodalGraphsAndFixedPoints`). General dimension-independent theorems and the real-valued logarithmic link to Shannon entropy are proved analytically in the manuscript and are not formalized in Lean.

## Installation & Environment Requirements

- **Python:** 3.12.16 (with `requirements.lock.txt`: `sympy==1.14.0`, `z3-solver==5.5.0.0`, `networkx==3.7`, `numpy==2.5.5`, `scipy==1.18.1`, `matplotlib==3.11.2`, `psutil==7.2.2`)
- **LaTeX & Figures:** `tectonic`, Graphviz (`neato`), `librsvg` (`rsvg-convert`), `R` with `ggplot2`, Poppler (`pdftocairo`)
- **Formal verification:** Lean 4.19.0 (`scripts/install_lean.sh`)

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
```

## Reproduction Commands

```bash
make test        # Unit tests for exact checkers and invariants
make replicate   # Reproduce n=1,2,3 censuses and n=3 all-lag census
make followup    # Reproduce GL(n,F2) rank-profile fibers, n=4 censuses, and Lean 4.19.0 checks
make figures     # Regenerate all figures and LaTeX tables from JSON evidence
make manuscript  # Compile manuscript.pdf, supplementary.pdf, and release PDFs
```

See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for full parameter, seed, and hardware details.

## Repository Structure

```text
├── README.md                  # Project overview and documentation
├── CITATION.cff               # Citation metadata (Version 0.3)
├── CHANGELOG.md               # Version history (0.1 -> 0.3)
├── REPRODUCIBILITY.md         # Step-by-step deterministic reproduction guide
├── Makefile                   # Top-level build and verification targets
├── requirements.lock.txt      # Pinned Python dependencies
├── manuscript/                # LaTeX source (main.tex, sections/, tables/, manuscript.pdf)
├── supplementary/             # Supplementary PDF (supplementary.pdf)
├── verification/              # Lean 4.19.0 proofs, exact Python checkers, SymPy & Z3 checks
├── experiments/               # Enumeration and follow-up census implementations
├── datasets/synthetic/        # Archived exact JSON census outputs
├── figures/                   # Vector/raster figures and R/Graphviz sources
├── notebooks/                 # Exploratory and verification Jupyter notebooks
├── scripts/                   # CLI scripts for replication, figures, and archiving
├── tests/                     # Unit test suite
└── .github/workflows/         # Automated CI verification workflow
```

## Research Limitations

- Observations assume synchronous, deterministic Boolean maps under the uniform input distribution; attractor-supported or noisy regimes can differ.
- Exhaustive unrestricted/reversible censuses are limited to $n\le 3$; $n=4$ all-lag searches cover the strongly connected linear, affine, and antipodal involution families, plus a finite 512-sample involution sweep (3–8 transpositions, seed `72437`) which observed no cycle-type collisions.
- Asymptotic behavior for $n\ge 5$ and bridges to specific integrated-information or causal-emergence measures remain open research questions.

## Citation

See [CITATION.cff](CITATION.cff).

```bibtex
@misc{roman2026identifiability,
  author = {Roman, Jace E.},
  title  = {Identifiability from Partition Information in Finite Boolean Dynamical Systems},
  year   = {2026},
  note   = {Version 0.3, \url{https://github.com/z5rcnws7bz-eng/axioma}}
}
```

## Author & Licensing

**Author:** Jace E. Roman (Philadelphia, Pennsylvania, United States; independent research project `qevora.research`, without institutional endorsement).

**Licensing:** No `LICENSE` file is currently assigned to this repository pending author selection (e.g., MIT or Apache-2.0 for software and CC-BY-4.0 for manuscript/figures). All rights remain with the author until an explicit license is added.
