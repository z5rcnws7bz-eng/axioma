"""Build and execute the 16 short notebooks from the same project-local kernel."""
from pathlib import Path
import json
import tempfile

from jupyter_client.kernelspec import KernelSpecManager
from jupyter_client import KernelManager
from nbclient import NotebookClient
import nbformat as nb
import sys

ROOT = Path(__file__).resolve().parents[1]
SETUP = """from pathlib import Path
import os, sys
if not Path("experiments").is_dir():
    os.chdir(Path.cwd().parent)
sys.path.insert(0, str(Path.cwd()))
from fractions import Fraction
import json
from experiments.boolean_networks.core import *
from experiments.boolean_networks.campaign import F, G
record = json.loads(Path('datasets/synthetic/identifiability.json').read_text())
"""
NOTEBOOKS = [
    ("Research_Framework", "Define the observation regime and read the versioned cut conventions.",
     "print(Path('mathematics/definitions/signatures-v1.md').read_text())"),
    ("Information_Theory_Foundations", "Recover entropy, conditional mutual information and total correlation from exact counts.",
     "a=(0,1,0,1); b=(0,0,1,1); c=tuple(x^y for x,y in zip(a,b))\n"
     "print('H(A), I(A;C), I(A;C|B), TC(A,B,C):', [in_bits(v,4) for v in "
     "(entropy(a), mutual_info(a,c), conditional_mi(a,c,b), total_correlation((a,b,c)))])"),
    ("Boolean_Network_Enumeration", "Compare streamed unrestricted counts with the analytic domain sizes.",
     "for n in (1,2):\n    count=sum(1 for _ in tables(n,'unrestricted'))\n"
     "    assert count==2**(n*2**n)\n    print(n,count)"),
    ("Interaction_Graphs", "Find essential arcs, graph classes and a transition matrix.",
     "print('F arcs:',edges(F),'G arcs:',edges(G))\nprint('Graph canonical keys differ:', graph_key(F)!=graph_key(G))\nprint(transition_matrix((0,2,1,3)))"),
    ("Partition_Signatures", "Compare the two witnesses in exact encoded form and in bits.",
     "assert signature(F)==signature(G)\nfor group in signature(F):\n    print(group, tuple(in_bits(p,8) for p in group))"),
    ("Information_Collisions", "Check the complete n=2 frequency distribution and the graph ambiguity count.",
     "r=record['results'][1]\nassert sum(int(k)*v for k,v in r['maps_per_signature'].items())==256\n"
     "print(r['maps_per_signature'], r['classes_with_multiple_graphs'])"),
    ("Dynamical_Equivalence", "Separate cube conjugacy, graph isomorphism, and functional graph conjugacy.",
     "for key in (cube_key,graph_key,dynamical_key):\n    print(key.__name__,key(F)==key(G))"),
    ("Attractor_Structure", "List state cycles and basin sizes, including a nonreversible example.",
     "for t in (F,G,(0,0,2,0)):\n    cycles=attractors(t)\n    assert sum(size for cycle,size in cycles)==len(t)\n    print(cycles)"),
    ("Temporal_Integration", "Compute the first four power signatures of a reversible witness pair.",
     "for k in range(1,5):\n    print(k, signature(iterate(F,k))==signature(iterate(G,k)))"),
    ("Counterexample_Search", "Run the exact 256-map search and print the witness tables it preserves.",
     "from experiments.boolean_networks.search import search\n"
     "print({k:[v['table'] for v in pair] for k,pair in search(2,'unrestricted',10)['witnesses'].items()})"),
    ("Identifiability_Analysis", "Compute context counts for every input-output pair in G.",
     "rates={(i,j):Fraction(sum(((G[x]^G[x^(1<<i)])>>j)&1 for x in range(8) if not x&(1<<i)),4)"
     " for i in range(3) for j in range(3)}\nassert tuple(k for k,v in rates.items() if v)==edges(G)\nprint(rates)"),
    ("Complexity_Analysis", "Compare search-space growth with measured prefix throughput.",
     "for n in range(1,5):\n    print(n, 2**(n*(2**n)),2**(n*n+n))\n"
     "pilot=record['results'][4]\nprint('Pilot seconds and extrapolation:',pilot['seconds'],pilot['projected_full_seconds'])"),
    ("Conjecture_Discovery", "Use a finite scan to formulate a question about lag-two constraints.",
     "from collections import defaultdict\nbuckets=defaultdict(set)\n"
     "for t in tables(3,'linear'):\n    if len(set(t))==8:\n        buckets[(signature(t),signature(iterate(t,2)))].add(graph_key(t))\n"
     "print('Invertible n=3 linear maps. Joint one- and two-lag classes:',len(buckets))\n"
     "print('Classes with distinct graph types:',sum(len(g)>1 for g in buckets.values()))"),
    ("Mathematical_Verification", "Recompute finite certificates and report the exact Lean scope.",
     "from verification.symbolic.affine import verify_affine\nfrom verification.lean.check import verify_lean\n"
     "print(verify_affine(F,G))\nprint(verify_lean())"),
    ("Independent_Replication", "Verify preserved witnesses via conditional probability counts and independent orbit walks.",
     "from verification.exact.check import signatures, verify\n"
     "assert signatures(F)==signatures(G)\nprint('Verified witness entries:',verify(record['results']))"),
    ("Manuscript_Figures", "Show a computed figure embedded in the research manuscript.",
     "from IPython.display import Image, display\ndisplay(Image(filename='figures/lag_signatures.png',width=680))"),
]


def main():
    with tempfile.TemporaryDirectory(prefix="axioma-kernels-") as tmp:
        kernel = Path(tmp) / "axioma"
        kernel.mkdir()
        (kernel/"kernel.json").write_text(json.dumps({"argv":[sys.executable,"-m","ipykernel_launcher","-f",
                                                                "{connection_file}"],
                                                       "display_name":"AXIOMA project Python","language":"python"}))
        manager=KernelSpecManager(kernel_dirs=[tmp])
        for i,(name,question,source) in enumerate(NOTEBOOKS):
            document=nb.v4.new_notebook(cells=[nb.v4.new_markdown_cell(f"# {name.replace('_',' ')}\n\n{question}"),
                                               nb.v4.new_code_cell(SETUP), nb.v4.new_code_cell(source)],
                                         metadata={"kernelspec":{"name":"python3","display_name":"Python 3","language":"python"}})
            km=KernelManager(kernel_name="axioma",kernel_spec_manager=manager,transport="ipc")
            client=NotebookClient(document,km=km,timeout=60,resources={"metadata":{"path":str(ROOT)}})
            try:
                client.execute()
            finally:
                if km.has_kernel:
                    km.shutdown_kernel(now=True)
            path=ROOT/"notebooks"/f"{i:02d}_{name}.ipynb"
            nb.write(document,path)
            print(path.name,flush=True)


if __name__=="__main__":
    main()
