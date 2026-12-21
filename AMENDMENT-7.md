# AMENDMENT-7: chain layout and draw retention of the released BayesWC draws (exploratory post-outcome diagnostic)

Date: 2026-12-11.

## Status

Exploratory post-outcome diagnostic. Every earlier output was seen before this file was written, so nothing here is confirmatory and no decision rule is attached. Locally frozen before any quantity in the Analyses section was computed on the released draws: `python3 -m prt seal <pkg> AMENDMENT-7.md src/amend7.py scripts/run_amendment7.py scripts/run_amendment7_with_receipt.py tests/test_amend7.py environment/uv.lock --out results/freeze-amendment-7.json --label amendment-7`. This is a local freeze, not an external preregistration. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-6.md, their seals, runners and every earlier result stay unchanged. Evidence label for every number: released-output replay.

## Why

Every draws-only interval in AMENDMENT-2 to AMENDMENT-6 resamples the stored draw sequence of a cell in blocks of consecutive stored draws, and every effective sample size there treats the stored sequence as one chain. The configs ask for 4 chains of 400 draws, the stored files mark no chain boundary, and 6 of 17 BayesWC cells store fewer than 1,600 draws (Concat hybrid stores exactly 1,200). If the stored order does not match the chains, those intervals and sample sizes rest on an untested layout. If draws are lost before scoring, the Table 1 denominator is the number of kept draws, not the configured 1,600.

## Layout read from the artifact code (before this seal, no released draw used)

Read in the artifact clone (private/src/hybrid_aara_artifact, file paths below are inside it):

1. raml/probabilistic_programming/stan_survival_analysis.ml: BayesWC calls PyStan 3 (`stan.build` with `random_seed` 1, then `sample` with `num_chains` and `num_samples` from config.json) and reads each parameter with `fit[name]`, transposed, so one row per posterior draw.
2. PyStan 3 `Fit.__getitem__` (stan/fit.py, identical in pystan 3.9.0 and 3.10.0 wheels, checked in cache/src/pystan-wheel): the draws array has shape (parameters, samples, chains) and is flattened with a C-order reshape, so the flat draw index j holds chain j mod 4 and iteration j div 4. A synthetic numpy check of the same two lines gives the order chain 0 iteration 0, chain 1 iteration 0, chain 2 iteration 0, chain 3 iteration 0, chain 0 iteration 1, and so on. So the 4 chains are interleaved draw by draw, not stored as blocks of 400.
3. raml/hybrid_aara/analysis_with_data.ml, `analyze_function_bayeswc`: each draw's predicted worst-case costs go to one linear program; `List.filter_map` keeps the feasible ones in order, and `merge_list_lp_feasible_solutions` folds them with `x :: xs`, which reverses the list. The JSON writer (hybrid_aara_pprint.ml, `write_distribution_and_analysis_time_to_json_file`) writes that list as is.

So stored draw i of a cell with M stored draws is the (M - 1 - i)-th feasible draw in Stan order, and 1,600 - M draws were dropped because their linear program was infeasible. With M = 1,600 the layout is exact: stored i has chain (1599 - i) mod 4 and iteration (1599 - i) div 4. With M below 1,600 the positions of the dropped draws are not in the file.

Consequences fixed here before any computation: a block of 50 consecutive stored draws is about 12 consecutive iterations of all 4 chains, not part of one chain; the 4 contiguous quarters of the stored file are 4 segments of iteration time (stored first = last iterations), not 4 chains; a lag of 4 in stored order is a lag of 1 within a chain.

## Data

The same 153 released files (digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de). Main scope: the 17 BayesWC cells (7 benchmarks in both modes, BubbleSort, Round and EvenSplitOddTail data-driven only). Draw counts and BayesPC configured and stored counts are recorded descriptively; BayesPC uses a different sampler (volesti) whose layout is not traced here and gets no chain analysis.

## Definitions

