# AMENDMENT-2: separating soundness from slack (exploratory)

Date: 2026-12-10, fix round, stage 9.

## Status

Locally frozen before any quantity below was computed on the released draws: `python3 -m prt seal <pkg> AMENDMENT-2.md src/amend2.py scripts/run_amendment2.py scripts/run_amendment2_with_receipt.py tests/test_amend2.py environment/uv.lock --out results/freeze-amendment-2.json --label amendment-2`. This is a local freeze, not an external preregistration. PROTOCOL.md, its seal (results/freeze.json), the sealed runners and every first-run result stay unchanged. The sealed primary endpoint and its decision (inconclusive: mean log ratio -0.501, 95% interval -3.02 to 4.36, 7 benchmarks) stand as recorded. Everything here is exploratory and labelled released-output replay.

## Why

A 10-model review of the public files (9 Dec) found that the sealed design mixes soundness with slack. The points this amendment answers:

1. With q equal to the largest critical quantile u among the other 6 benchmarks, only the benchmark with the unique largest u can be unsound, so the 6 sound and 1 unsound counts in both BayesWC arms (5 and 2 at the second-largest u) follow from the order of the 7 u values.
2. The primary mean averages bound size over pairs where one bound is unsound (QuickSelect data-driven, MedianOfMedians hybrid).
3. The sealed bootstrap has no fixed estimand when a replicate loses pairs (902 of 20,000 replicates keep only QuickSelect).
4. u under cost ordering (claim C14) was never written down, and its single pair was not named.
5. Several denominators were unexplained (588 and 587 rerun fields; 3,931 of 4,000 validator replicates; the validator's upper end of 4.25).
6. The appendix audit stopped at Table 9.
7. The two modes were compared at different quantiles (0.998 against 0.287).

## Exposure before this seal

Seen before writing this file: every file in results/ from the sealed run, the post hoc pair-count file and both validator records; the review's both-sound figure (5 pairs, mean -1.11, ratio 0.33, from claim C22); the cost-ordering single pair (-7.93); that Table 7 prints the same numbers as Table 8. The text of Tables 2 to 11 was read to write the parser in src/amend2.py; the parser was checked on the paper text only (10 tables, 9 rows of 6 entries each), with no comparison to released draws. tests/test_amend2.py uses synthetic draws only.

## Scope limits

- One released MCMC run per cell. Bootstrap seeds are not inference seeds, so this study cannot show more inference seeds than the paper. Fresh BayesWC and BayesPC inference needs the authors' x86 Docker image (`docker build -t hybrid_aara .` in the artifact repository); Docker is not allowed on this laptop, so it stays out of scope.
- BayesWC configs ask for 4 chains of 400 samples (`num_chains` 4, `num_stan_samples` 400). The stored draw sequence does not mark chain boundaries. If the chains are stored one after another, blocks of 25, 50 and 100 never straddle a boundary in a cell with 1,600 draws; this storage order is assumed, not verified. BayesPC cells come from one HMC walk with 200 to 300 stored draws.

## Analyses

Data: the same 153 released files (digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de), the 7 benchmarks with both modes, n = 1000 on the paper's size paths, soundness by the leading coefficient (PROTOCOL.md Data and Methods 1 to 2). Notation: for a draw, r = log(B / T) at n = 1000. All intervals are percentile 95% intervals from 10,000 bootstrap replicates; seeds are 2026121001 upward in the fixed order of the runner.

### A. The order-statistic identity, cost-order u, mixing

- For each of the 4 arms and both level ranks (largest u, second-largest u), predict every held-out outcome from the 7 critical quantiles alone: the held-out draw at rank ceil(q M) is sound exactly when ceil(q M) is at least the cell's number of unsound draws. Record the prediction, whether it agrees with the sealed outcome (28 records per level rank), and the bound by construction: at most 1 unsound report per arm at the largest u, at most 2 at the second largest. The counts are then reported as this identity, not as evidence that the rule transfers.
- Cost-order u (claim C14), as coded in src/extension.py `_crit_any`: order the draws by r; u is the smallest k / M such that every draw at rank k or above is sound, and it is undefined when the highest-cost draw is unsound. Computed for every cell, with the training cells that force each fallback and the benchmark behind the single pair.
- Mixing, all 28 Bayesian cells: lag-1, lag-25 and lag-50 autocorrelation of the leading coefficient; effective sample size (Geyer initial monotone sequence) of the leading coefficient and of the sound indicator.

### B. Per benchmark: sound-draw fraction against predicted cost (main display)

For each benchmark, BayesWC and BayesPC, each mode: S = fraction of sound draws; F(c) = fraction of draws that are sound and have B at most c T at n = 1000, for c in 1.25, 2, 4, 10, 100 and 1000; the median r among sound draws; hybrid minus data-driven for each; and the curve F(c) at 41 log-spaced c from 1 to 100,000 (point values only). Intervals: block bootstrap of the two cells independently. Block lengths 25, 50 (main) and 100 for BayesWC; 10, 25 (main) and 50 for BayesPC. No pooled mean across benchmarks. Reading rule: a difference interval that excludes 0 is reported as hybrid higher or lower on that benchmark at that c; 84 F differences and 14 S differences are reported with no multiplicity correction, so a few could exclude 0 by chance. A conclusion that changes between block lengths is called block-length sensitive.

### C. Slack only where both bounds are sound; soundness and fallback as their own endpoint

- C1, point values: P = benchmarks where both sealed BayesWC records are sound. Mean D over P and its exponential.
- C2, fixed-q estimand: the mean of D_j over P (and over all 7) with each mode's q fixed at the sealed rule's value for that benchmark. Draws are resampled in blocks within each held-out cell, then benchmarks with replacement, so every replicate keeps every pair and the denominator never changes. Replicates in which a reported bound turns unsound are kept and counted. Blocks 25, 50, 100.
- C3, refitted rule: every cell of the method resampled in blocks and the whole rule refitted in each replicate. Endpoint 1, soundness and fallback: per arm and benchmark, the share of replicates with each outcome, and the histogram of (sound, unsound, fallback) counts of 7. Endpoint 2, slack under a fixed convention: a fallback acts on the largest draw of the held-out cell (q = 1), so every replicate contributes all 7 benchmarks and all of P; mean D over 7 and over P, inner and full intervals. BayesWC blocks 25, 50, 100; BayesPC blocks 10, 25, 50.
- No replicate is filtered or reweighted anywhere; the 902 single-pair replicates of the sealed bootstrap stay in the sealed interval and are not reused.

### D. Same-quantile comparison

For q in 0.50, 0.90 and 0.95, both modes are read at rank ceil(q M) by leading coefficient. Per benchmark: D_j(q) and the two soundness flags. Mean D over 7 with its exponential (the geometric-mean ratio) and full and inner intervals; the same over the benchmarks where both bounds are sound at q in the point estimate (that set is fixed before resampling). BayesWC first, BayesPC second; blocks as in B.

### E. Reconciliation

- Leaf fields of results/extension/{main,rerun,rerun2}/extension.json, counted with and without the excluded `/seconds`.
- A replay of the validator's bootstrap (seeds 10001 to 10004, 4 x 1000 replicates, blocks of 50) with counters: replicates with no pair, replicates dropped because the validator's outer draw of 7 benchmark slots hit no reporting benchmark, single-pair replicates kept, and the resulting interval.
- The sealed Question section's text and word count, and the protocol's seal time.

### F. Appendix Tables 2 to 11

Parse the printed 5th, 50th and 95th gap percentiles of Tables 2 to 11 from the paper text. Compare each printed number with the released draws of the table's own benchmark at the BASELINE_FIDELITY tolerance (0.005 plus 1e-9). For each table, also count matches against every other released benchmark, to locate copy errors. Count identical printed numbers between every pair of tables. Table 5 (EvenOddTail) has no closed-form worst case here, so only the identical-number check applies to it. Table 4 checks the Concat size path behind its large bounds.

## Erratum to PROTOCOL.md (recorded here; PROTOCOL.md is not edited)

- Question: the review reported this section empty. The sealed PROTOCOL.md (sha256 948850c31de20418eab3b0cd3cf16fa9dc05bfaae5dc406ac0fa3ccff4a8b33c) holds a 3-sentence Question section; E records its text and length. The question this amendment adds: on each benchmark, at a matched predicted cost at n = 1000, what fraction of hybrid draws are sound compared with data-driven draws, and does the hybrid soundness come with more slack?
- The seal time 2026-12-09T01:17:03+0530 is the real local time of the seal, not a typo.
- Methods 5: the sealed bootstrap refits the whole rule in every replicate (scripts/run_extension.py `boot` calls the rule on resampled data); its outer step draws as many values as there are reporting benchmarks, from those benchmarks only.
- C12 (second-largest u) and C14 (cost ordering) are listed under Secondary measures in the sealed protocol; they are not rules changed after the run.
- The primary's sign changes with the level: -0.501 at the largest u, +0.27 at the second largest. FINDINGS.md must say so beside the primary.

## Outputs and failure handling

- Outputs: results/amendment-2/main/amendment2.json and progress.jsonl; receipt results/receipts/amendment2-main.json.gz; run record results/extension-run.json (the earlier record kept byte for byte as results/extension-run.v1.json).
- The runner stops if either seal is broken or the run directory exists. A crash keeps its log and progress file; a fix goes in AMENDMENT-3.md with a new run directory.
- Cost: numpy on CPU, about 10 minutes, under the heavy-queue thresholds, so it runs directly: `python3 scripts/run_amendment2_with_receipt.py main`.
- Validation stage, not this one: a second implementation of A to F that imports nothing from src/ or scripts/, and a clean rerun with run name `rerun` from a fresh clone and venv: `python3 scripts/run_amendment2_with_receipt.py rerun <fresh venv python> <fresh clone benchmark_suite>`.
