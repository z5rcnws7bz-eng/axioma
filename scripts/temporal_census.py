"""Build / reproduce the supplemental all-lag census."""
from pathlib import Path
import argparse
import json

from experiments.boolean_networks.temporal import evidence

parser = argparse.ArgumentParser()
parser.add_argument("--write", action="store_true")
args = parser.parse_args()
target = Path(__file__).resolve().parents[1] / "datasets/synthetic/all_lag.json"
output = json.dumps(evidence(), sort_keys=True, indent=2) + "\n"
if args.write:
    target.write_text(output)
elif output != target.read_text():
    raise SystemExit("All-lag evidence differs from the release")
print("Verified all-lag witness and the complete strongly connected censuses.")
