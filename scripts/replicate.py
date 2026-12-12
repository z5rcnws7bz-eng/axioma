"""Rerun the deterministic census and compare every result other than machine timing."""
import json
from pathlib import Path

from experiments.boolean_networks.campaign import all_results
from verification.lean.check import verify_lean

ROOT = Path(__file__).resolve().parents[1]
expected = json.loads((ROOT / "datasets/synthetic/identifiability.json").read_text())
actual = json.loads(json.dumps(all_results(60, lambda: False)))
for records in (expected, actual):
    records.pop("status", None)
    for row in records["results"]:
        row.pop("seconds", None)
        row.pop("projected_full_seconds", None)
if expected != actual:
    raise SystemExit("Deterministic evidence differs from the release.")
print("All census counts, exact signatures, and witnesses reproduced.")
print(json.dumps(verify_lean(), indent=2))
