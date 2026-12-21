# Claims

Every sentence and number that may appear on the site or in the email. Evidence pointers are JSON pointers into files in this package; claims.json holds the same list with the display values. C1 to C3, C20, C36 and C81 are the exact re-scoring of the released outputs and the Table 7 erratum candidate; C23 to C38 come from AMENDMENT-2, C39 to C50 from AMENDMENT-3, C51 to C64 and C67 from AMENDMENT-5 and C68 to C80 from AMENDMENT-6 (all exploratory, each frozen before it was computed; AMENDMENT-6 is a post-outcome diagnostic). C82 states that the extension does not meet a confirmatory bar and C83 lists the next unrun checks. C84 to C94 come from AMENDMENT-7, the chain layout and draw-retention check (an exploratory post-outcome diagnostic, frozen before it was computed), with its validation under AMENDMENT-8 and its clean rerun. Each claim is tied to a soundness definition (leading-coefficient soundness or coverage at n = 1000, C65). 16 claim texts do not name it, and their evidence fixes it: leading-coefficient soundness (the paper's Table 1 rule, and the rule of PROTOCOL.md, AMENDMENT-2 and the AMENDMENT-3 headline) for C1, C2, C11, C12, C14, C22, C28, C30 to C34 and C40; coverage at n = 1000 for C59, C60 and C63; C50 does not depend on a definition. The regret claims call the draws-only range conditional on the defined replicates, report the undefined replicates as a failure state, and quote the benchmark-resampled range as a sensitivity range; no claim rests on a Holm-adjusted p, BayesPC is description only, and validation claims say separately implemented.

## C1

All 51 Table 1 cells (fraction of sound inferred bounds) match the printed values when the released posterior samples of bounds are re-scored. Round and EvenOddTail are scored on the linear coefficient with thresholds 1 and 2, the same constants as the authors' find_invalid_input_coeffs; their 6 cells match.

- Label: released-output replay
- Evidence: results/reproduction/main/reproduction.json#/summary/table1; results/reproduction/main/reproduction.json#/table1; results/amendment-3/main/amendment3.json#/H_records/C1_round_evenoddtail; results/amendment-4-validation.json#/checks/17

## C2

QuickSort BayesWC: 4.0% of data-driven draws are sound (64 of 1596) against 96.0% of hybrid draws (1500 of 1562); the paper prints 4% and 96%.

- Label: released-output replay
- Evidence: results/reproduction/main/reproduction.json#/table1/20; results/reproduction/main/reproduction.json#/table1/21; results/baseline-dev/baseline-dev.json

## C3

All 18 QuickSort Table 9 cells (54 numbers) match to two decimals; Hybrid BayesWC at n = 1000 gives relative gaps of 5.07, 60.66 and 610.58 at the 5th, 50th and 95th percentiles.

- Label: released-output replay
- Evidence: results/reproduction/main/reproduction.json#/summary/table9; results/reproduction/main/reproduction.json#/table9/15

## C4

The sealed held-out rule, kept as a disclosed failed output: with the quantile chosen on the other 6 benchmarks, the hybrid BayesWC bound at n = 1000 is on average 0.61 times the data-driven bound (mean log ratio -0.501). Its bootstrap did not follow PROTOCOL.md Methods 5, so the printed 95% interval of 0.049 to 78.5 over 7 benchmarks carries no claimed coverage.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/primary/ratio; results/extension/main/extension.json#/primary/mean_log_ratio_diff; results/extension/main/extension.json#/primary/ratio_interval95_full; results/extension/main/extension.json#/primary/pairs; PROTOCOL.md; AMENDMENT-3.md

## C5

In log units that printed interval is -3.02 to 4.36 over benchmarks and draw blocks (-1.68 to 4.36 over draws only); its estimand changes across replicates, since in 902 of 20,000 replicates only QuickSelect is paired.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/primary/interval95_full; results/extension/main/extension.json#/primary/interval95_inner; results/posthoc/pair-counts/pair-counts.json#/pairs_per_replicate

## C6

The sealed hypothesis, that hybrid is looser with the interval lower end above log 1.25 = 0.223, is not supported.

- Label: released-output replay
- Evidence: PROTOCOL.md; results/extension/main/extension.json#/primary/interval95_full

## C7

Per-benchmark log ratios: MapAppend -1.49, Concat -0.15, InsertionSort2 -3.25, QuickSort 1.18, QuickSelect 4.35, MedianOfMedians -2.30, ZAlgorithm -1.85; without QuickSort, the development slice, the mean is -0.78.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/primary/per_benchmark_log_ratio_diff

## C8

Precision heuristic: the 7 per-benchmark values have a standard deviation of 2.58, so a t interval assuming independence would exclude 0 only for a mean beyond about 2.39; this is a rough half-width, not a power calculation, and the observed -0.50 is inside it.

- Label: authored diagnostic
- Evidence: results/extension/main/extension.json#/primary/per_benchmark_log_ratio_diff

## C9

In both BayesWC arms the rule reports an unsound bound on 1 of 7 benchmarks, the one with the largest critical quantile u: QuickSelect for data-driven (u 0.998 against QuickSort's 0.960; first unsound at 0.1 times the largest training size) and MedianOfMedians for hybrid (u 0.287 against ZAlgorithm's 0.041; at 0.011 times). These counts are an order-statistic identity and follow from printed Table 1.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/counts; results/extension/main/extension.json#/arms/data_driven~1bayeswc/QuickSelect; results/extension/main/extension.json#/arms/hybrid~1bayeswc/MedianOfMedians; results/amendment-2/main/amendment2.json#/A_identity/data_driven~1bayeswc~1level_rank_0; results/amendment-2/main/amendment2.json#/A_identity/hybrid~1bayeswc~1level_rank_0; results/amendment-3/main/amendment3.json#/G_printed_table1_rule/agree_total

## C10

Rule quantiles: data-driven BayesWC 0.998 and hybrid BayesWC 0.287 on 6 of 7 held-out benchmarks; hybrid BayesPC 0.425 on 6 of 7, unsound on InsertionSort2 at q 0.0.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/arms

## C11

Data-driven BayesPC falls back on 7 of 7 held-out benchmarks, because 3 training benchmarks have no sound draw in that arm.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/counts/data_driven~1bayespc; results/reproduction/main/reproduction.json#/table1

## C12

Using the second-largest training fraction gives a mean log ratio of 0.27, with 5 sound and 2 unsound of 7 in both BayesWC arms; 2 is again the most the rule can report at that level, and the sign of the primary flips from -0.501 to +0.27. This level was listed under Secondary measures in the sealed protocol.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/secondary/level_rank_1; results/amendment-2/main/amendment2.json#/A_identity/data_driven~1bayeswc~1level_rank_1/max_unsound_by_construction

## C13

Dropping the MedianOfMedians Hybrid BayesPC cell, whose theta1 was set by hand, and adding the 3 data-driven-only benchmarks to training each leave the primary at -0.501.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/secondary/drop_mom_hybrid_bayespc; results/extension/main/extension.json#/secondary/dd_train_with_dd_only

## C14

Ordering draws by predicted cost at n = 1000, u is the smallest k/M from which every draw in that order is sound, and is undefined when the highest-cost draw is unsound. Data-driven BayesWC Concat has an unsound highest-cost draw, so data-driven BayesWC falls back on 6 of 7 and is sound only on Concat (one pair, D -7.93); hybrid BayesWC is sound on 7 of 7.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/secondary/order_by_gap_n1000; results/amendment-2/main/amendment2.json#/A_cost_order_u/data_driven~1bayeswc/Concat; results/amendment-2/main/amendment2.json#/A_cost_order_single_pair/Concat

## C15

Doubled bootstrap blocks give a full interval of -3.00 to 4.33.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/secondary/block_length_alt

## C16

Post hoc: in 902 of 20,000 replicates only QuickSelect is paired; over the 19,098 replicates with all 7 pairs the interval is -3.04 to 1.30.

- Label: authored diagnostic
- Evidence: results/posthoc/pair-counts/pair-counts.json#/pairs_per_replicate; results/posthoc/pair-counts/pair-counts.json#/interval95_full_replicates_with_ge4_pairs

## C17

10 bootstrap seeds of 2000 replicates; per-seed interval ends vary by 0.24 log units at the lower end and 0.08 at the upper end.

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/primary/per_seed

## C18

A clean rerun from a fresh clone and a no-cache environment reproduced all 994 reproduction fields and all 587 compared extension leaf fields exactly (the run-time field is not compared).

- Label: clean rerun
- Evidence: results/rerun.json#/matched; results/rerun.json#/compared; results/amendment-2/main/amendment2.json#/E_reconcile/extension_leaf_fields; results/amendment-3/main/amendment3.json#/H_records/C18_rerun_fields

## C19

The first separately implemented validation failed on a validator bug (35 of 36 checks); the fixed validator passes 36 of 36 checks and rejects 13 of 13 corrupted inputs.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json; results/amendment-1-validation.json#/passed; results/amendment-1-validation.json#/checks; results/amendment-1-validation.json#/corruption_tests; AMENDMENT-1.md; results/validation-disposition.json

## C20

Printed Table 7 (MedianOfMedians) repeats Table 8 (QuickSelect) in the 53-page paper.pdf of Zenodo record 10.5281/zenodo.10937074; the released MedianOfMedians samples at GitHub commit 2020254 give a Hybrid BayesWC gap of -0.27, 0.25 and 3.04 at n = 1000 against 2.48, 31.90 and 328.10 printed. A copying slip in the appendix table is the candidate explanation until the GitHub files are checked against the Zenodo copy.

- Label: authored diagnostic
- Evidence: results/reproduction/main/reproduction.json#/gap_percentiles_all/MedianOfMedians~1hybrid~1bayeswc/1000; results/reproduction/main/reproduction.json#/gap_percentiles_all/QuickSelect~1hybrid~1bayeswc/1000; SOURCES.md; DATA_AND_LICENSES.md; READ_COVERAGE.json

## C21

No new MCMC inference was run. The authors' packaged path for fresh inference is an x86 Docker image, which is out of scope here. Its toolchain (OCaml 4.06.0, core v0.11.3, Intel oneAPI MKL, an x86-64 Clp 1.17.9 binary and PyStan 3) does not fit this laptop natively, the Stan seed is fixed at 1 in the source, and no native install was attempted.

- Label: unrun
- Evidence: PROTOCOL.md; FEASIBILITY.md; AMENDMENT-7.md

## C22

Per held-out benchmark (BayesWC, n = 1000), the rule's quantile, outcome and log(bound / true cost) for data-driven and hybrid, with the Table 1 fraction of sound draws: MapAppend 0.998 sound 2.08 and 0.287 sound 0.60 (68.5% and 100%); Concat 0.998 sound 7.86 and 0.287 sound 7.70 (67.3% and 96.7%); InsertionSort2 0.998 sound 3.70 and 0.287 sound 0.45 (57.6% and 100%); QuickSort 0.998 sound 1.97 and 0.287 sound 3.15 (4.0% and 96.0%); QuickSelect 0.960 unsound -1.57 and 0.287 sound 2.78 (0.2% and 98.2%); MedianOfMedians 0.998 sound 1.98 and 0.041 unsound -0.32 (11.5% and 71.3%); ZAlgorithm 0.998 sound 1.98 and 0.287 sound 0.13 (13.7% and 95.9%).

- Label: released-output replay
- Evidence: results/extension/main/extension.json#/arms/data_driven~1bayeswc; results/extension/main/extension.json#/arms/hybrid~1bayeswc; results/reproduction/main/reproduction.json#/table1

## C23

Predicting every held-out outcome from the 7 critical quantiles alone agrees with the sealed records in 56 of 56 cases (4 arms, 2 level ranks, 7 benchmarks).

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/A_identity/hybrid~1bayeswc~1level_rank_0/agrees_with_sealed_outcomes; results/amendment-2-validation.json#/checks/5

## C24

Mixing of the released chains, single-sequence estimates in stored order: BayesWC lag-1 autocorrelation of the leading coefficient is -0.03 to 0.01 with effective sample sizes of 1,070 to 1,677; BayesPC lag-1 is -0.35 to 0.95 with effective sample sizes of 6 to 137, as low as 6 of 300 draws (hybrid MedianOfMedians) and 7 of 200 (hybrid QuickSort). The stored BayesWC order interleaves 4 chains (C84), so these estimates run across chains.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/mixing/MedianOfMedians~1hybrid~1bayespc; results/amendment-2/main/amendment2.json#/mixing/QuickSort~1hybrid~1bayespc; results/amendment-2/main/amendment2.json#/mixing/Concat~1hybrid~1bayeswc; results/amendment-2-validation.json#/checks/9

## C25

Leading-coefficient soundness (the paper's Table 1 rule), AMENDMENT-2: a larger share of hybrid draws is sound on 7 of 7 BayesWC benchmarks, differences 0.29 to 0.98, every interval excluding 0. BayesPC is described only, since its effective sample sizes are 6 to 137.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/B_per_benchmark/Concat~1bayeswc/bootstrap/50/diff/sound_fraction; results/amendment-2/main/amendment2.json#/B_per_benchmark/QuickSelect~1bayeswc/bootstrap/50/diff/sound_fraction; results/amendment-2-validation.json#/checks/11

## C26

Leading-coefficient soundness with the cost budget judged at n = 1000 (AMENDMENT-2): the share of BayesWC draws that are sound and within 1.25 times the true cost is lower for hybrid on MapAppend (-0.26), InsertionSort2 (-0.14) and QuickSort (-0.006), within 2 times on MapAppend and QuickSort, and within 4 times on QuickSort. From 10 times the true cost upward, hybrid is higher on 7 of 7.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/B_per_benchmark/MapAppend~1bayeswc/bootstrap/50/diff; results/amendment-2/main/amendment2.json#/B_per_benchmark/InsertionSort2~1bayeswc/bootstrap/50/diff; results/amendment-2/main/amendment2.json#/B_per_benchmark/QuickSort~1bayeswc/bootstrap/50/diff

## C27

QuickSort BayesWC, leading-coefficient soundness with the budget judged at n = 1000: 96.0% of hybrid draws are sound, but only 1.2% (18 of 1,562) are sound and within 4 times the true cost and 9.2% within 10 times; for data-driven the same shares are 3.4% (55 of 1,596) and 4.0%. Under coverage at n = 1000 the within-4-times shares are 1.79% and 3.76% (C41).

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/B_per_benchmark/QuickSort~1bayeswc/point; results/amendment-3/main/amendment3.json#/cells/QuickSort~1bayeswc/point/asymptotic/counts

## C28

Median log(bound / true cost) among sound BayesWC draws, hybrid minus data-driven, is +3.51 on QuickSort (95% interval 3.29 to 3.75; 1,500 and 64 sound draws). This conditions on the truth, so it describes the released draws rather than a choice a user could make. QuickSelect gives +3.05 on 3 sound data-driven draws of 1,600; 479 of 10,000 replicates had none and were dropped, so no interval is given for it. The other 5: MapAppend +0.42 (0.40 to 0.44), MedianOfMedians +0.10 (0.04 to 0.17), InsertionSort2 +0.07 (0.03 to 0.10), ZAlgorithm -0.03 (-0.10 to 0.02), Concat -0.57 (-0.97 to -0.30).

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/B_per_benchmark/QuickSort~1bayeswc/bootstrap/50/diff/median_log_ratio_sound; results/amendment-2/main/amendment2.json#/B_per_benchmark/QuickSelect~1bayeswc/bootstrap/50; results/amendment-2/main/amendment2.json#/B_per_benchmark/Concat~1bayeswc/bootstrap/50/diff/median_log_ratio_sound; results/amendment-2/main/amendment2.json#/A_cost_order_u/data_driven~1bayeswc/QuickSelect/sound_draws; results/amendment-3/main/amendment3.json#/H_records/C28_quickselect

## C29

0 of 56 BayesWC per-benchmark interval conclusions of AMENDMENT-2 (7 benchmarks, 8 statistics, leading-coefficient soundness) change between blocks of 25, 50 and 100 draws.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/B_per_benchmark; results/amendment-2-validation.json#/checks/23

## C30

Fixed-denominator companion to the sealed rule: over the 5 benchmarks where both sealed BayesWC bounds are sound (MapAppend, Concat, InsertionSort2, QuickSort, ZAlgorithm), with each quantile fixed, the hybrid bound is on average 0.33 times the data-driven one (mean log ratio -1.11), nominal 95% range -3.88 to 0.045 (ratio 0.021 to 1.05) at blocks of 50, with upper ends 0.038 and 0.008 at blocks of 25 and 100: inconclusive, close to the line.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/C_both_sound/mean_D; results/amendment-2/main/amendment2.json#/C_both_sound/ratio; results/amendment-2/main/amendment2.json#/C_both_sound/fixed_q/50/subset; results/amendment-2/main/amendment2.json#/C_both_sound/fixed_q/25/subset/interval95_full; results/amendment-2/main/amendment2.json#/C_both_sound/fixed_q/100/subset/interval95_full

## C31

The second implementation's own bootstrap stream gives upper ends of 0.106, 0.065 and 0.082 for the same both-sound interval at blocks of 25, 50 and 100, so the inconclusive call holds but moves with the random stream.

- Label: separately implemented local validation
- Evidence: results/amendment-2-validation.json#/checks/25; results/amendment-2-validation.json#/recomputed/fixed_q_5set_full

## C32

Soundness and fallback when the whole rule is refitted in every replicate (blocks of 50 or 25, 10,000 replicates): data-driven BayesWC is 6 sound and 1 unsound in 9,570 replicates and 0 sound, 1 unsound, 6 fallback in 430; hybrid BayesWC is 6 sound and 1 unsound in 10,000; data-driven BayesPC falls back on 7 of 7 in 10,000 of 10,000; hybrid BayesPC is 6 sound and 1 unsound in 10,000.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/C_refit/bayeswc~150/arm_count_histogram_sound_unsound_fallback; results/amendment-2/main/amendment2.json#/C_refit/bayespc~125/arm_count_histogram_sound_unsound_fallback; results/amendment-2-validation.json#/checks/27

## C33

Read at the same quantile over all 7 benchmarks, the hybrid over data-driven BayesWC geometric-mean ratio is 21.0 at q 0.50, 9.4 at q 0.90 and 9.7 at q 0.95, but every full 95% interval includes 1 (0.54 to 235, 0.86 to 86.7, 0.49 to 91.5): inconclusive over benchmarks; only the draws-only intervals exclude 1. Data-driven is unsound on QuickSort and QuickSelect at q 0.90 and 0.95, so these ratios still mix slack with soundness.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/D_same_quantile/bayeswc~10.5/bootstrap/50/all7; results/amendment-2/main/amendment2.json#/D_same_quantile/bayeswc~10.9/bootstrap/50/all7; results/amendment-2/main/amendment2.json#/D_same_quantile/bayeswc~10.95/bootstrap/50/all7; results/amendment-2/main/amendment2.json#/D_same_quantile/bayeswc~10.9/point; results/amendment-2-validation.json#/checks/29

## C34

At the same quantile and only where both bounds are sound, BayesWC at q 0.90 gives a ratio of 1.42 (0.235 to 2.38, 5 benchmarks, inconclusive). BayesPC at q 0.90 gives 2.98 on the 4 benchmarks where both bounds happen to be sound, described only, in cells with effective sample sizes as low as 6 and 7.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/D_same_quantile/bayeswc~10.9/bootstrap/50/both_sound_subset; results/amendment-2/main/amendment2.json#/D_same_quantile/bayespc~10.9/bootstrap/25/both_sound_subset; results/amendment-2/main/amendment2.json#/D_same_quantile/bayespc~10.9/mean_D_both_sound; results/amendment-2/main/amendment2.json#/mixing/QuickSort~1hybrid~1bayespc

## C35

The earlier validator kept 3,931 of 4,000 bootstrap replicates because its outer step drew 7 benchmark slots and averaged only those that report: 69 replicates hit no reporting benchmark, and 104 of its 173 single-pair replicates were kept, which gives its upper end of 4.25. That is a different estimand for replicates that lose pairs, not a Monte Carlo slip.

- Label: separately implemented local validation
- Evidence: results/amendment-2/main/amendment2.json#/E_reconcile/validator_bootstrap_replay; results/amendment-2-validation.json#/checks/15

## C36

Appendix audit: printed Tables 2, 3, 4, 6, 8, 9 and 11 match the released draws on 351 of 351 gap percentiles in a separately implemented check; Table 10 (Round) matches 27 of 27 in the producer's record and is outside the 351; Table 5 (EvenOddTail) has no closed-form worst case here, so only the identical-number check applies. Table 7 matches 0 of 54 for MedianOfMedians and 54 of 54 for QuickSelect, and repeats Table 8 on 54 of 54 numbers. Among the parsed values of the other appendix tables no other exact duplicate was found (Tables 2 and 6 share 9 numbers, the Opt rows, and Tables 2 and 11 share 1).

- Label: separately implemented local validation
- Evidence: results/amendment-2-validation.json#/checks/19; results/amendment-2-validation.json#/checks/20; results/amendment-2/main/amendment2.json#/F_tables/audit/identical_number_pairs; results/amendment-2/main/amendment2.json#/F_tables/audit/tables/10/own_benchmark; AMENDMENT-2.md

## C37

On Concat BayesWC the bound the sealed rule picks (leading-coefficient order) at n = 1000 is about 2,200 times the true cost for hybrid (q 0.287) and 2,600 times for data-driven (q 0.998). That describes the selected bound only: 98 of 1,200 hybrid draws and 7 of 1,600 data-driven draws are leading-coefficient sound and within 4 times the true cost (99 and 18 under coverage at n = 1000). Table 4 prints a data-driven BayesWC median gap of 931.52 for Concat at n = 1000 and matches the released draws on 54 of 54 numbers, so these loose bounds are on the paper's own scale.

- Label: released-output replay
- Evidence: results/amendment-2/main/amendment2.json#/F_tables/printed/4; results/amendment-2/main/amendment2.json#/F_tables/audit/tables/4/own_benchmark; results/extension/main/extension.json#/arms/data_driven~1bayeswc/Concat; results/extension/main/extension.json#/arms/hybrid~1bayeswc/Concat; results/amendment-3/main/amendment3.json#/cells/Concat~1bayeswc/point/asymptotic/counts

## C38

AMENDMENT-2 was checked twice: a second implementation passes 30 of 30 checks and rejects 18 of 18 planted corruptions, and a clean rerun from a fresh clone and environment matches 7,251 of 7,251 result fields.

- Label: separately implemented local validation
- Evidence: results/amendment-2-validation.json#/passed; results/amendment-2-validation.json#/checks; results/amendment-2-validation.json#/corruption_tests; results/rerun-amendment-2.json#/matched

## C39

Exploratory re-estimate of a contrast first seen in AMENDMENT-2, leading-coefficient soundness (the readout AMENDMENT-3 fixed): on QuickSort BayesWC 1,500 of 1,562 hybrid draws are sound (96.0%), but 18 of 1,562 (1.15%) are sound and within 4 times the true cost at n = 1000, against 55 of 1,596 (3.45%) for data-driven; difference -0.0229 (nominal 95% block-bootstrap range -0.0330 to -0.0134), ratio 0.33 (0.18 to 0.54). One released MCMC run per cell; the ranges do not cover a fresh inference seed.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/headline; results/amendment-3/main/amendment3.json#/cells/QuickSort~1bayeswc/point/asymptotic/counts; AMENDMENT-3.md; results/amendment-3/main/amendment3.json#/main_reps

## C40

On QuickSort BayesWC the hybrid share sound and within c times the true cost catches up with the data-driven share only from c of about 6.1 (95% range 5.2 to 7.4, on 18 qualifying hybrid draws). That is close to what the paper already implies (printed Table 9 hybrid 5th-percentile gap 5.07, a bound 6.07 times the true cost); the new part is that 55 of the 64 sound data-driven draws are within 4 times the true cost.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/headline/cstar; results/amendment-3/main/amendment3.json#/headline/cstar_interval95; results/reproduction/main/reproduction.json#/table9/15; results/amendment-3/main/amendment3.json#/cells/QuickSort~1bayeswc/point/asymptotic/counts

## C41

Coverage at n = 1000 (bound at least the true cost at n = 1000), QuickSort BayesWC: hybrid 1,562 of 1,562 covering and 28 of 1,562 (1.79%) within 4 times the true cost; data-driven 70 of 1,596 and 60 of 1,596 (3.76%); difference -0.0197 (nominal 95% range -0.0310 to -0.0088), ratio range 0.30 to 0.72, c* about 5.5 (4.7 to 6.5).

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/headline/n1000; results/amendment-3/main/amendment3.json#/cells/QuickSort~1bayeswc/point/n1000; results/amendment-3/main/amendment3.json#/cells/QuickSort~1bayeswc/bootstrap/50/n1000/cstar

## C42

Hybrid is never behind at any budget (c* = 1) on 3 of 7 BayesWC cells under coverage at n = 1000 and 2 of 7 under the leading coefficient. Described only: on Concat BayesPC 0 of 200 hybrid draws are within 4 times the true cost against 44 of 200 data-driven, c* 461, with effective sample sizes of log(bound / true cost) of 23.7 and 88.2.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/cells/Concat~1bayespc/point/asymptotic; results/amendment-3/main/amendment3.json#/table; results/amendment-5/main/amendment5.json#/ess/Concat~1hybrid~1bayespc/ess_log_rho_1000; results/amendment-5/main/amendment5.json#/ess/Concat~1data_driven~1bayespc/ess_log_rho_1000

## C43

AMENDMENT-3 computed Holm-adjusted p values over each 70-test version (14 cells, BayesPC included). They are percentile-bootstrap sign proportions whose calibration for short, dependent samples is not shown, the smallest sits at the replicate floor of 0.0070, and no conclusion rests on them; they are kept in the record for bookkeeping only.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/holm/asymptotic/rejected; results/amendment-3/main/amendment3.json#/holm/n1000/rejected; results/amendment-3/main/amendment3.json#/holm/n10/rejected; results/amendment-3/main/amendment3.json#/holm/n100/rejected; results/amendment-3/main/amendment3.json#/holm/uniform_le_1000/rejected; results/amendment-3/main/amendment3.json#/holm/n1000/material; results/amendment-3/main/amendment3.json#/holm/all_versions/rejected

## C44

The sealed held-out rule's q values and outcomes follow from printed Table 1: setting u to 1 minus the printed fraction agrees with the sealed records on 28 of 28 at each of 2 level ranks, largest q difference 0.0003.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/G_printed_table1_rule/agree_total; results/amendment-4-validation.json#/checks/16

## C45

The sealed rule's bootstrap deviates from PROTOCOL.md Methods 5: its outer step drew as many values as there are reporting benchmarks, from those only, instead of resampling the 7; a validator with a different outer step gave an upper end of 4.25 instead of 4.36.

- Label: released-output replay
- Evidence: AMENDMENT-2.md; AMENDMENT-3.md; results/amendment-1-validation.json

## C46

AMENDMENT-3 was checked by a second implementation: the first record did not pass, with 19 of 21 checks passed and 2 Monte Carlo comparisons failed (every exact check passed), and it is kept; with tolerances widened after that failure (AMENDMENT-4) it passes 21 of 21 and rejects 19 of 19 planted corruptions, and its own stream gives -0.0328 to -0.0131 for the headline difference.

- Label: separately implemented local validation
- Evidence: results/amendment-3-validation.json#/passed; results/amendment-4-validation.json#/passed; results/amendment-4-validation.json#/recomputed/primary_endpoint; AMENDMENT-4.md

## C47

A clean rerun of AMENDMENT-3 from a fresh clone and a fresh no-cache venv matches 19,548 of 19,548 leaf fields, timings excluded.

- Label: clean rerun
- Evidence: results/rerun-amendment-3.json#/matched; results/rerun-amendment-3.json#/n_differences

## C48

Table 1 under a tightness budget, BayesWC, leading-coefficient soundness, hybrid against data-driven, sound share S, draws sound and within 4 times the true cost, and c*: MapAppend 1.000 vs 0.685, 1,505 of 1,520 vs 1,073 of 1,577, 2.21 (2.14 to 2.26); Concat 0.967 vs 0.673, 98 of 1,200 vs 7 of 1,600, 2.02 (1 to 2.28); InsertionSort2 1.000 vs 0.576, 1,598 of 1,600 vs 831 of 1,600, 1.56 (1.53 to 1.59); QuickSort 0.960 vs 0.040, 18 of 1,562 vs 55 of 1,596, 6.09 (5.22 to 7.41); QuickSelect 0.982 vs 0.002, 77 of 1,600 vs 3 of 1,600, 1.63 (1 to 2.04); MedianOfMedians 0.713 vs 0.115, 1,057 of 1,598 vs 176 of 1,600, 1 (1 to 1.01); ZAlgorithm 0.959 vs 0.137, 1,454 of 1,600 vs 213 of 1,600, 1 (1 to 1.003).

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/table; results/amendment-3/main/amendment3.json#/cells

## C49

Coverage target of every AMENDMENT-3 interval: Monte Carlo error over the stored draws of the one released MCMC run per cell (blocks of 50 or 25 draws, 20,000 replicates); it does not cover a fresh inference seed, another benchmark set or other hyperparameters.

- Label: released-output replay
- Evidence: AMENDMENT-3.md; results/amendment-3/main/amendment3.json#/main_reps; results/amendment-3/main/amendment3.json#/blocks

## C50

Resolution limits: 6 of 14 BayesWC mode cells store fewer than the configured 1,600 draws, so their chain labels are exact only up to the first dropped draw (C84, C90); ratio intervals count a replicate with a data-driven share of 0 as infinite, which mixes positive over zero with zero over zero (the QuickSort BayesWC F(4) ratio interval had no such replicate); 42 point ratios are 0 over 0 and read as undefined; 624 draw and threshold pairs lie within the 1e-9 equality tolerance of finite-size soundness.

- Label: separately implemented local validation
- Evidence: results/amendment-3/main/amendment3.json#/H_records/chain_layout; results/amendment-4-validation.json#/checks/4; results/amendment-4-validation.json#/recomputed/tolerance_sensitive_pairs; results/amendment-3/main/amendment3.json#/headline/ratio_interval95/replicates_data_driven_zero

## C51

Exploratory diagnostic (AMENDMENT-5, with AMENDMENT-6 fixes), coverage at n = 1000, a definition named after the counts were seen: with the quantile calibrated on the other 6 benchmarks, the hybrid BayesWC rule lands on average 1.27 log units from its own posterior's best sampled sound draw and the data-driven rule 3.85, a mean difference of -2.58 over 7 benchmarks. Its draws-only range, -2.97 to -2.13, is conditional on the 95,691 of 100,000 replicates where it is defined, and the benchmark-resampled sensitivity range is -5.57 to -0.33. Over the 7 benchmarks as units it is inconclusive (t p 0.13), and under the paper's leading-coefficient definition the contrast is -1.18 (t p 0.069) and +0.24 with QuickSelect dropped.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/influence_table/0/delta_Q; results/amendment-6/main/amendment6.json#/influence_table/0/delta_Q_inner95; results/amendment-6/main/amendment6.json#/influence_table/0/delta_Q_full95_sensitivity; results/amendment-6/main/amendment6.json#/influence_table/0/mean_L; AMENDMENT-6.md; results/amendment-6/main/amendment6.json#/small_sample_tests/n1000~1delta_Q; results/amendment-6/main/amendment6.json#/small_sample_tests/lead~1delta_Q; results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/delta_Q/inner_draws_only; results/amendment-6/main/amendment6.json#/influence_table/5/lead_delta_Q

## C52

Control, a constant safety factor on the data-driven median (k = 76.8 on 6 of 7 benchmarks, set by the QuickSelect training median), coverage at n = 1000: mean |R| 4.50 log units, and the hybrid quantile rule minus this control is -3.23 (conditional draws-only 95% range -3.39 to -3.15; benchmark-resampled sensitivity range -5.40 to -1.23).

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/primary/control; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/summary/mean_LK_data_driven; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/MapAppend/data_driven/kfac; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/QuickSelect/data_driven/kfac; results/amendment-6/main/amendment6.json#/influence_table/0/delta_K; results/amendment-6/main/amendment6.json#/influence_table/0/delta_K_inner95; results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/delta_K/full_benchmarks_resampled/interval95

## C53

Regret R = log(s / m), where m is the smallest rho = B(1000) / T(1000) among the draws that meet the definition (the mode's own best sampled sound draw) and s is the bound the rule reports; R is a distance to that draw, not a resource cost. m is set per mode and depends on how many draws a cell stores, so the two modes are measured against different targets. The quantile q is calibrated on the 6 training benchmarks' true costs; on the held-out benchmark the true cost is used only to score s and set m, never to choose s.

- Label: released-output replay
- Evidence: AMENDMENT-5.md; AMENDMENT-6.md; results/amendment-6/main/amendment6.json#/method; results/amendment-6/main/amendment6.json#/point/n1000/cells

## C54

Per benchmark under coverage at n = 1000, hybrid is closer on 5 of 7 (AMENDMENT-5 draws-only 95% ranges below 0, with m = 1 where a resampled cell had no sound draw); QuickSort goes the other way, +0.74 (0.41 to 1.24), and QuickSelect's range includes 0, +0.70 (-0.19 to 1.04).

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/bootstrap/n1000~150/per_benchmark; results/amendment-5/main/amendment5.json#/holm/adjusted_p; results/amendment-5/main/amendment5.json#/holm/at_floor

## C55

Concat contributes -10.77 of the 7-benchmark sum of -18.04 under coverage at n = 1000: there the data-driven rule at q 0.998 reports a bound 676,936 times the true cost, a single tail draw, against a best covering draw of 1.25 times.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/Concat

## C56

Without Concat the regret mean is -1.21 under coverage at n = 1000; the refitted delete-one analysis (AMENDMENT-6) gives the same -1.21, because Concat never sets q or the K factor.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark; results/amendment-6/main/amendment6.json#/influence_table/2/delta_Q

## C57

Under coverage at n = 1000 the data-driven quantile sits at 0.998 because one benchmark, QuickSelect, has 3 covering draws of 1,600 (u 0.998); data-driven u runs from 0.011 (Concat) to 0.998, against 0 to 0.287 for hybrid.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/Concat/data_driven/u; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/QuickSelect/data_driven/u; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark/MedianOfMedians/hybrid/u; results/amendment-5/main/amendment5.json#/ess/QuickSelect~1data_driven~1bayeswc/count_F4_n1000

## C58

Leading-coefficient sensitivity: AMENDMENT-5 set m to rho at rank k, which need not be the smallest rho among leading-coefficient-sound draws, so its -1.40 (-3.04 to 0.45) is superseded. With m fixed (6 of 14 cells change), the contrast is -1.18, draws-only -2.38 to -0.90 (845 of 20,000 replicates undefined), benchmark-resampled -3.32 to -0.30, t-test p 0.069 and Wilcoxon p 0.109.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/lead_m_change; results/amendment-6/main/amendment6.json#/influence_table/0/lead_delta_Q; results/amendment-6/main/amendment6.json#/influence_table/0/lead_delta_Q_inner95; results/amendment-6/main/amendment6.json#/bootstrap/lead~150/all/delta_Q; results/amendment-6/main/amendment6.json#/small_sample_tests/lead~1delta_Q; results/amendment-5/main/amendment5.json#/point/bayeswc~1lead/summary/delta_Q

## C59

Each rule reports exactly 1 unsound bound of 7 in every replicate (hybrid on MedianOfMedians, data-driven on QuickSelect), an order-statistic identity, not evidence. AMENDMENT-5 set m = 1 in the 8,498 of 200,000 replicates with a cell that had no sound draw; AMENDMENT-6 reports that as a failure state: under coverage at n = 1000 the contrast is undefined in 4,309 of 100,000 replicates (4.3%), all from the sparse data-driven QuickSelect cell, and every interval is conditional on the other 95,691.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/bootstrap/n1000~150/histogram_unsound_Q_h; results/amendment-5/main/amendment5.json#/bootstrap/n1000~150/histogram_unsound_Q_d; results/amendment-5/main/amendment5.json#/bootstrap/n1000~150/histogram_no_sound_cell; results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/no_sound_cells_histogram; results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/delta_Q/inner_draws_only/undefined; results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/per_benchmark/Q/QuickSelect/undefined

## C60

Operating curve, described only: the hybrid quantile is sound on 7 of 7 benchmarks from q 0.29 (mean |R| 1.23), the data-driven quantile on at most 6 of 7 at any q from 0.01 to 0.99, and at a common q of 0.99 mean |R| is 3.97 for hybrid and 2.82 for data-driven.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/operating_curve/hybrid/28; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/operating_curve/hybrid/98; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/operating_curve/data_driven/98; results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/operating_curve/data_driven

## C61

AMENDMENT-5 was checked twice: a second implementation passes 20 of 20 checks, rejects 20 of 20 planted corruptions and gives -5.575 to -0.339 in its own random stream (producer -5.569 to -0.325); a clean rerun from a fresh clone and a no-cache venv matches 4,086 of 4,086 leaf fields.

- Label: separately implemented local validation
- Evidence: results/amendment-5-validation.json#/passed; results/amendment-5-validation.json#/checks; results/amendment-5-validation.json#/corruption_tests; results/amendment-5-validation.json#/recomputed/primary_interval95_full; results/amendment-5-validation.json#/checks/18; results/rerun-amendment-5.json#/matched; results/rerun-amendment-5.json#/compared

## C62

Table 1 under a tightness budget, BayesWC, primary definition (n = 1000), hybrid against data-driven, sound draws, draws sound and within 4 times the true cost, and c*: MapAppend 1,520 of 1,520 vs 1,210 of 1,577, 1,505 vs 1,203, 2.37 (2.30 to 2.43); Concat 1,200 of 1,200 vs 1,582 of 1,600, 99 vs 18, 2.37 (2.10 to 2.48); InsertionSort2 1,600 of 1,600 vs 942 of 1,600, 1,598 vs 850, 1.57 (1.53 to 1.60); QuickSort 1,562 of 1,562 vs 70 of 1,596, 28 vs 60, 5.49 (4.65 to 6.47); QuickSelect 1,600 of 1,600 vs 3 of 1,600, 104 vs 3, 1 (1 to 1); MedianOfMedians 1,139 of 1,598 vs 184 of 1,600, 1,057 vs 176, 1 (1 to 1.01); ZAlgorithm 1,534 of 1,600 vs 219 of 1,600, 1,454 vs 213, 1 (1 to 1.003). BayesWC effective sample sizes of log(bound / true cost) are 1,140 to 1,690 per mode cell.

- Label: released-output replay
- Evidence: results/amendment-3/main/amendment3.json#/cells; results/amendment-3/main/amendment3.json#/table; results/amendment-5/main/amendment5.json#/ess

## C63

BayesPC, described only, with the effective sample size of log(bound / true cost) for hybrid and data-driven and draws sound and within 4 times at n = 1000: MapAppend 34.5 and 44.0, 194 vs 193 of 200; Concat 23.7 and 88.2, 0 vs 45; InsertionSort2 25.9 and 18.3, 115 vs 42; QuickSort 6.7 and 32.4, 0 vs 0; QuickSelect 58.8 and 29.4, 200 vs 0; MedianOfMedians 5.9 (300 draws) and 48.5, 300 vs 0; ZAlgorithm 53.5 and 76.1, 200 vs 56. BayesPC regret: mean |R| 0.51 hybrid and 1.17 data-driven (difference -0.66), with the data-driven rule at q 1.000 unsound on 3 of 7.

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/ess; results/amendment-5/main/amendment5.json#/point/bayespc~1n1000/summary; results/amendment-5/main/amendment5.json#/point/bayespc~1n1000/per_benchmark

## C64

Under the leading-coefficient definition the QuickSort BayesWC within-4-times draws are rare and spread out: 18 hybrid draws in 14 of 32 blocks of 50 (at most 3 in a block, effective sample size of the indicator 1,599) and 55 data-driven draws in 26 of 32 (at most 4, effective sample size 1,532).

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/headline_cell_F4_block_counts; results/amendment-5/main/amendment5.json#/ess/QuickSort~1hybrid~1bayeswc/ess_F4_lead; results/amendment-5/main/amendment5.json#/ess/QuickSort~1data_driven~1bayeswc/ess_F4_lead

## C65

Two definitions are tagged on every number: leading-coefficient soundness (the paper's Table 1 rule) and coverage at n = 1000 (the bound at n = 1000 is at least the true cost there), which AMENDMENT-5 named after the n = 1000 counts had been seen; it moves Concat data-driven BayesWC from 67.3% sound to 98.9% covering (1,582 of 1,600). Inferential statements are made for BayesWC only.

- Label: released-output replay
- Evidence: AMENDMENT-5.md; AMENDMENT-6.md; results/amendment-3/main/amendment3.json#/cells/Concat~1bayeswc

## C66

This is a reanalysis of released outputs, not a reproduction of the inference: the authors' posterior samples of bounds, one MCMC run per cell, re-scored with code written from the paper's definitions; no new inference was run.

- Label: released-output replay
- Evidence: results/reproduction/main/reproduction.json#/summary; FEASIBILITY.md

## C67

Per benchmark, BayesWC, coverage at n = 1000, the regret R of the hybrid rule and of the data-driven rule, then the difference in |R| (hybrid minus data-driven) with its AMENDMENT-5 draws-only 95% range over blocks of 50 draws (m = 1 where a resampled cell had no sound draw): MapAppend 0.31 and 2.07, -1.76 (-1.79 to -1.03); Concat 2.43 and 13.20, -10.77 (-11.19 to -10.11); InsertionSort2 0.24 and 3.70, -3.46 (-4.61 to -2.53); QuickSort 2.70 and 1.95, +0.74 (0.41 to 1.24); QuickSelect 2.76 and -2.06 (unsound), +0.70 (-0.19 to 1.04); MedianOfMedians -0.32 (unsound) and 1.97, -1.65 (-2.18 to -1.05); ZAlgorithm 0.13 and 1.98, -1.85 (-2.31 to -1.04).

- Label: released-output replay
- Evidence: results/amendment-5/main/amendment5.json#/point/bayeswc~1n1000/per_benchmark; results/amendment-5/main/amendment5.json#/bootstrap/n1000~150/per_benchmark

## C68

Mean |R| over 7 BayesWC benchmarks under coverage at n = 1000, the full 2 by 2 with conditional draws-only 95% ranges: hybrid quantile rule 1.27 (1.16 to 1.33), hybrid safety factor 1.50 (1.43 to 1.53), data-driven quantile rule 3.85 (3.39 to 4.20), data-driven safety factor 4.50 (4.43 to 4.62); within the safety-factor rule, hybrid minus data-driven is -2.99 (-3.14 to -2.93).

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/mean_L; results/amendment-6/main/amendment6.json#/influence_table/0/mean_L; results/amendment-6/main/amendment6.json#/influence_table/0/delta_KK; results/amendment-6/main/amendment6.json#/influence_table/0/delta_KK_inner95

## C69

Small-sample tests on the 7 per-benchmark differences (coverage at n = 1000), treating benchmarks as exchangeable units: t interval -6.19 to 1.04 (p 0.13), exact Wilcoxon signed-rank p 0.078, exact sign test p 0.45 with 5 of 7 negative; none excludes 0, so over the 7 benchmarks as units the contrast is inconclusive. The units are not fully independent, since each benchmark helps fit the rule that scores the others. For the safety-factor control: t -6.13 to -0.33 (p 0.034), Wilcoxon p 0.078.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/small_sample_tests/n1000~1delta_Q; results/amendment-6/main/amendment6.json#/small_sample_tests/n1000~1delta_K

## C70

Safety under coverage at n = 1000: every mode and rule reports a bound at least the true cost on 6 of 7 benchmarks in all 100,000 replicates, a count fixed by max-u calibration, not a matched condition. Among the 6 safe reports of the quantile rule the mean signed margin log(bound / true cost) is 1.74 for hybrid and 4.19 for data-driven; the one unsafe report falls short by -0.32 for hybrid (MedianOfMedians) and -1.59 for data-driven (QuickSelect). Over all 7 the mean margin is 1.45 (range -0.32 to 3.33) and 3.36 (-1.59 to 13.43, the maximum on Concat).

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/bootstrap/n1000~150/all/safe_histogram; results/amendment-6/main/amendment6.json#/point/n1000/folds/all/slack; results/amendment-6/main/amendment6.json#/point/n1000/folds/all/per_benchmark

## C71

Delete-one-benchmark influence (AMENDMENT-6, exploratory post-outcome diagnostic, coverage at n = 1000, rules refitted on 5 benchmarks per fold): the contrast stays below 0 when any one of the 7 benchmarks is dropped, from -1.21 (drop Concat) to -3.68 (drop MedianOfMedians), and every conditional draws-only range excludes 0; any two folds share 5 of their 6 benchmarks, so these are not 7 independent checks. The benchmark-resampled sensitivity range includes 0 in 3 of 7 folds (drop Concat, upper end +0.040; drop QuickSelect, +0.619; drop InsertionSort2, +0.0012).

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/influence_table; AMENDMENT-6.md

## C72

Dropping QuickSelect moves the data-driven q from 0.998 to 0.956 (0.885 when QuickSort is held out) and the contrast to -1.34 (draws-only -1.53 to -1.22); held-out QuickSort's data-driven report then falls below the true cost (log(s/T) -0.72). Every fold has 5 of 6 safe reports for each mode and rule, again fixed by max-u calibration.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/influence_table/5; results/amendment-6/main/amendment6.json#/point/n1000/folds/drop:QuickSelect/per_benchmark/QuickSort/data_driven

## C73

Under leading-coefficient soundness, with m fixed, dropping QuickSelect gives +0.24 with a draws-only range of -1.77 to 0.28, so under the paper's own definition the sign of the regret contrast is undetermined once that benchmark is removed.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/influence_table/5/lead_delta_Q; results/amendment-6/main/amendment6.json#/influence_table/5/lead_delta_Q_inner95

## C74

Blocks of 25 and 100 draws move the AMENDMENT-6 interval ends by at most 0.018 (draws-only) and 0.072 (benchmark-resampled) over 8 benchmark sets and 3 contrasts; at each block length, 0 of 48 intervals change whether they include 0.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/bootstrap/n1000~125; results/amendment-6/main/amendment6.json#/bootstrap/n1000~1100

## C75

AMENDMENT-6 was checked twice: a second implementation passes 15 of 15 checks, rejects 20 of 20 planted corruptions and gives -2.966 to -2.130 in its own stream (producer -2.966 to -2.129); a clean rerun from a fresh clone and a no-cache venv matches 6,810 of 6,810 leaf fields, timings excluded.

- Label: separately implemented local validation
- Evidence: results/amendment-6-validation.json#/passed; results/amendment-6-validation.json#/checks; results/amendment-6-validation.json#/corruption_tests; results/amendment-6-validation.json#/validator_stream; results/rerun-amendment-6.json#/matched; results/rerun-amendment-6.json#/compared

## C76

On these 7 benchmarks, under the paper's own definition, the regret contrast is -1.18 and inconclusive over the benchmarks as units (t p 0.069), with its sign undetermined once QuickSelect is dropped (+0.24). Under the post hoc coverage-at-n = 1000 definition, a calibrated hybrid BayesWC rule stops at a low quantile (u at most 0.287) and lands closer to each posterior's own best sampled sound draw (-2.58), with 6 of 7 safe reports in each mode, a count fixed by the calibration rule; the conditional Monte Carlo range excludes 0 in every delete-one fold, but the 7 benchmarks as units do not (t p 0.13, Wilcoxon p 0.078), most of the gap is Concat, and QuickSort reverses.

- Label: authored diagnostic
- Evidence: results/amendment-6/main/amendment6.json#/influence_table; results/amendment-6/main/amendment6.json#/small_sample_tests/n1000~1delta_Q; results/amendment-6/main/amendment6.json#/influence_table/5/lead_delta_Q; results/amendment-6/main/amendment6.json#/small_sample_tests/lead~1delta_Q

## C77

The safety-factor rule reports k times the median, which need not be a stored draw, so a report with R below 0 is not always unsound; in the point values every safety-factor report with R below 0 is also below the true cost.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/point/n1000/folds/all/per_benchmark; results/amendment-6/main/amendment6.json#/point/lead/folds/all/per_benchmark

## C78

Delete-one-benchmark influence table (AMENDMENT-6, exploratory post-outcome diagnostic, BayesWC, coverage at n = 1000 unless tagged lead, rules refitted on the remaining training benchmarks per fold, 100,000 replicates, blocks of 50): for each benchmark set, the regret contrast Delta_Q with its conditional draws-only 95% range and its benchmark-resampled sensitivity range, the safety-factor contrast Delta_K, the safe quantile-rule reports (hybrid and data-driven), the mean log(bound / true cost) of those reports (hybrid and data-driven), and Delta_Q under leading-coefficient soundness with m fixed: all 7 -2.58 (draws-only -2.97 to -2.13; sensitivity -5.57 to -0.33), -3.23, 6 and 6 of 7, 1.45 and 3.36, lead -1.18; drop MapAppend -2.71 (draws-only -3.17 to -2.28; sensitivity -6.17 to -0.12), -3.06, 5 and 5 of 6, 1.59 and 3.58, lead -1.08; drop Concat -1.21 (draws-only -1.65 to -0.75; sensitivity -2.52 to 0.04), -2.34, 5 and 5 of 6, 1.17 and 1.68, lead -1.31; drop InsertionSort2 -2.43 (draws-only -2.73 to -2.02; sensitivity -5.94 to 0.001), -3.06, 5 and 5 of 6, 1.61 and 3.31, lead -0.80; drop QuickSort -3.26 (draws-only -3.69 to -2.79; sensitivity -6.44 to -1.05), -4.14, 5 and 5 of 6, 1.13 and 3.47, lead -1.61; drop QuickSelect -1.34 (draws-only -1.53 to -1.22; sensitivity -4.18 to 0.62), -2.12, 5 and 5 of 6, 1.22 and 2.16, lead +0.24; drop MedianOfMedians -3.68 (draws-only -4.06 to -3.22; sensitivity -7.41 to -1.22), -4.19, 5 and 5 of 6, 0.78 and 3.59, lead -2.27; drop ZAlgorithm -2.67 (draws-only -3.07 to -2.24; sensitivity -6.16 to -0.07), -3.14, 5 and 5 of 6, 1.64 and 3.59, lead -1.07.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/influence_table; results/amendment-6/main/amendment6.json#/bootstrap

## C79

Per benchmark, BayesWC, coverage at n = 1000, m for hybrid and data-driven, then the signed margin log(s/T) of each quantile-rule report, hybrid and data-driven: MapAppend 1.33 and 1.00, 0.60 and 2.07; Concat 2.02 and 1.25, 3.13 and 13.43; InsertionSort2 1.23 and 1.00, 0.45 and 3.70; QuickSort 1.89 and 1.02, 3.33 and 1.97; QuickSelect 1.06 and 1.60, 2.82 and -1.59 (unsafe); MedianOfMedians 1.00 and 1.00, -0.32 (unsafe) and 1.98; ZAlgorithm 1.00 and 1.00, 0.13 and 1.98. Hybrid m is above data-driven m on 4 of 7 benchmarks.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/point/n1000/cells; results/amendment-6/main/amendment6.json#/point/n1000/folds/all/per_benchmark

## C80

Under leading-coefficient soundness (the paper's Table 1 rule), with m as the smallest rho among sound draws, the regret contrast over 7 BayesWC benchmarks is -1.18 (mean |R| 1.84 hybrid, 3.02 data-driven): t interval -2.49 to 0.13 (p 0.069), exact Wilcoxon p 0.109, exact sign test p 0.45 with 5 of 7 negative, so it is inconclusive over the benchmarks as units. Its draws-only range, -2.38 to -0.90, is conditional on the 19,155 of 20,000 replicates where it is defined; 845 are a failure state with no sound draw in some cell.

- Label: released-output replay
- Evidence: results/amendment-6/main/amendment6.json#/small_sample_tests/lead~1delta_Q; results/amendment-6/main/amendment6.json#/point/lead/folds/all/mean_L; results/amendment-6/main/amendment6.json#/bootstrap/lead~150/all/delta_Q/inner_draws_only

## C81

Copies used: paper.pdf from Zenodo record 10.5281/zenodo.10937074, 53 pages with appendices A to C, sha256 3a0ba59b8b22 (Table 1 on p. 19, Table 9 on p. 47), and released outputs from github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102 (153 files). Whether the Zenodo Docker image holds byte-identical files was not checked, so every number is pinned to that commit.

- Label: authored diagnostic
- Evidence: SOURCES.md; BASELINE_FIDELITY.md; DATA_AND_LICENSES.md; FEASIBILITY.md; results/amendment-6/main/amendment6.json#/input_files

## C82

The extension does not meet a confirmatory bar: the only sealed hypothesis failed, every positive result comes from amendments written after outcomes were seen, both implementations of each analysis come from the same producer, and there are no new inference seeds.

- Label: authored diagnostic
- Evidence: PROTOCOL.md; AMENDMENT-5.md; AMENDMENT-6.md; results/extension/main/extension.json#/primary/mean_log_ratio_diff

## C83

Not yet run: fresh BayesWC and BayesPC inference with a new seed (the next step, on an x86-64 Linux machine: build the authors' Docker image, change the fixed Stan seed, rerun QuickSort BayesWC and compare it with the released QuickSort first), a byte comparison of the GitHub files with the Zenodo copy, and a trace of why BayesPC stores half its configured draws.

- Label: unrun
- Evidence: FEASIBILITY.md; AMENDMENT-7.md; results/amendment-7/main/amendment7.json#/bayespc_counts

## C84

Chain layout, read from the artifact code before AMENDMENT-7 was sealed: BayesWC calls PyStan 3 with random_seed 1, which interleaves its 4 chains draw by draw; draws whose linear program is infeasible are dropped and the merge step reverses the list. In a cell that keeps all 1,600 draws, stored draw i is chain (1599 - i) mod 4 at iteration (1599 - i) div 4, so a block of 400 stored draws is a quarter of iteration time, not a chain.

- Label: authored diagnostic
- Evidence: AMENDMENT-7.md; results/freeze-amendment-7.json; results/amendment-7/main/amendment7.json#/B_cells/QuickSelect~1hybrid/layout

## C85

In the data the interleaving shows clearly only in ZAlgorithm hybrid BayesWC: stored-order lag 4 (lag 1 within a chain) is 0.314 and lag 8 is 0.198, and its multi-chain effective sample size of the leading coefficient is 507 of 1,600 against 1,607 from the single-sequence estimate. The other 16 BayesWC cells have stored-order autocorrelations of at most 0.067 in absolute value over lags 1 to 12; lag 4 is the largest of lags 1 to 6 in 3 of the 10 cells that keep all 1,600 draws.

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/B_cells/ZAlgorithm~1hybrid/acf_rank_lead_stored_order; results/amendment-7/main/amendment7.json#/B_cells/ZAlgorithm~1hybrid/ess_multi/lead_coef; results/amendment-2/main/amendment2.json#/mixing/ZAlgorithm~1hybrid~1bayeswc/ess_lead; results/amendment-7/main/amendment7.json#/A_layout_check/cells_1600_where_lag4_is_largest_of_lags_1_to_6; results/amendment-7/main/amendment7.json#/A_layout_check/acf_rank_lead

## C86

A chain-stratified block bootstrap (blocks of 12 iterations inside each chain, 20,000 replicates) keeps 90 of 90 earlier draws-only ranges on the same side of 0, or for c* the same status on containing 1: 42 of 42 AMENDMENT-3 rows and 48 of 48 AMENDMENT-6 rows. Width ratios, new over old, are 0.87 to 1.22 for AMENDMENT-3 and 0.96 to 1.09 (coverage at n = 1000) and 1.00 to 1.03 (leading coefficient) for AMENDMENT-6. Blocks of 6 and 25 iterations and the 3-chain Concat hybrid layout keep every row too. The QuickSort leading-coefficient c* range 5.22 to 7.41 becomes 5.22 to 7.62, and the all-7 Delta_Q range -2.966 to -2.129 becomes -2.965 to -2.111, with 933 of 20,000 replicates undefined.

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/primary; results/amendment-7/main/amendment7.json#/survival/C1/12; results/amendment-7/main/amendment7.json#/survival/C2; results/amendment-7/main/amendment7.json#/C1_bootstrap/12/QuickSort/lead/cstar/interval95; results/amendment-7/main/amendment7.json#/C2_bootstrap/n1000~112/all/delta_Q; results/amendment-7/main/amendment7.json#/C2_bootstrap/n1000~112~1concat_other_layout; results/amendment-7/main/amendment7.json#/C1_bootstrap/concat_other_layout_12

## C87

Rank-normalised split R-hat over 8 half-chains, 17 BayesWC cells: at most 1.0036 for the leading coefficient and log rho (ZAlgorithm hybrid) and at most 1.0046 for the sound and within-4-times indicators (Concat hybrid, leading coefficient); none is above the conventional 1.01. Over the 4 stored quarters of iteration time the same statistic is at most 1.0028.

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/B_summary; results/amendment-7/main/amendment7.json#/primary/rhat_summary; results/amendment-7/main/amendment7.json#/B_cells/QuickSort~1hybrid/rhat_quarters

## C88

Per-chain Table 1 fractions under leading-coefficient soundness stay close: QuickSort hybrid 0.951 to 0.977 over the 4 chain labels, QuickSort data-driven 0.030 to 0.050, Concat hybrid 0.953 to 0.980; the widest spread over the 17 BayesWC cells is 0.053 (ZAlgorithm data-driven). On QuickSort the 18 hybrid draws within 4 times the true cost split 9, 1, 5 and 3 over the chains, and c* computed chain by chain runs from 5.49 to 6.96 (quarter by quarter 4.84 to 7.36).

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/B_cells/QuickSort~1hybrid/indicators/S~1lead/per_chain; results/amendment-7/main/amendment7.json#/B_cells/QuickSort~1data_driven/indicators/S~1lead/per_chain; results/amendment-7/main/amendment7.json#/B_cells/Concat~1hybrid/indicators/S~1lead/per_chain; results/amendment-7/main/amendment7.json#/B_cells/ZAlgorithm~1data_driven/indicators/S~1lead/per_chain; results/amendment-7/main/amendment7.json#/B_cells/QuickSort~1hybrid/indicators/F4~1lead/per_chain; results/amendment-7/main/amendment7.json#/B_cstar_subsets/QuickSort/lead

## C89

Wilson 95% intervals for the Table 1 fractions and the F(4) shares with n set to the multi-chain effective sample size differ from those with n set to the kept draws by at most 0.0020 per end (ZAlgorithm hybrid F(4), leading coefficient).

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/B_cells/ZAlgorithm~1hybrid/indicators/F4~1lead/interval95_wilson_ess; results/amendment-7/main/amendment7.json#/B_cells/ZAlgorithm~1hybrid/indicators/F4~1lead/interval95_wilson_naive

## C90

Draw retention, the Table 1 denominator: 7 of 17 BayesWC cells keep fewer than the configured 1,600 draws, because a draw whose linear program is infeasible gives no bound, and every printed Table 1 BayesWC fraction equals sound over kept draws. Over the configured 1,600, with each dropped draw read as no bound at one end and as sound at the other, Concat hybrid, 96.7% (1,160 of 1,200), would lie between 72.5% and 97.5%; MapAppend hybrid, 100% (1,520 of 1,520), between 95.0% and 100%; QuickSort hybrid, 96.0% (1,500 of 1,562), between 93.75% and 96.1%; the other 4 cells move by less than 1 point.

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/B_cells/Concat~1hybrid/indicators/S~1lead/over_configured_1600; results/amendment-7/main/amendment7.json#/B_cells/MapAppend~1hybrid/indicators/S~1lead/over_configured_1600; results/amendment-7/main/amendment7.json#/B_cells/QuickSort~1hybrid/indicators/S~1lead/over_configured_1600; results/amendment-7/main/amendment7.json#/B_cells/Concat~1hybrid/dropped; results/amendment-7/main/amendment7.json#/B_check_against_amendment3; AMENDMENT-7.md

## C91

BayesPC stores half the configured hmc num_samples in all 17 cells (200 of 400; MedianOfMedians hybrid 300 of 600); the reason was not traced in code, and BayesPC gets no chain analysis.

- Label: released-output replay
- Evidence: results/amendment-7/main/amendment7.json#/bayespc_counts

## C92

AMENDMENT-7 was checked by a second implementation: the first record failed and is kept (14 of 15 checks; 1 of 210 bootstrap endpoints failed on an exact float comparison one unit in the last place apart; 15 of 16 planted corruptions rejected). Under AMENDMENT-8, a validator-only fix written after that failure, it passes 15 of 15 and rejects 16 of 16.

- Label: separately implemented local validation
- Evidence: results/amendment-7-validation.json#/passed; results/amendment-8-validation.json#/passed; results/amendment-8-validation.json#/corruption_tests; results/validation-disposition.json#/superseded; AMENDMENT-8.md

## C93

Clean rerun of AMENDMENT-7 from a fresh clone at commit 202025425d37db2bcb84af010278cbfaa1158102 and a fresh no-cache venv: 8,281 of 8,281 leaf fields equal, timings excluded.

- Label: clean rerun
- Evidence: results/rerun-amendment-7.json#/matched; results/rerun-amendment-7.json#/n_differences; results/rerun-amendment-7.json#/compared

## C94

A slip in the sealed AMENDMENT-7 text: its Why section says 6 of 17 BayesWC cells keep fewer than 1,600 draws; the run shows 7 of 17 (6 of the 14 both-mode cells and BubbleSort data-driven). The sealed file is not edited.

- Label: authored diagnostic
- Evidence: AMENDMENT-7.md; results/amendment-7/main/amendment7.json#/B_cells/BubbleSort~1data_driven/draws
