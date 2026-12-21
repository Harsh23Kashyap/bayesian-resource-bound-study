# AMENDMENT-3: Table 1 under a tightness budget (exploratory)

Date: 2026-12-10, fix round 2, stage 9.

## Status

Locally frozen before any quantity below was computed on the released draws: `python3 -m prt seal <pkg> AMENDMENT-3.md src/amend3.py scripts/run_amendment3.py scripts/run_amendment3_with_receipt.py tests/test_amend3.py environment/uv.lock --out results/freeze-amendment-3.json --label amendment-3`. This is a local freeze, not an external preregistration. PROTOCOL.md, AMENDMENT-2.md, their seals (results/freeze.json, results/freeze-amendment-2.json), their runners and every earlier result stay unchanged. Evidence label for every number here: released-output replay. All of it is exploratory.

## Why

A second 8-model review of the public files (10 Dec) asked for one change above the others: Table 1 counts a posterior bound as sound however loose it is, so a high sound fraction can hide bounds that are many times the true cost. Table 1 under a tightness budget reports, for each benchmark and method, the share of posterior draws that are sound and also within c times the true cost. The review also asked for a finite-size version of soundness (Table 1 uses the leading coefficient only), intervals and multiplicity control on every difference, and a check that the sealed held-out rule's q values and counts follow from printed Table 1.

## Exposure before this seal

Seen before writing this file: every AMENDMENT-2 output. That includes the leading-coefficient F(c) point values and block-bootstrap intervals for all 14 cells at c in 1.25, 2, 4, 10, 100 and 1000 (blocks 25, 50, 100 for BayesWC; 10, 25, 50 for BayesPC; seeds 2026121001 upward), and the F(c) curves at 41 values of c, from which the crossover points could be read by eye. The QuickSort BayesWC values were read directly: hybrid 96.0% sound and 1.15% sound and within 4 times, data-driven 4.0% and 3.45%, difference -0.023 (95% interval -0.033 to -0.013, 10,000 replicates, blocks of 50). Not computed before this seal: any finite-size soundness (sections B2 and B3), the crossover c* and its interval, any p value or Holm adjustment, the ratio intervals, and section G. tests/test_amend3.py uses synthetic draws only.

## Data and coverage target

The same 153 released files (digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de). The 14 cells are the 7 benchmarks with both modes (MapAppend, Concat, InsertionSort2, QuickSort, QuickSelect, MedianOfMedians, ZAlgorithm) times 2 Bayesian methods (BayesWC, BayesPC); each cell compares the hybrid and the data-driven posterior. Size paths, true costs and leading-coefficient thresholds as in src/hybrid_rescore.py.

Coverage target of every interval: the quantity computed from the posterior of the one released MCMC run per cell, with Monte Carlo error over the stored draws as the only source of variation. It does not cover a fresh inference seed, a different benchmark set, or the hyperparameters. The two modes of a cell come from separate runs and are resampled independently.

## Analyses

Notation: for a draw, B(n) is its bound and T(n) the true worst-case cost at size n on the paper's size path; rho(n) = B(n) / T(n).

### B1. Leading-coefficient version (Table 1 under a tightness budget)

S = share of draws that are sound by Table 1's definition (leading coefficient at least the true one). F(c) = share of draws that are sound by that definition and have rho(1000) at most c, for c in 1.25, 2, 4 and 10. Per cell: S and F(c) for each mode, the counts behind them, and the hybrid minus data-driven difference.

### B2. Finite-size coverage at the paper's input sizes

For n in 10, 100 and 1000 (the sizes of the appendix gap tables): S_n = share of draws with B(n) at least T(n); F_n(c) = share with T(n) at most B(n) at most c T(n). Equality is tested with a tolerance of 1e-9 times max(1, T(n)).

### B3. Soundness at every size up to 1000

S_u = share of draws with B(n) at least T(n) at every integer n from 1 to 1000; F_u(c) = share of those with rho(1000) at most c.

### Crossover c*

