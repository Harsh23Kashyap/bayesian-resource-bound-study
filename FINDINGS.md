# Findings

Study of Pham, Saad and Hoffmann, "Robust Resource Bounds with Static Analysis and Bayesian Inference", PACMPL 8 (PLDI 2024), Article 150, DOI 10.1145/3656380. This is a reanalysis of released outputs: every number re-scores the posterior samples of bounds that the authors released (one MCMC run per cell, as published), with scoring code written for this study from the paper's definitions. No new inference was run, so this is not a reproduction of the inference itself, and every bootstrap seed here resamples stored draws; none is an inference seed. Evidence label for every number: released-output replay, actual local execution, unless a line says otherwise. The study bears on research question 1: when is an estimate reliable enough to act on, and when should a system fall back.

The note gives an exact re-scoring of the released outputs first, then a Table 7 erratum candidate, then a check of the chain layout and draw retention behind every interval, then an exploratory tightness and regret diagnostic. The diagnostic does not meet a confirmatory bar: every amendment behind it was written after earlier outcomes were seen, both implementations of each analysis come from the same producer, and no new inference seed was run.

Copies used. Paper: paper.pdf from Zenodo record 10.5281/zenodo.10937074, 53 pages with appendices A to C, sha256 3a0ba59b8b22c186ad249e03510d0df99603fff01de164de39ec06b624c8db55; page numbers below refer to that copy (Table 1 on p. 19, Table 7 on p. 42, Table 8 on p. 45, Table 9 on p. 47). Released outputs: github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102, 153 files, combined digest 889d7b59e3da. Whether the Zenodo Docker image holds byte-identical files was not checked (Unrun).

Analysis records, each locally frozen before it was computed: PROTOCOL.md (9 Dec), AMENDMENT-2.md and AMENDMENT-3.md (10 Dec), AMENDMENT-5.md, AMENDMENT-6.md and AMENDMENT-7.md (11 Dec). Every amendment was written after earlier results had been seen, so all of them are exploratory; AMENDMENT-6 is an exploratory post-outcome diagnostic written after every AMENDMENT-5 output was seen. AMENDMENT-4.md only widened validator tolerances, and AMENDMENT-8.md only fixed the AMENDMENT-7 validator. No result below is confirmatory.

Two definitions, tagged on every number below:

- Leading-coefficient soundness (lead): the paper's Table 1 rule.
- Coverage at n = 1000 (n1000): the bound's value at n = 1000, the paper's largest input size, is at least the true cost there, B(1000) at least T(1000). AMENDMENT-5 named this definition after the n = 1000 counts of all 28 Bayesian cells had been seen, so it is a post hoc choice. It moves Concat data-driven BayesWC from 67.3% sound (lead) to 98.9% covering (1,582 of 1,600).

Inferential statements are made for BayesWC only. BayesPC cells hold 200 to 300 draws with effective sample sizes of log(bound / true cost) from 5.9 to 88.2, so BayesPC is shown as description, with no interval or test.

## Primary result: exact re-scoring of the released outputs (released-output replay)

- Table 1, fraction of sound inferred bounds (lead): 51 of 51 cells match the printed value at the printed precision, at tolerances set before scoring. Headline row: QuickSort BayesWC, 4.0% data-driven (64 of 1,596 draws) against 96.0% hybrid (1,500 of 1,562); printed 4% and 96%. Round and EvenOddTail (EvenSplitOddTail in the artifact) are scored on the linear coefficient with thresholds 1 and 2, the same constants as the authors' find_invalid_input_coeffs; their 6 cells match.
- Table 9, QuickSort relative gaps: 18 of 18 cells (54 of 54 numbers) match to two decimals. Hybrid BayesWC at n = 1000: 5.07 / 60.66 / 610.58 for the 5th / 50th / 95th percentiles, as printed.
- Appendix Tables 2, 3, 4, 6, 8, 9 and 11 match the released draws on 351 of 351 gap percentiles in a separately implemented check (the same producer wrote both implementations; the second imports none of the first). Table 10 (Round) matches 27 of 27 in the producer's record and is outside the 351. Table 5 (EvenOddTail) has no closed-form worst case here, so only the identical-number check applies to it.
- None of the authors' Python is imported by the scoring code.

Erratum candidate in the appendix (paper copy and commit as pinned above). Printed Table 7 (MedianOfMedians, p. 42) matches 0 of 54 numbers for MedianOfMedians and 54 of 54 for QuickSelect, and repeats Table 8 (p. 45) on 54 of 54 numbers. The released MedianOfMedians samples at commit 2020254 give a Hybrid BayesWC gap at n = 1000 of -0.27 / 0.25 / 3.04, against 2.48 / 31.90 / 328.10 printed. A copying slip in the appendix table is the candidate explanation; it stays a candidate until the GitHub files are checked against the Zenodo copy. Among the parsed values of the other appendix tables, no other exact duplicate was found (Tables 2 and 6 share 9 numbers, the Opt rows, and Tables 2 and 11 share 1).

### Beside it: the QuickSort tightness contrast (AMENDMENT-3, exploratory re-estimate)

Table 1 counts a bound as sound however loose it is. F(c) is the share of draws that are sound and at most c times the true cost at n = 1000; the crossover c* is the smallest budget from which the hybrid share is never below the data-driven one. The QuickSort BayesWC contrast at c = 4 was first seen in AMENDMENT-2 before AMENDMENT-3 was frozen, so this is a re-estimate, not a confirmation. Intervals are nominal percentile block-bootstrap ranges over the stored draws.

