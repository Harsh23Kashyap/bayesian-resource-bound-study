# Exposure ledger

What was seen before the seal, so readers can judge how much the design could have been fitted to the outcome.

| Date | What was seen | Source | Bearing on the extension |
|---|---|---|---|
| 2026-12-09 | Table 1 fractions for all 51 cells, printed | the paper, p. 19 | These fix each cell's critical quantile, so the held-out sound, unsound and fallback outcomes of the rule are largely predictable from public numbers. The prediction in IDEAS.md was written from them. |
| 2026-12-09 | Table 1 fractions for all 51 cells recomputed with the authors' rule (51 of 51 match) | previous stage probe, private/notes/probe_table1.py | Same information as the printed table. |
| 2026-12-09 | Gap percentiles (5th, 50th, 95th at n = 10, 100, 1000) for QuickSort, QuickSelect, MedianOfMedians, all six method and mode pairs | previous stage probe, private/notes/probe_gaps.py | Bears on slack. Percentiles only; the bound at the rule's quantile was not computed for any benchmark except QuickSort. |
| 2026-12-09 | QuickSort development slice: Table 1 and Table 9 rescored | results/baseline-dev/baseline-dev.json | Baseline only. |
| 2026-12-09 | QuickSort development slice: log(predicted / true) at n = 1000 at 12 quantiles for the 4 Bayesian cells, block-bootstrap spread, lag autocorrelation | results/dev-power/dev-power.json | QuickSort's own term in the primary endpoint can be read from this file (about 3.25 minus 1.83 = 1.42 at the quantiles Table 1 implies). The other 6 benchmarks' terms were not computed before the seal. |