For each cell and each of the 5 versions (B1; B2 at 10, 100, 1000; B3), with D(c) = F_hybrid(c) minus F_data-driven(c) for c of at least 1: c* is the smallest c such that D(c') is at least 0 for every c' of at least c. c* = 1 when the hybrid share is never behind; c* is infinite when the hybrid sound share S is below the data-driven one, so the hybrid never catches up. Computed exactly on the step functions (jumps at the rho values of sound draws).

### Intervals and tests

- Block bootstrap of the stored draw sequence of each mode cell, independently (src/qrule.py block_resample). Main blocks: 50 for BayesWC, 25 for BayesPC, with 20,000 replicates; sensitivity blocks 25 and 100 (BayesWC) and 10 and 50 (BayesPC), with 10,000 replicates. Seeds 2026121101 upward in the fixed order of the runner.
- Percentile 95% intervals for every S, F, difference and ratio F_hybrid / F_data-driven. For the ratio, replicates with a data-driven share of 0 count as infinite and are counted; its interval and the c* interval use the inverted empirical distribution (sample values, so an infinite end is printed as infinite).
- Two-sided bootstrap p value for each difference: min(1, 2 min(1 + #(d at most 0), 1 + #(d at least 0)) / (R + 1)), with R replicates.
- Multiplicity: Holm at familywise level 0.05 within each version (14 cells times 5 differences, S and F at 4 budgets: 70 tests), and again over all 5 versions together (350 tests), main blocks only. An effect floor is reported beside it: a difference counts as material only if it is Holm-significant within its version and its point value is at least 0.01 (1 percentage point) in absolute value.
- Block-length sensitivity: for each difference, whether the 95% interval excludes 0 with the same sign at all 3 block lengths.

### Headline readout (fixed here)

QuickSort BayesWC, leading-coefficient version, c = 4: F_hybrid, F_data-driven, the difference with its interval, the ratio with its interval, and the Holm-adjusted p value in its 70-test family. Reading rule: "hybrid has fewer sound bounds within 4 times the true cost" is stated only if the difference interval lies below 0 and the Holm-adjusted p value is below 0.05; otherwise the readout is reported as not established. The same readout at n = 1000 (B2) is reported beside it. Across the 14 cells, the count of cells where some budget c in 1.25 to 10 has a Holm-significant negative difference.

### G. The sealed held-out rule from printed Table 1

For the 4 arms (data-driven and hybrid, BayesWC and BayesPC) and both level ranks of the sealed rule: u_printed = 1 minus the printed Table 1 fraction (undefined at 0%); q_printed = the largest (or second-largest) u_printed among the other 6 benchmarks, fallback if a needed value is undefined; outcome_printed = sound if u_printed of the held-out benchmark is 0 or below q_printed, unsound if above, tied if equal and nonzero. Compared with the sealed q and outcome records (results/extension/main/extension.json): largest absolute q difference, and agreement out of 28 records per level rank.

### H. Records for narrowed claims

- C1: for Round and EvenOddTail, the threshold used on the linear coefficient (1 and 2), the constant in the authors' `find_invalid_input_coeffs` (benchmark_suite/<benchmark>/utility/report_posterior_distribution.py), and the sound counts against the printed values.
- C18: the number of extension leaf fields compared by each rerun (from results/rerun.json, results/rerun-2.json and AMENDMENT-2 E).
- C28: data-driven QuickSelect BayesWC sound-draw count, and the AMENDMENT-2 count of replicates with no sound draw, which src/amend2.py `interval` leaves out of the percentile.
- Chain layout: draws per cell against the configured chains times samples, and whether the blocks can line up with chain boundaries.

## Erratum notes on PROTOCOL.md (recorded here; PROTOCOL.md is not edited)

- The sealed Question section names the person whose question it is; public text refers to it as research question 1 (when an estimate is reliable enough to act on, and when a system should fall back).
- The sealed held-out rule is reported as a null result. Its q values and its sound, unsound and fallback counts follow from printed Table 1 (section G tests this), so they carry no evidence that the rule transfers. Its bootstrap deviates from PROTOCOL.md Methods 5: the outer step draws as many values as there are reporting benchmarks, from those benchmarks only (AMENDMENT-2 erratum).

## Scope limits

- One released MCMC run per cell; bootstrap seeds are not inference seeds. Fresh inference needs the authors' x86 Docker image (`docker build -t hybrid_aara .` in the artifact repository), which is out of scope on this laptop.
- BayesWC configs ask for 4 chains of 400 draws, and the stored sequence does not mark chain boundaries. In cells with fewer than 1,600 stored draws (the QuickSort cells have 1,596 and 1,562) blocks cannot be assumed to start at a chain boundary; H records which cells this affects. BayesPC cells are one walk of 200 to 300 stored draws.
- F(c) for c of at least 1 cannot exceed S; a sound share of 0 in one mode makes the ratio infinite or undefined, and these are counted rather than dropped.

## Outputs and failure handling

- Outputs: results/amendment-3/main/amendment3.json and progress.jsonl; receipt results/receipts/amendment3-main.json.gz; run record results/extension-run.json (the AMENDMENT-2 record kept byte for byte as results/extension-run.v2.json).
- The runner stops if any of the 3 seals is broken or the run directory exists. A crash keeps its log and progress file; a fix goes in AMENDMENT-4.md with a new run directory.
- Cost: numpy on CPU, expected under 15 minutes and under 4 GB, so it runs directly: `python3 scripts/run_amendment3_with_receipt.py main`.
- Validation stage, not this one: a second implementation that imports nothing from src/ or scripts/, and a clean rerun from a fresh clone and venv: `python3 scripts/run_amendment3_with_receipt.py rerun <fresh venv python> <fresh clone>/benchmark_suite`.
