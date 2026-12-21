# src

Scoring code written for this study from the paper's definitions; none of the authors' Python is imported.

- `hybrid_rescore.py`: loads the released posterior samples of bounds, applies the Table 1 soundness rule and the Appendix C relative gap, and hashes the 153 input files.
- `qrule.py`: the leave-one-benchmark-out quantile rule and the held-out outcome (sound, unsound or fallback).
- `extension.py`: the paired endpoint (mean log ratio at n = 1000), the block bootstrap and the sealed secondaries.
- `amend2.py`: the AMENDMENT-2 analyses (order-statistic identity, per-benchmark sound share and slack with block bootstrap, both-sound fixed-quantile estimand, same-quantile ratios, mixing diagnostics, appendix table audit). Sealed by AMENDMENT-2.md (`results/freeze-amendment-2.json`).
- `amend3.py`: the AMENDMENT-3 analyses (sound share S and budgeted share F(c) per cell in five soundness versions, exact crossover c*, block bootstrap with p values, Holm, the check that the sealed rule's q values follow from printed Table 1). Sealed by AMENDMENT-3.md (`results/freeze-amendment-3.json`).
- `amend5.py`: the AMENDMENT-5 analyses (tightest sound bound m and reported bound s per cell, regret R = log(s / m), the leave-one-benchmark-out quantile rule, the constant safety-factor control, the fixed-denominator mean over 7 benchmarks, block bootstrap with p values, Holm over 16, operating curve, effective sample sizes). Sealed by AMENDMENT-5.md (`results/freeze-amendment-5.json`).
- `amend6.py`: the AMENDMENT-6 analyses (delete-one-benchmark folds with both rules refitted, the fixed leading-coefficient m, the no-sound-draw failure state, the 2 by 2 of mean |R|, safety and slack against the true cost, exact Wilcoxon and sign tests and the t interval, draws-only and benchmark-resampled intervals). Sealed by AMENDMENT-6.md (`results/freeze-amendment-6.json`).
- `amend7.py`: the AMENDMENT-7 analyses (chain labels, layout check, rank-normalised split R-hat, multi-chain ESS, Wilson intervals, per-chain and per-quarter tables, draw retention, chain-stratified block bootstrap and the survival table of earlier draws-only ranges). Sealed by AMENDMENT-7.md (`results/freeze-amendment-7.json`).
- `reported_values.json`: Table 1 (51 cells) and Table 9 (18 cells) transcribed from the paper.

These files are sealed by PROTOCOL.md (`python3 -m prt check-seal .` from the toolkit). Run them through `scripts/run_reproduction.py` and `scripts/run_extension.py`.