- Lead, the readout AMENDMENT-3 fixed: hybrid 1,500 of 1,562 sound (96.0%) but 18 of 1,562 (1.15%) sound and within 4 times the true cost; data-driven 64 of 1,596 sound (4.0%) and 55 of 1,596 (3.45%) within 4 times. Difference -0.0229, 95% range -0.0330 to -0.0134; ratio 0.33 (0.18 to 0.54); c* about 6.1 (5.2 to 7.4), on 18 qualifying hybrid draws.
- n1000: hybrid 1,562 of 1,562 covering and 28 of 1,562 (1.79%) within 4 times; data-driven 70 of 1,596 and 60 of 1,596 (3.76%). Difference -0.0197 (-0.0310 to -0.0088); ratio range 0.30 to 0.72; c* about 5.5 (4.7 to 6.5).
- Coverage target: Monte Carlo error over the stored draws of one released MCMC run per cell (blocks of 50, 20,000 replicates), not a fresh inference seed. Under lead the qualifying draws are rare and spread out: 18 hybrid draws fall in 14 of 32 blocks of 50 (at most 3 in a block; effective sample size of the indicator 1,599), and 55 data-driven draws in 26 of 32 (at most 4; 1,532).
- What is new here: a c* near 6 is close to what the paper already implies, since printed Table 9 gives a hybrid BayesWC 5th-percentile gap of 5.07 at n = 1000, a bound 6.07 times the true cost. The new part is the data-driven side: 55 of its 64 sound draws are within 4 times the true cost (60 of 70 under n1000), so the few sound data-driven bounds are tight ones.

## Chain layout and draw retention of the released BayesWC draws (AMENDMENT-7, exploratory post-outcome diagnostic)

Every draws-only range in this note resamples stored draws in blocks, and the configs ask for 4 chains of 400 draws. AMENDMENT-7 read the stored order from the artifact code, was sealed before any of its quantities was computed on the released draws, then checked every earlier draws-only range against a bootstrap that respects the chains and counted the draws each cell keeps. It was written after every earlier output was seen, so it is a diagnostic, not a test.

- Layout, from the code. BayesWC calls PyStan 3 with random_seed 1, and PyStan 3 flattens its (samples, chains) array in C order, so the 4 chains are interleaved draw by draw. Each draw then goes to a linear program, draws whose program is infeasible are dropped, and the merge step reverses the list. In a cell that keeps all 1,600 draws, stored draw i is chain (1599 - i) mod 4 at iteration (1599 - i) div 4, so a block of 400 stored draws is a quarter of iteration time, not a chain. In a cell that keeps fewer, the file does not say where the dropped draws sat.
- Layout, in the data. Stored-order autocorrelations of the rank-normalised leading coefficient are near 0 in 16 of 17 BayesWC cells (largest absolute value 0.067 over lags 1 to 12), so the interleaving cannot be seen there. ZAlgorithm hybrid shows it: lag 4, which is lag 1 within a chain, is 0.314 and lag 8 is 0.198, and its multi-chain effective sample size of the leading coefficient is 507 of 1,600, against 1,607 from the single-sequence estimate of AMENDMENT-2. Lag 4 is the largest of lags 1 to 6 in 3 of the 10 cells that keep all 1,600 draws. For Concat hybrid (1,200 = 3 times 400) the pre-set rule for a dropped whole chain (lag 3 the largest) did not fire, so its main labels assume every dropped draw came last; whether one whole chain was dropped cannot be told from the file, and the 3-chain layout is run as a sensitivity.
- Earlier ranges against a chain-aware bootstrap. Blocks of 12 iterations are resampled inside each chain (about the 50 stored draws of the earlier blocks), 20,000 replicates. 90 of 90 earlier draws-only ranges keep their side of 0 (for c*, whether the range contains 1): 42 of 42 AMENDMENT-3 rows (S difference, F(4) difference and c* on 7 benchmarks under both definitions) and 48 of 48 AMENDMENT-6 rows (Delta_Q, Delta_K and Delta_KK on 8 benchmark sets under both definitions). Width ratios, new over old: 0.87 to 1.22 for the AMENDMENT-3 rows, 0.96 to 1.09 (n1000) and 1.00 to 1.03 (lead) for AMENDMENT-6. Blocks of 6 and 25 iterations and the 3-chain Concat hybrid layout keep every row too. Examples: the QuickSort lead c* range 5.22 to 7.41 becomes 5.22 to 7.62, and the n1000 Delta_Q range on all 7, -2.966 to -2.129, becomes -2.965 to -2.111, with 933 of 20,000 replicates undefined (4.7%, against 4,309 of 100,000 before).
- Mixing. Rank-normalised split R-hat over 8 half-chains is at most 1.0036 for the leading coefficient and log rho (ZAlgorithm hybrid) and at most 1.0046 for the sound and within-4-times indicators (Concat hybrid, lead) across the 17 BayesWC cells; none is above the conventional 1.01. The same statistic over the 4 stored quarters, a check of stationarity over iteration time, is at most 1.0028.
- Per-chain Table 1 fractions (lead). QuickSort hybrid 0.951 to 0.977 over the 4 chain labels (about 390 kept draws each), QuickSort data-driven 0.030 to 0.050, Concat hybrid 0.953 to 0.980 (300 each under the main labels); the widest spread over the 17 cells is 0.053 (ZAlgorithm data-driven). On QuickSort lead the 18 hybrid draws within 4 times the true cost split 9, 1, 5 and 3 over the chains, and c* computed chain by chain (hybrid chain c paired with data-driven chain c, an arbitrary pairing read only for its spread) runs from 5.49 to 6.96, and quarter by quarter from 4.84 to 7.36. The c* near 6 rests on few draws, spread over all 4 chains.
- Effective-sample-size intervals. Wilson 95% intervals for the Table 1 fractions and the F(4) shares with n set to the multi-chain effective sample size differ from those with n set to the kept draws by at most 0.0020 per end (ZAlgorithm hybrid F(4), lead).
- Draw retention, the Table 1 denominator. 7 of 17 BayesWC cells keep fewer than the configured 1,600 draws: MapAppend hybrid 1,520, MapAppend data-driven 1,577, Concat hybrid 1,200, QuickSort hybrid 1,562, QuickSort data-driven 1,596, MedianOfMedians hybrid 1,598 and BubbleSort data-driven 1,588. Every printed Table 1 BayesWC fraction equals sound over kept draws (part of the 51 of 51 match above). Counted over the configured 1,600, with every dropped draw read as no bound at one end and as sound at the other: Concat hybrid, 96.7% (1,160 of 1,200), would lie between 72.5% and 97.5%; MapAppend hybrid, 100% (1,520 of 1,520), between 95.0% and 100%; QuickSort hybrid, 96.0% (1,500 of 1,562), between 93.75% and 96.1%; the other 4 cells move by less than 1 point. So for Concat hybrid a quarter of the posterior draws gave no bound, which a denominator of kept draws does not show.
- BayesPC stores half the configured hmc num_samples in all 17 cells (200 of 400; MedianOfMedians hybrid 300 of 600). The reason was not traced in code, and BayesPC gets no chain analysis.
- A slip in the sealed text: the AMENDMENT-7 Why section says 6 of 17 BayesWC cells keep fewer than 1,600 draws; the run shows 7 of 17 (6 of the 14 both-mode cells and BubbleSort data-driven). The sealed file is not edited.
- Checks. Point counts of S and F(4) match AMENDMENT-3 on 56 of 56. The first validation record of the second implementation failed and is kept: 14 of 15 checks passed, 1 of 210 bootstrap endpoints failed on an exact float comparison (the Concat n1000 lower c* endpoint, one unit in the last place apart, the same jump point), and 15 of 16 planted corruptions were rejected (a changed c* range passed because its width ratio was not checked). AMENDMENT-8, a validator-only fix written after that failure, gives 15 of 15 checks and 16 of 16 corruptions rejected. Clean rerun from a fresh clone (commit 202025425d37db2bcb84af010278cbfaa1158102) and a fresh no-cache venv: 8,281 of 8,281 leaf fields equal, timings excluded. Evidence labels: separately implemented local validation; clean rerun.

