from collections import Counter
import json
from pathlib import Path

from orchestrator.campaign import last_data
from orchestrator.memory import disk_check, events, verify_chain
from orchestrator.models import ROOT


def render(db, run):
    data = last_data(db, run, "experiment")
    if not data:
        raise ValueError("no experiment checkpoint available for this campaign")
    rows = events(db, run)
    ledger = Counter(k for _, _, k, _, _, _ in rows)
    tasks = [(p["round"], p["stage"], p["id"], p["status"], p.get("reason", ""))
             for _, _, k, p, _, _ in rows if k == "task_result"]
    models = sorted({m for _, _, m, status, _ in tasks if status == "completed"})
    status = "complete" if ledger["campaign_complete"] else "checkpointed"
    proof = last_data(db, run, "formal_verification") or {"status": "not attempted"}
    duration = (last_data(db, run, "campaign_complete") or {}).get("local_seconds", "pending")
    witness = data["results"][-1]["witnesses"]["different_graph_and_dynamics"]
    results = [r for r in data["results"] if "maps" in r]
    result_lines = [
        f"| {r['n']} | {r['family']} | {r['maps']:,} / {r['domain_size']:,} | "
        f"{r['s1_classes']:,} | {r['signature_classes']:,} | {r['classes_with_multiple_graphs']:,} | "
        f"{r['classes_with_multiple_dynamics']:,} | {r['seconds']:.3f} |"
        for r in results
    ]
    report = f"""# Identifiability and Non-Uniqueness of Partition-Based Information Signatures

QEVORA | AXIOMA · Principal Investigator Jace E. Roman · qevora.research

Campaign `{run}` ({status})

## Question and assumptions

Can labeled partition information determine the essential interaction graph or the state dynamics of a synchronous deterministic Boolean network? The inputs are independent fair bits. For each proper nonempty mask A with complement B, S2 is I(X_A;Y_B) and S3 is I(X_A;Y_B | X_B). S1 is I(Y_A;Y_B), recorded once per complementary pair. Coordinate order and arc conventions are fixed in [definitions v1](../mathematics/definitions/signatures-v1.md).

## Exact census

| n | Family | Enumerated / domain | S1 classes | Combined classes | Classes with different graphs | Classes with different dynamics | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(result_lines)}

For n=1 the lack of a nontrivial partition makes all signatures empty. The unrestricted n=3 row is a lexicographic prefix. Its rate gives a rough full-pass estimate of {next((r.get('projected_full_seconds') for r in results if r.get('selection')), None)} seconds before accounting for bucket growth and other machine load. This is a throughput pilot. The affine and reversible domains overlap.

## Counterexample and general proof

The reversible linear pair is defined by the output tables `{witness[0]['table']}` and `{witness[1]['table']}`, in low-bit-first indexing. It has S1 = (0,0,0), S2 = (0,1,1,1,1,0) and S3 = (1,1,1,1,1,0), in bits. Its graphs have 4 and 5 arcs. Its sorted cycle-length profiles are (1,1,2,4) and (1,1,1,1,2,2). At lag 2 their signatures separate. Adding independent identity coordinates extends this example to every n ≥ 3.

Every coordinate-separable system has zero cross-partition information at every positive lag. In particular, identity and the all-zero map give the same signatures at every lag even though they have different graphs, fixed-point counts, and basins. To recover labeled edges, pair each individual input and output and condition on all other inputs. Positivity of I(X_i;Y_j | X_except_i) is equivalent to essential dependence under the uniform input law.

See [proofs and exact calculations](../mathematics/theorems/identifiability.md) and [replication data](../datasets/synthetic/identifiability.json).

## Research and verification

The active Codex environment directed the experiment. Workers with a completed task were {', '.join(models) or 'none'}. The event log preserves proposed examples, reviewers’ criticisms, invalid responses, and deferred work. Model agreement plays no role in the verification.

- Independent direct-count checker validated {data['verified_witnesses']} recorded witness entries, counting repeated witnesses across families.
- SymPy reproduced the GF(2) ranks and all 15 signature entries for each matrix. Z3 returned `{data['z3_edge_equivalence_n2']}` for the finite truth-table predicate check.
- Lean status is **{proof['status']}**. {proof.get('reason', 'See the formal verification event for compiler and axiom output.')}
- The reversible-pair conclusion and its infinite extension have a written proof. Novelty is unconfirmed. Shannon, Queyranne, information-geometric integration, Boolean-network isomorphism and causation entropy are compared in the [literature audit](../literature/initial-review.md).
- Elapsed experiment subprocess time was {data.get('resources', {}).get('wall_seconds', 'unavailable')} seconds. Campaign hosted requests were {ledger['hosted_request']}. The campaign charged {duration} seconds of local inference and preflight. The hashed event ledger is local.

## Worker attempts

| Round | Stage | Model | Outcome | Detail |
|---|---|---|---|---|
{chr(10).join('| ' + ' | '.join(map(str, t)) + ' |' for t in tasks)}

## Next problem

Classify the fibers of the three rank-cut signatures on invertible binary matrices. Start with all 168 invertible 3×3 matrices and a tractable n=4 census. Test whether one-step plus lag-two signatures recover the interaction graph inside that restricted class, and search first for an explicit pair that survives both lags. Until the argument generalizes, any census conclusion applies only to its enumerated domain.

## In plain language

For every way to divide a network in two, we can ask how much knowing one side tells us about the other. Those numbers can agree even when two networks have different wiring and repeat their states on different schedules. The reversible example shows this without erasing states. The all-lag example explains why watching the same summaries for longer can still miss differences: a measurement across the two sides never observes what a single isolated bit does to itself.
"""
    if last_data(db, run, "all_lag_followup"):
        report += ("\n## Supplemental all-lag result\n\n"
                   "The [follow-up](all_lag_followup.md) gives a strongly connected, reversible period-three "
                   "pair with identical signatures at every lag and nonisomorphic essential graphs. "
                   "The exact evidence is in [all_lag.json](../datasets/synthetic/all_lag.json).\n")
    clean = {k: v for k, v in data.items() if k != "resources"}
    payload = json.dumps(clean, indent=2, sort_keys=True) + "\n"
    disk_check(len(payload.encode()) + len(report.encode()))
    (ROOT / "reports" / "identifiability.md").write_text(report)
    (ROOT / "datasets" / "synthetic" / "identifiability.json").write_text(payload)
    return ROOT / "reports" / "identifiability.md"
