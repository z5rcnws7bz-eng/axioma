# Identifiability and Non-Uniqueness of Partition-Based Information Signatures

QEVORA | AXIOMA · Principal Investigator Jace E. Roman · qevora.research

Campaign `identifiability-a2f2143791` (complete)

## Question and assumptions

Can labeled partition information determine the essential interaction graph or the state dynamics of a synchronous deterministic Boolean network? The inputs are independent fair bits. For each proper nonempty mask A with complement B, S2 is I(X_A;Y_B) and S3 is I(X_A;Y_B | X_B). S1 is I(Y_A;Y_B), recorded once per complementary pair. Coordinate order and arc conventions are fixed in [definitions v1](../mathematics/definitions/signatures-v1.md).

## Exact census

| n | Family | Enumerated / domain | S1 classes | Combined classes | Classes with different graphs | Classes with different dynamics | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | unrestricted | 4 / 4 | 1 | 1 | 1 | 1 | 0.000 |
| 2 | unrestricted | 256 / 256 | 5 | 21 | 3 | 16 | 0.011 |
| 3 | affine | 4,096 / 4,096 | 5 | 316 | 98 | 205 | 0.443 |
| 3 | reversible | 40,320 / 40,320 | 1 | 638 | 45 | 608 | 4.641 |
| 3 | unrestricted | 8,192 / 16,777,216 | 465 | 4,486 | 38 | 1,350 | 0.873 |

For n=1 the lack of a nontrivial partition makes all signatures empty. The unrestricted n=3 row is a lexicographic prefix. Its rate gives a rough full-pass estimate of 1787.7 seconds before accounting for bucket growth and other machine load. This is a throughput pilot. The affine and reversible domains overlap.

## Counterexample and general proof

The reversible linear pair is defined by the output tables `[0, 3, 4, 7, 2, 1, 6, 5]` and `[0, 7, 4, 3, 2, 5, 6, 1]`, in low-bit-first indexing. It has S1 = (0,0,0), S2 = (0,1,1,1,1,0) and S3 = (1,1,1,1,1,0), in bits. Its graphs have 4 and 5 arcs. Its sorted cycle-length profiles are (1,1,2,4) and (1,1,1,1,2,2). At lag 2 their signatures separate. Adding independent identity coordinates extends this example to every n ≥ 3.

Every coordinate-separable system has zero cross-partition information at every positive lag. In particular, identity and the all-zero map give the same signatures at every lag even though they have different graphs, fixed-point counts, and basins. To recover labeled edges, pair each individual input and output and condition on all other inputs. Positivity of I(X_i;Y_j | X_except_i) is equivalent to essential dependence under the uniform input law.

See [proofs and exact calculations](../mathematics/theorems/identifiability.md) and [replication data](../datasets/synthetic/identifiability.json).

## Research and verification

The active Codex environment directed the experiment. Workers with a completed task were gemini-4-hydrogen-low, qwen3:1.7b. The event log preserves proposed examples, reviewers’ criticisms, invalid responses, and deferred work. Model agreement plays no role in the verification.

- Independent direct-count checker validated 20 recorded witness entries, counting repeated witnesses across families.
- SymPy reproduced the GF(2) ranks and all 15 signature entries for each matrix. Z3 returned `['unsat', 'unsat']` for the finite truth-table predicate check.
- Lean status is **Formally verified**. See the formal verification event for compiler and axiom output.
- The reversible-pair conclusion and its infinite extension have a written proof. Novelty is unconfirmed. Shannon, Queyranne, information-geometric integration, Boolean-network isomorphism and causation entropy are compared in the [literature audit](../literature/initial-review.md).
- Elapsed experiment subprocess time was 6.179 seconds. Campaign hosted requests were 6. The campaign charged 1.212 seconds of local inference and preflight. The hashed event ledger is local.

## Worker attempts

| Round | Stage | Model | Outcome | Detail |
|---|---|---|---|---|
| 1 | generate | gemini-4-hydrogen-low | completed |  |
| 1 | quality_control | qwen3:1.7b | completed |  |
| 1 | criticize | gemini-4-hydrogen-low | completed |  |
| 2 | generate | gemini-4-hydrogen-low | completed |  |
| 2 | criticize | gemini-4-hydrogen-low | completed |  |
| 3 | generate | gemini-4-hydrogen-low | completed |  |
| 3 | criticize | gemini-4-hydrogen-low | completed |  |

## Next problem

Classify the fibers of the three rank-cut signatures on invertible binary matrices. Start with all 168 invertible 3×3 matrices and a tractable n=4 census. Test whether one-step plus lag-two signatures recover the interaction graph inside that restricted class, and search first for an explicit pair that survives both lags. Until the argument generalizes, any census conclusion applies only to its enumerated domain.

## In plain language

For every way to divide a network in two, we can ask how much knowing one side tells us about the other. Those numbers can agree even when two networks have different wiring and repeat their states on different schedules. The reversible example shows this without erasing states. The all-lag example explains why watching the same summaries for longer can still miss differences: a measurement across the two sides never observes what a single isolated bit does to itself.

## Supplemental all-lag result

The [follow-up](all_lag_followup.md) gives a strongly connected, reversible period-three pair with identical signatures at every lag and nonisomorphic essential graphs. The exact evidence is in [all_lag.json](../datasets/synthetic/all_lag.json).