- Versions as in AMENDMENT-3 and AMENDMENT-5: lead = the paper's Table 1 rule (leading coefficient at least the true one); n1000 = B(1000) at least T(1000) with tolerance 1e-9 times max(1, T). rho = B(1000) / T(1000). EvenSplitOddTail has no true cost function in this package, so it has the lead version only.
- Per draw: S = sound (version), F4 = sound and rho at most 4. u = 1 - mean of S.
- Chain labels. Layout "end" (used for every cell): stored i is Stan index j = M - 1 - i, chain j mod 4, iteration j div 4. Exact when M = 1,600; when M is below 1,600 it is the layout in which every dropped draw came after the last kept one, so labels can be off for draws after the first real drop. Layout "three" (Concat hybrid only, where 1,200 = 3 x 400): one whole chain dropped, so the kept draws interleave 3 chains: kept rank r = M - 1 - i has chain r mod 3 and iteration r div 3.
- Layout check (descriptive, computed for every BayesWC cell): autocorrelation of the rank-normalised leading coefficient in stored order at lags 1 to 12. Under interleaving with positive within-chain autocorrelation, lag 4 is the largest of lags 1 to 6 in a cell with M = 1,600; the count of such cells is reported. Pre-set rule for Concat hybrid: the main labels are "three" if its lag-3 autocorrelation is larger than each of lags 1, 2, 4, 5 and 6, else "end"; the other layout is a sensitivity.
- Split R-hat: rank-normalised split R-hat (Vehtari, Gelman, Simpson, Carpenter and Buerkner 2021), the larger of bulk and folded, on 2 x (number of chains) half-chains in iteration order, for the leading coefficient and log rho. For the indicators S and F4, plain split R-hat on the 0/1 values; undefined when the indicator is constant. "Quarter R-hat": the same statistic with the 4 stored quarters as the groups (a stationarity check over iteration time). The conventional 1.01 cut is printed beside each value, not used as a decision.
- Multi-chain ESS: Stan's estimator on the split half-chains (average within-half autocovariance, Geyer initial positive and monotone sequence), for S, F4, the leading coefficient and log rho. Undefined when constant. The single-sequence ESS of AMENDMENT-2 and AMENDMENT-5 on stored order is recomputed beside it for comparison.
- ESS-corrected interval for a fraction p: Wilson 95% interval with n = ESS; when the indicator is constant, the Wilson interval with n = M is reported and marked as such. The naive Wilson interval with n = M is printed beside it.
- Per chain and per quarter: draws, S, u, F4 for both versions; for each both-mode benchmark and version, c* (AMENDMENT-3 Crossover) on chain c of each mode and on quarter c of each mode, c = 1 to 4 (pairs a hybrid chain with a data-driven chain of the same label; the pairing is arbitrary and only the spread is read).
- Draw retention: M, dropped = 1,600 - M, M / 1,600. The paper's Table 1 fraction is sound / M. Over the configured 1,600 draws the fraction lies between sound / 1,600 (every dropped draw counted as no bound) and (sound + dropped) / 1,600 (every dropped draw counted as sound); both ends are reported.

## Analyses

### A. Layout check and Concat hybrid labels

Autocorrelation table for 17 cells; the Concat hybrid rule above.

### B. Per-cell mixing and retention (17 BayesWC cells)

Everything in Definitions, per cell and version.

### C. Do the earlier draws-only intervals survive a chain-aware bootstrap?

Chain-stratified block bootstrap: in each replicate and cell, for each chain label, the chain's draws in iteration order are resampled in non-overlapping blocks of L iterations (qrule.block_resample on positions within the chain), so every replicate keeps each chain's draw count and no block crosses a chain. Main L = 12 iterations (about the 50 stored draws of the earlier blocks), 20,000 replicates; sensitivity L = 6 and 25, 10,000 replicates each, and the other Concat hybrid layout at L = 12, 10,000 replicates. Seeds 2026121401 upward in the runner's fixed order. Percentile 95% intervals.

- C1, AMENDMENT-3 quantities, 7 both-mode benchmarks, versions lead (AMENDMENT-3 "asymptotic") and n1000: hybrid S, data-driven S, S difference, hybrid F4, data-driven F4, F4 difference, c*. Compared with results/amendment-3/main/amendment3.json, bootstrap at block 50.
- C2, AMENDMENT-6 quantities, versions n1000 and lead (lead at L = 12 only): the draws-only interval of Delta_Q, Delta_K and Delta_KK on the 8 evaluation sets (all 7 and the 7 delete-one folds), with undefined replicates counted as in AMENDMENT-6. Compared with results/amendment-6/main/amendment6.json, n1000/50 and lead/50.

Survival, fixed here: a difference or contrast interval survives when the new interval is on the same side of 0 as the earlier one (both above, both below, or both containing 0). A c* interval survives when it agrees with the earlier one on whether it contains 1 and on whether each end is finite. A share interval (S or F4 of one cell) is reported with its width ratio only. Width ratio = new width / earlier width for every interval.

Primary readout (descriptive): the number of compared difference, contrast and c* intervals that survive at L = 12, out of the number compared, plus the largest split R-hat over the 17 cells for each variable.

## Scope limits

- One released MCMC run per cell; nothing here is a fresh inference seed. A fresh-seed rerun needs the RaML linear-program step (OCaml, Owl, CLP, volesti) as well as Stan, and the Stan seed is fixed at 1 in stan_survival_analysis.ml, so a new seed also needs a source edit and a rebuild. Not attempted here.
- With M below 1,600 the chain labels are a layout assumption; the "end" layout is exact only before the first real drop.
- Dropped draws are not observed; the 1,600-draw range only bounds what Table 1 would show if they were counted.

## Outputs and failure handling

- Outputs: results/amendment-7/main/amendment7.json and progress.jsonl; receipt results/receipts/amendment7-main.json.gz; run record results/extension-run.json (the AMENDMENT-6 record kept byte for byte as results/extension-run.v5.json).
- The runner stops if any of the 6 seals is broken, the run directory exists, a bound at n = 1000 is not positive, or a point Table 1 count differs from AMENDMENT-3's. A crash keeps its log and progress file; a fix goes in AMENDMENT-8.md with a new run directory.
- Cost: numpy on CPU, a few minutes and under 2 GB, so it runs directly: `python3 scripts/run_amendment7_with_receipt.py main`.
- Validation stage: a second implementation that imports nothing from src/ or scripts/, and a clean rerun `python3 scripts/run_amendment7_with_receipt.py rerun <fresh venv python> <fresh clone>/benchmark_suite`.