So the draws-only ranges in this note hold up when the chains are respected. They still describe one released run per cell, not a new inference seed.

## Exploratory diagnostic: within-cell regret of a calibrated quantile rule (AMENDMENT-5, with AMENDMENT-6 fixes)

Question: if a user picks one quantile of the posterior and carries it over from other programs, how far is the reported bound from the best bound the same posterior holds?

Result under the paper's own definition (lead, with m as the smallest rho among lead-sound draws): the mean difference in |R|, hybrid minus data-driven, is -1.18 over 7 BayesWC benchmarks (mean |R| 1.84 hybrid, 3.02 data-driven). Read over the 7 benchmarks as units it is inconclusive: t interval -2.49 to 0.13 (p 0.069), exact Wilcoxon signed-rank p 0.109, exact sign test p 0.45 (5 of 7 negative). With QuickSelect dropped it is +0.24, with a draws-only range of -1.77 to 0.28, so its sign is undetermined. The draws-only range on all 7, -2.38 to -0.90, is conditional on the 19,155 of 20,000 replicates where every cell has a sound draw; in the other 845 (4.2%) the contrast is undefined, a failure state reported beside it.

Definitions, n1000 unless tagged lead:

- For a draw, rho = B(1000) / T(1000). In a cell, m is the smallest rho among the draws that meet the definition: the mode's own best sampled sound draw. s is the bound the rule reports. Regret R = log(s / m), loss |R|. R is a distance to that best sampled draw, not the user's resource cost, and it weighs an unsound shortfall the same as slack.
- m is set per mode, so the two modes are measured against different targets, and m depends on how many draws a cell stores (Concat: 1,200 hybrid, 1,600 data-driven). The per-benchmark table prints m. The signed margin log(s/T), which needs no m, is printed beside it.
- Rule Q: q is the largest unsound share u among the other 6 benchmarks of the same mode, and s is the held-out posterior's draw at quantile q. Calibration uses the true costs of the 6 training benchmarks, so the rule assumes a labelled calibration corpus. On the held-out benchmark the true cost is used only to score s and to set m, never to choose s.
- Rule K: multiply the posterior median by the smallest constant that makes every training median sound. s_K need not be a stored draw, so a K report with R below 0 is not always unsound; in the point values every K report with R below 0 is also unsafe (s below T), so this does not change any count here.
- No sound draw: AMENDMENT-5 set m = 1 (the true cost) when a resampled cell had no sound draw, in 8,498 of 200,000 replicates. AMENDMENT-6 treats that as its own failure state: the contrast is undefined in that replicate, and intervals are conditional on the defined replicates, with the failure count beside them.
- Interval wording: the draws-only range (each benchmark once, stored draws resampled in blocks of 50) is a nominal, conditional Monte Carlo statement about these stored draws; its calibration for sample minima and extreme quantiles is not shown. The range that also resamples the 7 benchmarks is a sensitivity range only: the benchmarks are the authors' choice, not a sample from a population. Neither covers a fresh inference seed.

Under n1000 (post hoc definition), mean |R| over 7 BayesWC benchmarks, the full 2 by 2 (AMENDMENT-6, 100,000 replicates, conditional draws-only 95% ranges):

| Rule | Hybrid | Data-driven |
|---|---|---|
| Q (calibrated quantile) | 1.27 (1.16 to 1.33) | 3.85 (3.39 to 4.20) |
| K (safety factor on the median) | 1.50 (1.43 to 1.53) | 4.50 (4.43 to 4.62) |

- Delta_Q, mean of |R| hybrid Q minus |R| data-driven Q: -2.58. Small-sample tests on the 7 per-benchmark differences, treating benchmarks as exchangeable units: t interval -6.19 to 1.04 (p 0.13), exact Wilcoxon signed-rank p 0.078, exact sign test p 0.45 (5 of 7 negative). None excludes 0, so over the 7 benchmarks as units the contrast is inconclusive. The units are not fully independent either: each benchmark helps fit the rule that scores the other 6.
- Failure state: in 4,309 of 100,000 replicates (4.3%) some cell has no sound draw and Delta_Q is undefined. These are not random losses: they come from the sparse data-driven QuickSelect cell (3 covering draws of 1,600).
- Conditional draws-only range over the other 95,691: -2.97 to -2.13. Benchmark-resampled sensitivity range -5.57 to -0.33.

