# AMENDMENT-5: within-cell regret of bound rules, with a safety-factor control (exploratory)

Date: 2026-12-11, fix round 3, stage 9.

## Status

Locally frozen before any quantity in the Analyses section was computed on the released draws: `python3 -m prt seal <pkg> AMENDMENT-5.md src/amend5.py scripts/run_amendment5.py scripts/run_amendment5_with_receipt.py tests/test_amend5.py environment/uv.lock --out results/freeze-amendment-5.json --label amendment-5`. This is a local freeze, not an external preregistration. The run instructions for this round call this analysis "AMENDMENT-4"; that name is taken by the validator-tolerance amendment of 10 Dec (AMENDMENT-4.md, kept unedited), so this one is AMENDMENT-5. PROTOCOL.md, AMENDMENT-2.md, AMENDMENT-3.md, AMENDMENT-4.md, their seals, runners and every earlier result stay unchanged. Evidence label for every number: released-output replay. All of it is exploratory.

## Why

The third panel review (11 Dec, 9 of 10 models answered) asked for one change above the others: compare the two modes by a within-cell regret, R = log(s / m), where m is the tightest sound bound a posterior offers and s is the bound a rule picks without knowing the true cost. R is a log ratio inside one cell, so the scale of each benchmark cancels and the 7 benchmarks can be paired. It answers the oracle objection to F(c) (F(c) uses the true cost to decide which draws count; R charges the rule for not knowing it). The review also asked for a constant safety-factor baseline as the control, a fixed denominator over all 7 benchmarks, one named primary soundness definition, Holm p values from enough replicates that the floor is not the binding limit, BayesPC as descriptive only with effective sample sizes beside every cell, and the effective sample size and per-block counts of the F(4) indicator behind the AMENDMENT-3 headline.

## Exposure before this seal

Seen before writing this file: every output of the sealed run and of AMENDMENT-2 and AMENDMENT-3, both AMENDMENT-3 validation records and the third panel review. In particular:

- The n = 1000 sound counts of all 28 Bayesian cells (AMENDMENT-3 B2). From them the critical quantile u of every cell under the primary definition below follows, and so do the rule's q values and its sound or unsound outcomes. I derived them while writing this file: in BayesWC the hybrid rule is unsound only on MedianOfMedians (q 0.041 against u 0.287) and the data-driven rule only on QuickSelect (q 0.956 against u 0.998). These outcomes are therefore not evidence of anything new.
- The AMENDMENT-2 F(c) curves at 41 log-spaced budgets. The smallest budget with a positive F(c) bounds m from above to within one grid step (a factor of about 1.33), so m was readable to that precision, though I did not read it.
- The sealed rule's log bound ratios by leading-coefficient order (results/extension/main/extension.json) and the AMENDMENT-2 refit and same-quantile slack values. These feed s under the leading-coefficient sensitivity below.
- One data check run before this file: no stored draw of any of the 28 Bayesian cells has a bound at n = 1000 of 0 or below, so every log here is defined. The runner repeats the check and stops if it fails.

Not computed before this seal: m, s or R under either definition, the safety-factor factors k, any R difference, interval, p value or Holm adjustment, the operating curve, and the effective sample sizes of the F(4) indicators and of log rho. tests/test_amend5.py uses synthetic draws only.

## Data and coverage target

The same 153 released files (digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de) and the 7 benchmarks with both modes (MapAppend, Concat, InsertionSort2, QuickSort, QuickSelect, MedianOfMedians, ZAlgorithm). Size paths and true costs as in src/hybrid_rescore.py. For a draw, rho = B(1000) / T(1000).

Coverage target of the inner interval: the quantity computed from the posterior of the one released MCMC run per cell, with Monte Carlo error over the stored draws as the only variation. The full interval adds resampling of the 7 benchmarks, treating them as exchangeable. Neither covers a fresh inference seed or other hyperparameters.

## Primary soundness definition

Primary: a bound is sound when B(1000) is at least T(1000) (tolerance 1e-9 times max(1, T)), because a user acts at an input size. Sensitivity: the Table 1 leading-coefficient definition. This choice holds for this amendment and is the recommendation for the findings.

## Analyses

### Cell quantities

For each cell (benchmark, method, mode), sort the stored draws by rho (primary) or by the leading coefficient (sensitivity), stable. Under either order the sound draws form the top of the list. k = number of unsound draws, M = draws, u = k / M (u = 1 when no draw is sound). m = rho of the draw at rank k, the tightest sound bound in the posterior; when no draw is sound, m = 1 (the true cost is the reference). The median is the draw at rank ceil(0.5 M), and the draw at quantile q is at rank ceil(q M) capped at M - 1 (src/qrule.py rank_at).

### Rules, each fitted on the other 6 benchmarks of the same mode and method

