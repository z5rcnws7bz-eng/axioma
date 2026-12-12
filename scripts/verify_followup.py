"""Independently verify the revised manuscript's computational evidence."""
from pathlib import Path
import argparse
import json

from verification.exact.followup import (audit_fibers, audit_tables, independent_lag_census,
                                         verify_linear_collision, verify_witness)
from verification.lean.check import verify_lean

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--witnesses-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1] / "datasets" / "synthetic"


def load(stem):
    return json.loads((root / f"{stem}.json").read_text())


linear = load("all_lag_n4_linear_affine")
if not args.witnesses_only:
    audit_tables(load("identifiability")["results"])
    for n in (3, 4):
        print("Independent rank fibers", n, audit_fibers(n, load(f"rank_fibers_n{n}")), flush=True)
    old = load("all_lag")["census"]
    independent_lag_census(3, [(r["maps"], r["all_lag_classes"], r["classes_with_distinct_graphs"],
                                r["classes_with_distinct_cycle_types"]) for r in old[:2]])
    independent_lag_census(4, [tuple(r[k] for k in ("maps","profiles","multiple_graph_types","multiple_cycle_types"))
                               for r in (linear["linear"], linear["affine"])])
print("Affine", verify_witness(linear["affine"]["witness"]), flush=True)
print("Linear collision", verify_linear_collision(), flush=True)
print("Nonlinear", verify_witness(load("all_lag_n4_antipodal")["witness"]), flush=True)
if not args.witnesses_only:
    formal = verify_lean()
    print(json.dumps(formal, indent=2), flush=True)
    if formal["status"] != "Formally verified":
        raise RuntimeError("Lean verification did not complete")
