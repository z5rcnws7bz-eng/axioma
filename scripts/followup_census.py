"""Regenerate or compare exact AXIOMA v0.2 evidence."""
import argparse
import json
from pathlib import Path

from experiments.boolean_networks.followup import antipodal_involutions, involutions, linear_affine, rank_fibers

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--write", action="store_true")
args = parser.parse_args()
directory = Path(__file__).resolve().parents[1] / "datasets" / "synthetic"

for stem, compute in (
    ("rank_fibers_n3", lambda: rank_fibers(3)),
    ("rank_fibers_n4", lambda: rank_fibers(4)),
    ("all_lag_n4_linear_affine", linear_affine),
    ("all_lag_n4_involutions", involutions),
    ("all_lag_n4_antipodal", antipodal_involutions),
):
    path = directory / f"{stem}.json"
    result = compute()
    if args.write:
        path.write_text(json.dumps(result, indent=None if "rank_fibers" in stem else 2) + "\n")
    elif json.loads(path.read_text()) != json.loads(json.dumps(result)):
        raise ValueError(f"release evidence differs: {path.name}")
    print(path.name, {k: v for k, v in result.items() if k not in {"fiber_records", "examples", "witness"}}, flush=True)
