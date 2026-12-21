# AMENDMENT-6: delete-one-benchmark influence of the AMENDMENT-5 regret contrast (exploratory post-outcome diagnostic)

Date: 2026-12-11, fix round 4, stage 9.

## Status

Exploratory post-outcome diagnostic. Every AMENDMENT-5 output was seen before this file was written, so nothing here is confirmatory and no Holm adjustment or decision rule is attached. Locally frozen before any quantity in the Analyses section was computed on the released draws: `python3 -m prt seal <pkg> AMENDMENT-6.md src/amend6.py scripts/run_amendment6.py scripts/run_amendment6_with_receipt.py tests/test_amend6.py environment/uv.lock --out results/freeze-amendment-6.json --label amendment-6`. This is a local freeze, not an external preregistration. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-5.md, their seals, runners and every earlier result stay unchanged. Evidence label for every number: released-output replay.

## Why

The fourth panel review (11 Dec, 10 models) found the AMENDMENT-5 contrast rests on two benchmarks: Concat gives -10.77 of the -18.04 sum, and QuickSelect, with 3 sound data-driven draws of 1,600 at n = 1000, sets the data-driven q of 0.998 for the other 6. The "without Concat about -1.21" figure kept the fitted q values. The review asked for a refitted delete-one-benchmark analysis, two method fixes (the leading-coefficient m, and "no sound draw" as its own state instead of m = 1), the hybrid K rule to complete the 2 by 2 of mean |R|, absolute safety and slack against the true cost beside R, and small-sample tests on the 7 per-benchmark differences next to the bootstrap.

## Exposure before this seal

Seen before writing this file: every output of the sealed run and of AMENDMENT-2, AMENDMENT-3 and AMENDMENT-5, all validation and rerun records, and the fourth panel review. In particular:

- All AMENDMENT-5 point values under both definitions (results/amendment-5/main/amendment5.json, point), including for every benchmark and mode: u, m, q, s_Q, s_K, the K factor, R_Q, R_K and soundness of both reports. s_Q and s_K there are already multiples of T(1000), so the absolute safety and the absolute slack log(s/T) of both rules at the 7-benchmark fit, and the hybrid K values behind the 2 by 2, were visible. They are not new evidence.
- The AMENDMENT-5 per-benchmark differences dQ (MapAppend -1.755, Concat -10.772, InsertionSort2 -3.456, QuickSort 0.745, QuickSelect 0.701, MedianOfMedians -1.652, ZAlgorithm -1.853) and the panel's small-sample results on them (t interval about -6.2 to 1.0, p about 0.13; Wilcoxon p 0.078; sign test p 0.45).
- 8,498 of 200,000 AMENDMENT-5 primary replicates had a cell with no sound draw (892 of 20,000 under the leading-coefficient order).
- The coverage-at-n = 1000 definition (B(1000) at least T(1000)) was named in AMENDMENT-5 after the n = 1000 sound counts of all 28 Bayesian cells were seen.

