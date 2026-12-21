# PROTOCOL: a held-out quantile rule for Hybrid AARA posteriors

## Status at registration

UNRUN; locally frozen on 2026-12-09 by `python3 -m prt seal` (results/freeze.json). The extension has not been run on released data. Before the seal only the development slice (QuickSort) was scored; results/exposure-ledger.md lists everything seen.

## Question

A user of Hybrid AARA gets a set of posterior bounds and has to act on one. If the posterior quantile is chosen on other programs, without the true bound of the program at hand, how often is the chosen bound sound, and how loose is it, in hybrid mode compared with fully data-driven mode? This is Harsh's question 1 (when an estimate is reliable enough to act on, and when to fall back) asked of the paper's own benchmarks.

## Hypothesis

Hybrid posteriors put little mass below the true leading coefficient on every benchmark, so a leave-one-benchmark-out rule picks a low quantile in hybrid mode and a quantile near the maximum draw in data-driven mode. Because hybrid BayesWC posteriors are wide, the hybrid bound at its chosen quantile is looser at n = 1000 than the data-driven bound at its chosen quantile: the mean log ratio (hybrid over data-driven) is above log(1.25). Competing outcomes, a tighter hybrid bound or a tie, are defined under Analysis plan.

## Data

- Released posterior samples of bounds (`inference_result.json`) and training inputs (`input_data.json`) from the artifact of Pham, Saad and Hoffmann (PLDI 2024): github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102, the same artifact as Zenodo 10.5281/zenodo.10937074 (CC-BY-4.0). 153 files, combined digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de (`hybrid_rescore.input_digest`).
- Draw counts: BayesWC 1520 to 1600 per cell, BayesPC 200 to 300 per cell.
- True worst-case bounds and soundness thresholds as in the paper (Appendix C), encoded in `src/hybrid_rescore.py`.

## Evaluation cohort

- Fixed rule: all 7 benchmarks that have both modes (MapAppend, Concat, InsertionSort2, QuickSort, QuickSelect, MedianOfMedians, ZAlgorithm), each held out once, for BayesWC and BayesPC in both modes: 28 cells, 14 held-out (benchmark, method) pairs.
- The 3 data-driven-only benchmarks (BubbleSort, Round, EvenOddTail) enter only one secondary analysis (as extra data-driven training cells).
- Development slice used before the seal: QuickSort (6 Table 1 cells, 18 Table 9 cells, dev power check). QuickSort stays in the cohort because 7 units cannot spare one; its exposure is recorded in the ledger and a secondary analysis reports the primary endpoint without QuickSort.

## Methods

1. Order each cell's draws by the leading coefficient (stable sort). The bound reported at quantile q is the draw at 0-based rank ceil(q M), capped at M - 1.
2. A cell's critical quantile u is its fraction of unsound draws (leading coefficient below the true one); it is undefined when no draw is sound.
3. Leave-one-benchmark-out rule, per arm (mode by method): q is the largest u among the 6 training benchmarks. If any training cell has no sound draw, the rule falls back and reports nothing for the held-out benchmark.
4. Held-out record: outcome (sound, unsound, fallback), q, log(predicted / true) at n = 1000 on the paper's size path, and for unsound reports the first integer size at which the bound drops below the true cost, divided by the largest training input size of that benchmark.
5. Uncertainty: block bootstrap of the stored draw sequence in every cell (BayesWC blocks of 50, BayesPC blocks of 25, non-overlapping, resampled with replacement), recomputing every u and the whole rule in each replicate; then, for the full interval, resampling the 7 benchmarks with replacement.
6. Reproduction in the same stage: `scripts/run_reproduction.py` scores all 51 Table 1 cells and all 18 Table 9 cells against `src/reported_values.json` with the tolerances in BASELINE_FIDELITY.md, and records gap percentiles for all cells with a closed-form worst case.

Code: `src/hybrid_rescore.py`, `src/qrule.py`, `src/extension.py`, runners `scripts/run_reproduction.py` and `scripts/run_extension.py`, tests `tests/test_core.py`. All written for this study; none of the authors' Python is imported.

## Control

Fully data-driven inference on the same benchmarks, the same training inputs, the same method (BayesWC or BayesPC), the same rule and the same held-out split. This is the paper's own comparison arm and is equally informed: both modes see the same data and the rule sees the same 6 training benchmarks. Opt is not a control because it returns one bound and is 0% sound in all 17 Opt cells.

## Primary endpoint

For BayesWC, over the held-out benchmarks where both modes report a bound: D_j = log(B_hybrid / T) minus log(B_data-driven / T) at n = 1000, which equals log(B_hybrid / B_data-driven). Primary endpoint: the mean of D_j, reported with its exponential (the geometric-mean ratio of the hybrid bound to the data-driven bound) and a 95% interval. Numerical target from the hypothesis: interval lower end above log(1.25) = 0.223.

## Analysis plan