- Q, the quantile rule (the sealed rule's calibration under the primary order): q = the largest u among the 6 training cells; s_Q = rho at quantile q of the held-out cell. It never falls back, because u = 1 points at the top draw.
- K, the constant safety factor (the control): k = the largest of 1 / median rho among the 6 training cells, the smallest constant that makes every training median sound; s_K = k times the held-out median rho.

R = log(s / m) for each rule. R at least 0 means the reported bound is sound and R is the slack paid for not knowing the true cost; R below 0 means the reported bound is unsound and |R| is how far it falls short of the tightest sound bound. Loss L = |R|.

### Primary endpoint (direction sealed here)

BayesWC, primary definition: Delta_Q = the mean over all 7 benchmarks of L_Q(hybrid) minus L_Q(data-driven). Every benchmark contributes in every replicate, so the denominator is always 7. Sealed direction: Delta_Q below 0, the hybrid rule lands closer to the hybrid posterior's own tightest sound bound than the data-driven rule does to the data-driven one.

Control: Delta_K = the mean over 7 of L_Q(hybrid) minus L_K(data-driven). Sealed direction: below 0.

Reading rule: "the hybrid quantile rule lands closer to its own tightest sound bound" is stated only if the full 95% interval of Delta_Q lies below 0 and its Holm-adjusted p is below 0.05. If the interval lies above 0 with Holm p below 0.05, the opposite is reported as a missed sealed direction. Otherwise the result is inconclusive. The same rule reads the control.

### Intervals and tests

- Refitted two-level bootstrap. Each replicate resamples the stored draw sequence of all 14 BayesWC mode cells in non-overlapping blocks (src/qrule.py block_resample), re-sorts, recomputes u, m, medians and both rules for all 7 held-out benchmarks, then draws 7 benchmark indices with replacement for the full mean. The inner mean uses the 7 benchmarks once each. Main: blocks of 50, 200,000 replicates. Sensitivity: blocks 25 and 100, and the leading-coefficient definition at blocks of 50, 20,000 replicates each. Seeds 2026121201 upward in the runner's fixed order.
- Percentile 95% intervals. Two-sided p = min(1, 2 min(1 + #(d at most 0), 1 + #(d at least 0)) / (R + 1)). With 200,000 replicates the smallest raw p is 1.0e-5.
- Holm at familywise level 0.05 over 16 tests from the main bootstrap: Delta_Q and Delta_K (full), and for each of the 7 benchmarks the inner per-benchmark differences L_Q(hybrid) minus L_Q(data-driven) and L_Q(hybrid) minus L_K(data-driven). The smallest adjusted p is 16 times 1.0e-5 = 1.6e-4; any test at that value is reported as "p at the floor", not as an exact p.
- Counted in every replicate: unsound reports per rule and mode (of 7), and cells with no sound draw (where m = 1 is used).

### Descriptive (no inference)

- BayesPC: point values of every cell quantity, both rules, both definitions, with the effective sample sizes below beside each cell. No interval or test.
- Point values for BayesWC under both definitions; the hybrid K rule; R at q in 0.5, 0.9, 0.95 and 0.99; the share of draws sound and within 4 times (equal to AMENDMENT-3 B2 F at n = 1000, c = 4, recomputed as a check).
- Operating curve: for q in 0.01 to 0.99 in steps of 0.01, per method and mode, the mean over 7 of |log(rho(q) / m)| and the number of the 7 benchmarks sound at q.
- Effective sample size (Geyer initial monotone sequence, src/amend2.py ess) for all 28 Bayesian cells, of the n = 1000 sound indicator, the leading-coefficient sound indicator, the F(4) indicator under each definition and log rho. For QuickSort BayesWC, the per-block counts (blocks of 50, stored order) of draws sound by the leading coefficient and within 4 times, both modes.

## Scope limits

- One released MCMC run per cell; bootstrap seeds are not inference seeds. Fresh inference needs the authors' x86 Docker image (`docker build -t hybrid_aara .` in the artifact repository), out of scope on this laptop.
- 7 benchmarks: the full interval treats them as a sample from a population, which they are not; the inner interval is the honest Monte Carlo statement.
- m depends on the most extreme sound draw, so in cells with few sound draws (data-driven QuickSelect BayesWC has 3 of 1,600 at n = 1000) it varies a lot between replicates; the bootstrap includes that variation.
- The K rule uses the median only; other base quantiles are not tried.

## Outputs and failure handling

- Outputs: results/amendment-5/main/amendment5.json and progress.jsonl; receipt results/receipts/amendment5-main.json.gz; run record results/extension-run.json (the AMENDMENT-3 record kept byte for byte as results/extension-run.v3.json).
- The runner stops if any of the 4 seals is broken, the run directory exists or a bound is not positive. A crash keeps its log and progress file; a fix goes in AMENDMENT-6.md with a new run directory.
- Cost: numpy on CPU, about 5 minutes and under 2 GB, so it runs directly: `python3 scripts/run_amendment5_with_receipt.py main`.
- Validation stage, not this one: a second implementation that imports nothing from src/ or scripts/, and a clean rerun from a fresh clone and venv: `python3 scripts/run_amendment5_with_receipt.py rerun <fresh venv python> <fresh clone>/benchmark_suite`.