The control beside it, a constant safety factor on the data-driven median (k 76.8 on 6 of 7 held-out benchmarks, set by the QuickSelect training median, and 10.9 on QuickSelect):

- Delta_K, mean of |R| hybrid Q minus |R| data-driven K: -3.23, conditional draws-only -3.39 to -3.15, sensitivity range -5.40 to -1.23; t -6.13 to -0.33 (p 0.034), Wilcoxon p 0.078, sign test p 0.45.
- Mode within the K rule, Delta_KK (hybrid K minus data-driven K): -2.99, conditional draws-only -3.14 to -2.93; t -5.81 to -0.17 (p 0.041), Wilcoxon p 0.078, sign test p 0.45. The point values favour hybrid within each rule; the unit-level tests for the main Q contrast are inconclusive. Changing the rule moves each mode's mean |R| by 0.23 (hybrid) and 0.65 (data-driven) log units.

Safety and slack against the true cost, which need no m. Every mode and rule reports a bound at least the true cost on 6 of 7 benchmarks in all 100,000 replicates, but that count is fixed by construction: with q at the largest u of the other 6, only the benchmark with the unique largest u can be unsafe. So it is not a matched condition. The signed margin log(s/T) splits into two parts:

- Safe slack, mean over the 6 safe reports (Q): hybrid 1.74, data-driven 4.19 (K: 2.06 and 4.89).
- Unsafe shortfall, the one unsafe report (Q): hybrid on MedianOfMedians, -0.32; data-driven on QuickSelect, -1.59 (K: -0.03 and -1.95).
- Mean signed margin over all 7 (Q): hybrid 1.45 (range -0.32 to 3.33), data-driven 3.36 (-1.59 to 13.43, the maximum on Concat); K: 1.76 and 3.91.

The data-driven rule is looser where it is safe and falls further below the true cost where it is unsafe. Because m differs by mode, the difference in |R| is not slack alone.