Not computed before this seal: any fold of the delete-one analysis (q, K factor, s, m or R with one benchmark removed from the training and evaluation sets), m under the leading-coefficient order as defined below, any interval or replicate count under the failure-state convention, any bootstrap of the hybrid K rule, and the t, Wilcoxon and sign tests as implemented here (the panel's figures were computed by the panel). tests/test_amend6.py uses synthetic draws only.

## Data and coverage target

The same 153 released files (digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de) and the 7 BayesWC benchmarks with both modes (MapAppend, Concat, InsertionSort2, QuickSort, QuickSelect, MedianOfMedians, ZAlgorithm). Size paths and true costs as in src/hybrid_rescore.py. For a draw, rho = B(1000) / T(1000). BayesPC is not analysed here.

The draws-only (inner) interval is the Monte Carlo statement: it covers the quantity computed from the one released MCMC run per cell, with resampling of the stored draws as the only variation. The full interval also resamples the benchmarks with replacement and is reported only as a sensitivity range: the benchmarks are the authors' choice, not a sample from a population. Neither covers a fresh inference seed.

## Definitions

- Coverage at n = 1000 (named after the n = 1000 counts were seen, in AMENDMENT-5): a draw covers when B(1000) is at least T(1000) (tolerance 1e-9 times max(1, T)). Leading-coefficient soundness (the paper's Table 1 rule) is the sensitivity.
- Cell, version v in {n1000, lead}: draws sorted stably by rho (n1000) or by the leading coefficient (lead). k = draws that do not meet v's definition, M = draws, u = k / M, u = 1 when k = M.
- m (fixed here): the smallest rho among the draws that meet v's definition. Under n1000 this equals rho at rank k, as in AMENDMENT-5 (asserted by the runner on the point values). Under lead it is the smallest rho among leading-coefficient-sound draws, which can differ from AMENDMENT-5's rho at rank k.
- No sound draw: m is undefined (not 1). A cell in that state has no R. A contrast over a benchmark set is undefined in any replicate where one of its cells is in that state; intervals are over the defined replicates, and the number of undefined replicates is reported beside every interval. Calibration keeps AMENDMENT-5's convention: a training cell with no sound draw has u = 1, so q = 1 and the rule reports the top draw.
- Rules for held-out benchmark h, mode, version, and evaluation set S: train = S without h. Q: q = the largest u over train; s_Q = rho at rank ceil(q M) capped at M - 1 (amend5.rank_vec). K: factor = the largest 1 / median rho over train (median at rank ceil(0.5 M)); s_K = factor times the held-out median rho. s_K need not be a stored draw.
- Regret R = log(s / m): distance from the report to the mode's own best sampled draw that meets the definition. It is not a resource cost. L = |R|.
- Absolute safety: s at least T(1000) (rho scale, same tolerance), judged at n = 1000 under both versions. Absolute slack: log(s / T(1000)) = log s. Both need no m, so they are defined in every replicate.

## Analyses

### A. Full set, fixed method

S = all 7. Mean over S of L for the 2 by 2: Q hybrid, Q data-driven, K hybrid, K data-driven. Contrasts: Delta_Q = mean of L_Q(hybrid) - L_Q(data-driven) (the AMENDMENT-5 primary), Delta_K = mean of L_Q(hybrid) - L_K(data-driven) (the AMENDMENT-5 control), Delta_KK = mean of L_K(hybrid) - L_K(data-driven) (mode within the K rule). Under n1000 the point values must equal AMENDMENT-5's (asserted; the failure state does not arise at the point because every cell has a sound draw). Per benchmark and mode: q, factor, s, m, R, safety and slack for both rules.

### B. Delete-one-benchmark influence (the new analysis)

For each benchmark d of the 7: S = the other 6; for each h in S, both rules are refitted on the 5 benchmarks of S without h. Reported per d: Delta_Q, Delta_K, Delta_KK and the four mean L, as means over 6; for each mode and rule, the number of the 6 reports with absolute safety and the mean and range of absolute slack; and the per-h records as in A.

### C. Small-sample tests on the 7 per-benchmark differences (point values, S = all 7)

For dQ, dK and dKK under n1000 and dQ under lead: mean, one-sample t with 6 degrees of freedom (two-sided p and 95% interval), exact Wilcoxon signed-rank (two-sided p by enumeration of the 128 sign patterns, average ranks for ties), exact two-sided sign test (zeros dropped). These treat the 7 benchmarks as exchangeable units and are reported beside the bootstrap, not as a decision.

### D. Bootstrap

Two-level bootstrap as in AMENDMENT-5: each replicate resamples the stored draw sequence of all 14 BayesWC mode cells in non-overlapping blocks (src/qrule.py block_resample), re-sorts, recomputes u, m, medians and both rules for every evaluation set (A and the 7 folds of B), then for the full interval draws |S| benchmark indices from S with replacement. Main: n1000, blocks of 50, 100,000 replicates. Sensitivity: n1000 with blocks 25 and 100, and lead with blocks of 50, 20,000 replicates each. Seeds 2026121301 upward in the runner's fixed order. Percentile 95% intervals. For every contrast: inner and full interval, defined replicates, and replicates below and above 0 (descriptive; no p value from the bootstrap). Counted in every replicate: safe reports per mode and rule, and cells with no sound draw.

## Scope limits

- One released MCMC run per cell; bootstrap seeds are not inference seeds. Fresh inference needs the authors' x86 Docker image (`docker build -t hybrid_aara .` in the artifact repository), out of scope on this laptop.
- 7 benchmarks, 6 per fold: a fold's mean moves with any single benchmark, which is what B measures.
- Conditioning on defined replicates removes exactly the replicates where a sparse cell (data-driven QuickSelect, 3 coverage draws of 1,600) has none; the count is reported so the reader can see the size of that selection.
- The K rule uses the median only.

## Outputs and failure handling

- Outputs: results/amendment-6/main/amendment6.json and progress.jsonl; receipt results/receipts/amendment6-main.json.gz; run record results/extension-run.json (the AMENDMENT-5 record kept byte for byte as results/extension-run.v4.json).
- The runner stops if any of the 5 seals is broken, the run directory exists, a bound is not positive or an n1000 point value differs from AMENDMENT-5's. A crash keeps its log and progress file; a fix goes in AMENDMENT-7.md with a new run directory.
- Cost: numpy on CPU, a few minutes and under 2 GB, so it runs directly: `python3 scripts/run_amendment6_with_receipt.py main`.
- Validation stage, not this one: a second implementation that imports nothing from src/ or scripts/, and a clean rerun from a fresh clone and venv: `python3 scripts/run_amendment6_with_receipt.py rerun <fresh venv python> <fresh clone>/benchmark_suite`.
