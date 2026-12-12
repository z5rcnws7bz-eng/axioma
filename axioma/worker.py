import json
import sys

from experiments.boolean_networks.campaign import all_results

if __name__ == "__main__":
    print(json.dumps(all_results(float(sys.argv[1]), lambda: False), sort_keys=True))