Per benchmark (BayesWC, n1000; m for each mode, R for each mode's Q rule, the signed margin log(s/T) of each Q report, then the difference in |R|, hybrid minus data-driven Q, with its draws-only 95% range from AMENDMENT-5, which set m = 1 where a resampled cell had no sound draw):

| Benchmark | u hybrid | u data-driven | m hybrid | m data-driven | R hybrid Q | R data-driven Q | log(s/T) hybrid Q | log(s/T) data-driven Q | Difference (95% range) |
|---|---|---|---|---|---|---|---|---|---|
| MapAppend | 0.000 | 0.233 | 1.33 | 1.00 | 0.31 | 2.07 | 0.60 | 2.07 | -1.76 (-1.79 to -1.03) |
| Concat | 0.000 | 0.011 | 2.02 | 1.25 | 2.43 | 13.20 | 3.13 | 13.43 | -10.77 (-11.19 to -10.11) |
| InsertionSort2 | 0.000 | 0.411 | 1.23 | 1.00 | 0.24 | 3.70 | 0.45 | 3.70 | -3.46 (-4.61 to -2.53) |
| QuickSort | 0.000 | 0.956 | 1.89 | 1.02 | 2.70 | 1.95 | 3.33 | 1.97 | +0.74 (0.41 to 1.24) |
| QuickSelect | 0.000 | 0.998 | 1.06 | 1.60 | 2.76 | -2.06 | 2.82 | -1.59, unsafe | +0.70 (-0.19 to 1.04) |
| MedianOfMedians | 0.287 | 0.885 | 1.00 | 1.00 | -0.32 | 1.97 | -0.32, unsafe | 1.98 | -1.65 (-2.18 to -1.05) |
| ZAlgorithm | 0.000 | 0.863 | 1.00 | 1.00 | 0.13 | 1.98 | 0.13 | 1.98 | -1.85 (-2.31 to -1.04) |

- m is rho of the best sampled sound draw, so m of 1.00 means a stored draw sits within half a percent of the true cost at n = 1000. Hybrid m is above data-driven m on 4 of 7 benchmarks (MapAppend, Concat, InsertionSort2, QuickSort), so on those the hybrid target is looser.
- Hybrid is closer on 5 of 7 benchmarks. QuickSort goes the other way (+0.74), the same cell where hybrid has fewer bounds within 4 times the true cost above. QuickSelect's range includes 0, and MapAppend's point value, -1.76, sits at the edge of its own range.
- Concat contributes -10.77 of the 7-benchmark sum of -18.04, most of the gap: there the data-driven rule at q 0.998 reports a bound 676,936 times the true cost, a single tail draw, against a best covering draw of 1.25 times. The data-driven quantile sits at 0.998 because one benchmark, QuickSelect, has 3 covering draws of 1,600 (u 0.998); data-driven u runs from 0.011 (Concat) to 0.998, against 0 to 0.287 for hybrid.
- Each rule reports exactly 1 unsound bound of 7 in every replicate. With q equal to the largest u of the other 6, only the benchmark with the unique largest u can be unsound, so this count is an order-statistic identity, not evidence.
- Operating curve (described only, q from 0.01 to 0.99): the hybrid quantile is sound on 7 of 7 benchmarks from q 0.29 (mean |R| 1.23); the data-driven quantile is sound on at most 6 of 7 at any q in that range. At a common q of 0.99, mean |R| is 3.97 for hybrid and 2.82 for data-driven. This one descriptive point is consistent with the hybrid advantage coming from how low its calibrated quantile can stop; it does not show that hybrid posteriors are tighter at a common quantile.

## Delete-one-benchmark influence (AMENDMENT-6, exploratory post-outcome diagnostic)

For each benchmark d, the 6 others form the evaluation set, and for each held-out h among them both rules are refitted on the remaining 5 (BayesWC, n1000 unless tagged lead, 100,000 replicates, blocks of 50). Safe reports count s at least T(1000) out of 6; slack is the mean signed margin log(s/T) of the Q rule. Any two folds share 5 of their 6 benchmarks, so the 7 folds are not 7 independent checks.

| Dropped | Delta_Q | Draws-only 95% | Sensitivity range | Delta_K | Safe Q, hybrid / data-driven | Slack Q, hybrid / data-driven | Delta_Q, lead |
|---|---|---|---|---|---|---|---|
| none (all 7) | -2.58 | -2.97 to -2.13 | -5.57 to -0.33 | -3.23 | 6 / 6 of 7 | 1.45 / 3.36 | -1.18 |
| MapAppend | -2.71 | -3.17 to -2.28 | -6.17 to -0.12 | -3.06 | 5 / 5 | 1.59 / 3.58 | -1.08 |
| Concat | -1.21 | -1.65 to -0.75 | -2.52 to 0.04 | -2.34 | 5 / 5 | 1.17 / 1.68 | -1.31 |
| InsertionSort2 | -2.43 | -2.73 to -2.02 | -5.94 to 0.001 | -3.06 | 5 / 5 | 1.61 / 3.31 | -0.80 |
| QuickSort | -3.26 | -3.69 to -2.79 | -6.44 to -1.05 | -4.14 | 5 / 5 | 1.13 / 3.47 | -1.61 |
| QuickSelect | -1.34 | -1.53 to -1.22 | -4.18 to 0.62 | -2.12 | 5 / 5 | 1.22 / 2.16 | +0.24 |
| MedianOfMedians | -3.68 | -4.06 to -3.22 | -7.41 to -1.22 | -4.19 | 5 / 5 | 0.78 / 3.59 | -2.27 |
| ZAlgorithm | -2.67 | -3.07 to -2.24 | -6.16 to -0.07 | -3.14 | 5 / 5 | 1.64 / 3.59 | -1.07 |

- Under lead, with QuickSelect dropped, the point value is +0.24 and its draws-only range runs from -1.77 to 0.28, so the sign is undetermined under the paper's own definition.
- Under n1000 the point value stays below 0 in 7 of 7 folds (-1.21 to -3.68), and every conditional draws-only range excludes 0; the folds overlap, so this is one sensitivity pattern, not 7 confirmations. The benchmark-resampled sensitivity range includes 0 in 3 of 7 folds: drop Concat (upper end +0.040), drop QuickSelect (+0.619) and drop InsertionSort2 (+0.0012; +0.011 in the second implementation's stream).
- Dropping Concat refits to -1.21, the same as the earlier arithmetic, because Concat never sets q or the K factor.
- Dropping QuickSelect moves data-driven q from 0.998 to 0.956 (0.885 when QuickSort is held out). Held-out QuickSort's data-driven report is then unsafe (log(s/T) -0.72): with QuickSelect gone, QuickSort becomes the benchmark whose report falls below the true cost. Every fold has 5 of 6 safe reports for each mode and rule, again fixed by max-u calibration; hybrid's unsafe reports are shallow (log(s/T) -0.06 to -0.50 for Q) and data-driven's deeper (-0.72 to -2.34).
- Blocks of 25 and 100 move the n1000 interval ends by at most 0.018 (draws-only) and 0.072 (benchmark-resampled) over all 8 sets and 3 contrasts; at each block length, 0 of 48 intervals change whether they include 0.

## Sensitivity and method fixes

- Leading-coefficient m. AMENDMENT-5 set m to rho at rank k after sorting by the leading coefficient, which need not be the smallest rho among leading-coefficient-sound draws; its lead result, -1.40 (full -3.04 to 0.45), is for that different quantity and is superseded. With m as the smallest rho among sound draws, 6 of 14 cells change m (Concat hybrid 918 to 2.02, Concat data-driven 729 to 1.53, QuickSort hybrid 8.53 to 1.89), and the lead contrast is -1.18 as above.
- AMENDMENT-5 blocks of 25 and 100 (20,000 replicates each, m = 1 convention): benchmark-resampled ranges -5.62 to -0.33 and -5.59 to -0.31.
- AMENDMENT-5 second implementation with its own random stream: benchmark-resampled -5.575 to -0.339 (producer -5.569 to -0.325). Evidence label: separately implemented local validation.

BayesPC, descriptive only. Mean |R| 0.51 for the hybrid rule and 1.17 for the data-driven rule, and the data-driven rule uses q 1.000 (3 training benchmarks have no sound draw) and is unsound on 3 of 7.

| BayesPC cell | Draws hybrid / data-driven | ESS of log(bound / true cost), hybrid / data-driven | R hybrid Q | R data-driven Q | Covering and within 4 times at n = 1000, hybrid / data-driven |
|---|---|---|---|---|---|
| MapAppend | 200 / 200 | 34.5 / 44.0 | 0.42 | 0.98 | 194 / 193 |
| Concat | 200 / 200 | 23.7 / 88.2 | 2.50 | 3.86 | 0 / 45 |
| InsertionSort2 | 200 / 200 | 25.9 / 18.3 | -0.17, unsound | 0.42 | 115 / 42 |
| QuickSort | 200 / 200 | 6.7 / 32.4 | 0.16 | -0.84, unsound | 0 / 0 |
| QuickSelect | 200 / 200 | 58.8 / 29.4 | 0.05 | -0.29, unsound | 200 / 0 |
| MedianOfMedians | 300 / 200 | 5.9 / 48.5 | 0.06 | -1.50, unsound | 300 / 0 |
| ZAlgorithm | 200 / 200 | 53.5 / 76.1 | 0.22 | 0.31 | 200 / 56 |

For research question 1: on these 7 benchmarks, under the paper's own definition, the regret contrast is -1.18 and inconclusive over the benchmarks as units (t p 0.069), and its sign is undetermined once QuickSelect is dropped (+0.24). Under the post hoc n1000 definition, a calibrated hybrid BayesWC rule stops at a low quantile (u at most 0.287) and lands closer to each posterior's own best sampled sound draw (-2.58), with 6 of 7 safe reports in each mode, a count fixed by the calibration rule. The conditional Monte Carlo range about the released draws excludes 0 in every delete-one fold under n1000, but the 7 benchmarks as units do not (t p 0.13, Wilcoxon p 0.078), most of the gap is Concat, and QuickSort reverses.

## Table 1 under a tightness budget, all BayesWC cells (AMENDMENT-3, exploratory)

| BayesWC cell | Draws hybrid / data-driven | Covering at n1000 | Within 4 times, n1000 | c*, n1000 (95% range) | Within 4 times, lead | c*, lead |
|---|---|---|---|---|---|---|
| MapAppend | 1,520 / 1,577 | 1,520 / 1,210 | 1,505 / 1,203 | 2.37 (2.30 to 2.43) | 1,505 / 1,073 | 2.21 (2.14 to 2.26) |
| Concat | 1,200 / 1,600 | 1,200 / 1,582 | 99 / 18 | 2.37 (2.10 to 2.48) | 98 / 7 | 2.02 (1 to 2.28) |
| InsertionSort2 | 1,600 / 1,600 | 1,600 / 942 | 1,598 / 850 | 1.57 (1.53 to 1.60) | 1,598 / 831 | 1.56 (1.53 to 1.59) |
| QuickSort | 1,562 / 1,596 | 1,562 / 70 | 28 / 60 | 5.49 (4.65 to 6.47) | 18 / 55 | 6.09 (5.22 to 7.41) |
| QuickSelect | 1,600 / 1,600 | 1,600 / 3 | 104 / 3 | 1 (1 to 1) | 77 / 3 | 1.63 (1 to 2.04) |
| MedianOfMedians | 1,598 / 1,600 | 1,139 / 184 | 1,057 / 176 | 1 (1 to 1.01) | 1,057 / 176 | 1 (1 to 1.01) |
| ZAlgorithm | 1,600 / 1,600 | 1,534 / 219 | 1,454 / 213 | 1 (1 to 1.003) | 1,454 / 213 | 1 (1 to 1.003) |

- The table prints c* as recorded, to two decimals; on QuickSort the lead value rests on 18 qualifying hybrid draws, so read it as about 6.1.
- BayesWC effective sample sizes of log(bound / true cost) are 1,140 to 1,690 per mode cell.
- Hybrid is never behind at any budget (c* = 1) on 3 of 7 BayesWC cells under n1000 and 2 of 7 under lead.
- The hybrid sound share is at least the data-driven one on all 7 BayesWC cells under lead, as in Table 1.
- Multiplicity, for the record only. AMENDMENT-3 computed Holm-adjusted p values over each 70-test version (14 cells, BayesPC included, times S and 4 budgets). They are percentile-bootstrap sign proportions whose calibration for short, dependent samples is not shown, the smallest sits at the replicate floor (70 times 2 / 20,001 = 0.0070), and Holm within the 70 does not adjust for choosing a cell. No conclusion here rests on them; the rejection tallies are in the AMENDMENT-3 record.
- BayesPC, descriptive: the largest crossover is Concat BayesPC, where 0 of 200 hybrid draws are within 4 times the true cost under lead against 44 of 200 data-driven (45 under n1000), c* 461, on effective sample sizes of 23.7 (hybrid) and 88.2 (data-driven).
- Concat BayesWC, the bound the sealed rule picks (lead order): about 2,200 times the true cost for hybrid (q 0.287) and 2,600 times for data-driven (q 0.998). That describes the selected bound only: 98 of 1,200 hybrid draws and 7 of 1,600 data-driven draws are lead-sound and within 4 times (99 and 18 under n1000). Table 4 prints a data-driven BayesWC median gap of 931.52 for Concat at n = 1000 and matches the released draws on 54 of 54 numbers, so these loose bounds are on the paper's own scale.

## The sealed held-out rule: a disclosed failed output

The rule sealed in PROTOCOL.md (lead): q is the largest unsound share u among the other 6 benchmarks, and the endpoint is the mean over 7 benchmarks of D = log(hybrid bound / data-driven bound) at n = 1000, BayesWC.

- Point value: -0.501 (ratio 0.61). The sealed hypothesis (hybrid looser, interval lower end above log 1.25 = 0.223) is not supported. At the second-largest u the sign flips to +0.27 (ratio 1.31).
- Its bootstrap did not follow PROTOCOL.md Methods 5: the outer step drew as many values as there were reporting benchmarks, from those only, instead of resampling the 7, so the estimand changes across replicates (in 902 of 20,000 replicates only QuickSelect is paired, and those drive the upper end). The printed interval, -3.02 to 4.36 in log units (ratio 0.049 to 78.5), is kept as the output of that bootstrap, with no claimed coverage. The first separately implemented validator, with a different outer step, gave an upper end of 4.25.
- Beside it, the fixed-denominator range (AMENDMENT-2): over the 5 benchmarks where both sealed bounds are sound (MapAppend, Concat, InsertionSort2, QuickSort, ZAlgorithm), with each quantile fixed, the mean of D is -1.11 (ratio 0.33), nominal 95% range -3.88 to 0.045 (ratio 0.021 to 1.05) at blocks of 50; upper ends 0.038 and 0.008 at blocks of 25 and 100, and 0.106, 0.065 and 0.082 in the second implementation's stream. Inconclusive, close to the line.
- Its q values and its sound, unsound and fallback counts follow from printed Table 1 alone: setting u to 1 minus the printed Table 1 fraction agrees with the sealed records on 28 of 28 at each of 2 level ranks (largest q difference 0.0003). So the seal protected only D.
- Per-benchmark D: MapAppend -1.49, Concat -0.15, InsertionSort2 -3.25, QuickSort 1.18, QuickSelect 4.35, MedianOfMedians -2.30, ZAlgorithm -1.85. QuickSort was scored before the seal; without it the mean is -0.78.
- Precision heuristic (authored diagnostic): the 7 per-benchmark values have a standard deviation of 2.58, so a t interval with 6 degrees of freedom, assuming independence, would exclude 0 only for a mean beyond about 2.39 in absolute value. The observed -0.50 is inside it, so the result is inconclusive.

Counts by arm (an order-statistic identity, not evidence):

| Arm | Sound | Unsound | Fallback |
|---|---|---|---|
| Data-driven BayesWC (q 0.998 on 6 of 7) | 6 | 1 | 0 |
| Hybrid BayesWC (q 0.287 on 6 of 7) | 6 | 1 | 0 |
| Data-driven BayesPC | 0 | 0 | 7 |
| Hybrid BayesPC (q 0.425 on 6 of 7) | 6 | 1 | 0 |

Data-driven BayesPC falls back on 7 of 7 because 3 training benchmarks have no sound draw in that arm.

## AMENDMENT-2: slack and same-quantile comparisons (exploratory, lead)

Ranges are nominal percentile 95% ranges from 10,000 block-bootstrap replicates of the released draws, blocks of 50. The 98 difference ranges of AMENDMENT-2 carry no multiplicity correction.

- Per benchmark, a larger share of hybrid draws is lead-sound on 7 of 7 BayesWC benchmarks (differences 0.29 to 0.98, every range excluding 0). BayesPC is described only.
- 0 of 56 BayesWC per-benchmark range conclusions (7 benchmarks, 8 statistics) change between blocks of 25, 50 and 100.
- Slack among lead-sound BayesWC draws, median log(bound / true cost), hybrid minus data-driven. This conditions on the truth (the sound data-driven draws are a selected tail just above the true cost), so it is a description, not a choice a user could make. QuickSort +3.51 (3.29 to 3.75), on 1,500 and 64 sound draws. QuickSelect +3.05 on 3 sound data-driven draws of 1,600; 479 of 10,000 replicates had none left, so no range is given. MapAppend +0.42 (0.40 to 0.44), MedianOfMedians +0.10 (0.04 to 0.17), InsertionSort2 +0.07 (0.03 to 0.10), ZAlgorithm -0.03 (-0.10 to 0.02), Concat -0.57 (-0.97 to -0.30).
- Same quantile, BayesWC, all 7 benchmarks: geometric-mean ratio hybrid over data-driven 21.0 at q 0.50, 9.4 at q 0.90 and 9.7 at q 0.95; every full range includes 1 (0.54 to 235, 0.86 to 86.7, 0.49 to 91.5), so this is inconclusive over benchmarks. Data-driven is unsound on QuickSort and QuickSelect at q 0.90 and 0.95, so these ratios mix slack with soundness. Where both bounds are sound at q 0.90, 1.42 (0.235 to 2.38, 5 benchmarks, inconclusive).
- Soundness with the rule refitted in every replicate: data-driven BayesWC 6 sound and 1 unsound in 9,570 of 10,000 replicates, 6 fallback in 430; hybrid BayesWC 6 sound and 1 unsound in 10,000 of 10,000.
- Mixing: BayesWC lag-1 autocorrelation of the leading coefficient -0.03 to 0.01, effective sample sizes 1,070 to 1,677. BayesPC lag-1 -0.35 to 0.95, effective sample sizes 6 to 137 (6 of 300 draws for hybrid MedianOfMedians, 7 of 200 for hybrid QuickSort). AMENDMENT-7 reads the order from the code: the 4 chains are interleaved draw by draw, so these single-sequence estimates run across 4 chains; for ZAlgorithm hybrid the multi-chain estimate is 507, against 1,607 here.

## Secondary analyses of the sealed rule

- Adding the 3 data-driven-only benchmarks (BubbleSort, Round, EvenOddTail) to data-driven training, or dropping the MedianOfMedians Hybrid BayesPC cell whose theta1 was set by hand (Appendix B.2): mean D unchanged at -0.501.
- Ordering draws by predicted cost at n = 1000 instead of the leading coefficient: data-driven BayesWC falls back on 6 of 7 and is sound only on Concat (D -7.93).
- Doubled bootstrap blocks: -3.00 to 4.33. 10 bootstrap seeds of 2,000 replicates: per-seed ends vary by 0.24 log units at the lower end and 0.08 at the upper end, more than the 0.05 the protocol expected.

## Checks on the result

All second implementations were written by the same producer as the first, import nothing from src/ or scripts/, and are called separately implemented, not independent. There is no independent validator.

- AMENDMENT-7 second implementation: the first record failed (14 of 15 checks) and is kept; under the validator-only fix of AMENDMENT-8 it passes 15 of 15 and rejects 16 of 16 planted corruptions. Clean rerun: 8,281 of 8,281 leaf fields equal.
- AMENDMENT-6 second implementation: passes 15 of 15 checks and rejects 20 of 20 planted corruptions; 3,028 point values, the small-sample tests and the influence table recompute exactly; its own stream gives all 7 draws-only -2.966 to -2.130 (producer -2.966 to -2.129) and 4,355 undefined replicates of 100,000 (producer 4,309). Clean rerun from a fresh clone (commit 202025425d37db2bcb84af010278cbfaa1158102) and a fresh no-cache venv (CPython 3.12.13, numpy 2.1.3): 6,810 of 6,810 leaf fields equal, timings excluded. Evidence labels: separately implemented local validation; clean rerun.
- AMENDMENT-5 second implementation: passes 20 of 20 checks and rejects 20 of 20 planted corruptions; its development went through 4 smoke runs, none kept as a record. Clean rerun: 4,086 of 4,086 leaf fields equal.
- AMENDMENT-3 clean rerun: 19,548 of 19,548 leaf fields equal. AMENDMENT-3 second implementation: the first record did not pass; 19 of 21 checks passed and 2 Monte Carlo comparisons failed (every exact check passed), and it is kept. Under the tolerances AMENDMENT-4.md widened after that failure it passes 21 of 21 and rejects 19 of 19 corruptions.
- AMENDMENT-2: second implementation 30 of 30 checks, 18 of 18 corruptions rejected; clean rerun 7,251 of 7,251 fields equal.
- Sealed run: the validator passes 36 of 36 checks and rejects 13 of 13 corrupted inputs after a validator-only fix (AMENDMENT-1; the first record, 35 of 36, is kept). Clean reruns: all 994 reproduction fields and all 587 compared extension leaf fields equal, twice.
- PROTOCOL.md is unchanged since its seal (sha256 948850c31de2 in results/freeze.json, 2026-12-09T01:17:03+0530 local time). Each seal is a local freeze, not an external preregistration.

## What failed

- The sealed hypothesis (hybrid looser at its own held-out quantile) is not supported, and its bootstrap did not follow the protocol, so its interval is a failed output with no claimed coverage.
- The extension does not meet a confirmatory bar: the only sealed hypothesis failed, every positive result comes from amendments written after outcomes were seen, there is no independent validator and there are no new inference seeds.
- The 6 of 7 sound counts, first read as the rule transferring, follow from printed Table 1, and the 6 of 7 safe counts of the regret rules follow from max-u calibration.
- Under the paper's own definition the regret contrast (-1.18) is inconclusive over the 7 benchmarks as units (t p 0.069), and with QuickSelect dropped its sign is undetermined (+0.24, -1.77 to 0.28). Under n1000 it does not exclude 0 when the 7 benchmarks are treated as units (t, Wilcoxon and sign tests).
- In 4,309 of 100,000 replicates (n1000) and 845 of 20,000 (lead) the regret contrast is undefined because a cell has no sound draw.
- AMENDMENT-5's leading-coefficient m was the wrong quantity, and its m = 1 substitution changed the estimand in 8,498 of 200,000 replicates; both are fixed in AMENDMENT-6.
- Monte Carlo spread across seeds for the sealed interval was larger than the protocol expected (0.24 log units against 0.05).
- Three first validation records failed (the sealed run's on a validator bug, AMENDMENT-3's on 2 Monte Carlo tolerances, AMENDMENT-7's on an exact float comparison of 1 of 210 endpoints and one missed planted corruption); all three are kept.
- For Concat hybrid, whether a whole chain was dropped cannot be told from the stored file.

## Limits

- One released MCMC run per cell. Every interval resamples stored draws; none says anything about new inference seeds, other hyperparameters or other programs.
- 7 benchmarks with both modes, chosen by the authors, and 6 per delete-one fold. The benchmark-resampled ranges treat them as a sample from a population, which they are not. The small-sample tests treat the 7 differences as independent, but each benchmark helps fit the rule used to score the others.
- Coverage at n = 1000 was named after the counts were seen. The q values and the unsound outcomes of AMENDMENT-5 were derivable from those counts before its seal; every AMENDMENT-5 point value, including s as a multiple of T(1000), was seen before AMENDMENT-6 was frozen.
- Calibration of q uses the training benchmarks' true costs.
- m is each mode's own best sampled sound draw, so it differs by mode and by stored draw count; |R| compares distances to different targets.
- The bootstrap ranges are percentile ranges applied to extremes (a sample minimum and a 0.998 quantile); their null calibration is not shown, and some point values sit at the edge of their own range.
- Conditioning on defined replicates removes exactly those where a sparse cell (data-driven QuickSelect, 3 covering draws of 1,600) has none; 4,309 of 100,000.
- BayesPC cells have effective sample sizes as low as 5.9; nothing inferential is claimed for them.
- The chain labels are exact only in the 10 of 17 BayesWC cells that keep all 1,600 draws; in the other 7 the positions of the dropped draws are not in the file, and the labels assume they came last. The draw-retention ranges bound the Table 1 fractions over the configured draws; they do not say which draws were dropped or why a given linear program was infeasible.
- Ratio intervals in AMENDMENT-3 count a replicate with a data-driven share of 0 as infinite, which mixes positive over zero with zero over zero; the QuickSort BayesWC F(4) ratio interval had no such replicate. 42 point ratios are 0 over 0 and read as undefined. 624 draw and threshold pairs lie within the 1e-9 equality tolerance of finite-size soundness.
- The released files come from GitHub commit 202025425d37db2bcb84af010278cbfaa1158102, which has no licence file; they are kept private. The CC-BY-4.0 Zenodo record 10.5281/zenodo.10937074 packages the artifact in a Docker image (about 2.87 GB) that was not downloaded in full, so the claims here are pinned to the GitHub commit, not to the Zenodo copy.

## Unrun

- Fresh BayesWC and BayesPC inference with a new seed (the next step). The Dockerfile's toolchain does not fit this laptop without Docker: OCaml 4.06.0 (older than Apple-silicon support), core v0.11.3, Intel oneAPI MKL (x86 only), an x86-64 Clp 1.17.9 binary and PyStan 3 (the Dockerfile lists PyStan, not CmdStan). The Stan seed is also fixed at 1 in raml/probabilistic_programming/stan_survival_analysis.ml (line 77), so a fresh seed needs a source edit. No native install was attempted. On an x86-64 Linux machine: `docker build -t hybrid_aara .` in the artifact repository, change random_seed, rerun QuickSort BayesWC and compare it with the released QuickSort before any other cell.
- Why BayesPC stores half its configured draws (not traced in code).
- Byte comparison of the GitHub files with the Zenodo copy: `curl -L -o cache/datasets/zenodo-10937074-hybrid-aara/hybrid_aara.tar.gz "https://zenodo.org/records/10937074/files/hybrid_aara.tar.gz?download=1"`, then `tar -tzf` on the image layers and sha256 of every `inference_result.json`, `input_data.json` and `config.json`. The download stopped at about 15 MB.
- Citing-works novelty check: `curl "https://api.openalex.org/works?filter=cites:W4399850761&per-page=50"` (HTTP 429 three times).