- Independent unit: the benchmark (7). Draws within a cell are autocorrelated MCMC output (QuickSort development check: lag-1 autocorrelation of the leading coefficient 0.01 for both BayesWC cells, 0.65 and 0.95 for the BayesPC cells, near 0 by lag 50), so draws are resampled in blocks, never singly.
- Clustering: two levels, benchmarks and draw blocks within a cell; the full interval resamples both, the inner interval resamples draws only (benchmark set fixed).
- Interval: percentile 95% interval of the bootstrap mean of D_j, pooled over 10 bootstrap seeds (1 to 10) of 2000 replicates each (20,000 replicates; the minimum would be 1 seed). Per-seed intervals are reported too.
- Minimum detectable effect: with 7 units a 95% interval excludes 0 only if the mean of D_j exceeds about 0.92 times the between-benchmark standard deviation of D_j (t with 6 degrees of freedom, 2.447, over the square root of 7). On the development slice QuickSort's D is about 1.42 with a draw-bootstrap standard deviation of about 0.22, so the within-cell noise does not hide an effect of that size; the between-benchmark spread is unknown before the run.
- Discordant-pair floor for outcome counts (secondary): over 14 held-out pairs an exact McNemar test reaches two-sided p below 0.05 only with at least 6 discordant pairs, all in one direction. Fewer discordant pairs are reported as counts only, with no test.
- Equivalence margin for a tie: ratio 0.8 to 1.25 (log -0.223 to 0.223).
- Decision: hybrid looser if the full interval lies above 0.223; hybrid tighter if it lies below -0.223; tie if it lies inside -0.223 to 0.223; inconclusive otherwise. Fewer than 4 benchmarks with both modes reporting also counts as inconclusive.

## Secondary measures

- Outcome counts (sound, unsound, fallback) per arm, of 7 each, and the rule's q per held-out benchmark.
- BayesPC arms: the same records; the paired endpoint is reported only if at least 4 benchmarks have both modes reporting.
- Second-largest training u (conformal level 5 of 7) instead of the largest.
- Data-driven training pool enlarged with the 3 data-driven-only benchmarks.
- Draws ordered by the predicted cost at n = 1000 instead of the leading coefficient.
- MedianOfMedians Hybrid BayesPC cell dropped (its theta1 was set by hand, Appendix B.2).
- Block lengths doubled (100 and 50), seed 1 only.
- Inner (draws-only) interval of the primary endpoint.
- Failure-size multiples for unsound reports.
- Primary endpoint without QuickSort (computed from the per-benchmark D_j in the output).
- Reproduction: Table 1 cells matched of 51, Table 9 cells matched of 18.

## Costs

CPU only. Reproduction about 1 s. Extension: 10 seeds of 2000 replicates over 34 cells plus 5 secondary analyses, estimated at a few minutes; run through `prt heavy`. No network, no model, no GPU.

## Rerun tolerance

The clean rerun uses a new run name and the same seeds. Point estimates, counts and q values are deterministic and must match exactly; the seeded intervals must match exactly. If they differ, the cause is found and recorded in an amendment before any result is used. Across the 10 seeds, the per-seed interval endpoints are expected to vary by under 0.05 log units; a larger spread is reported as Monte Carlo error.

## Failure handling

- Broken seal: both runners stop before reading data. A fix is written as AMENDMENT-1.md and run in a new directory; the failed attempt stays.
- Reproduction mismatch outside the development slice: reported cell by cell; the extension still runs, and any benchmark with a Table 1 mismatch is flagged next to its extension result in FINDINGS.md.
- Runner crash: the log and partial progress.jsonl are kept; the rerun uses a new run name.
- Fewer than 4 BayesWC pairs: primary endpoint inconclusive by rule.

## Validation scope

- Covers the released posterior samples only: one MCMC run per cell, as published. It cannot speak to new inference seeds, other hyperparameters or other benchmarks.
- Soundness is the paper's asymptotic leading-coefficient rule; slack is measured at n = 1000 on the paper's size paths (MapAppend both lists of length n; Concat n inner lists, 5n elements).
- 7 benchmarks are few and were chosen by the authors, so the exchangeability behind the rule's 6-of-7 floor is an assumption, not a fact.

## Unrun

- Fresh inference, which needs the x86 Docker image: `docker build -t hybrid_aara .` in the artifact repository (not allowed on this laptop).
- Check that the GitHub files equal the CC-BY-4.0 Zenodo copy: `curl -L -o cache/datasets/zenodo-10937074-hybrid-aara/hybrid_aara.tar.gz "https://zenodo.org/records/10937074/files/hybrid_aara.tar.gz?download=1"`, then list the image layers with `tar -tzf` and compare sha256 of every `inference_result.json`, `input_data.json` and `config.json` with the clone (stopped this stage at about 15 MB after roughly 3 minutes).
- Citing-works check for novelty: `curl "https://api.openalex.org/works?filter=cites:W4399850761&per-page=50"` (HTTP 429 three times this stage).
- Execution stage commands (not run in this stage):
  - `cd ../../toolkit && python3 -m prt heavy -- ./private/venv/bin/python ./scripts/run_reproduction.py ./private/src/hybrid_aara_artifact/benchmark_suite main`
  - `cd ../../toolkit && python3 -m prt heavy -- ./private/venv/bin/python ./scripts/run_extension.py ./private/src/hybrid_aara_artifact/benchmark_suite main`
  - Clean rerun: the same two commands with run name `rerun`.
