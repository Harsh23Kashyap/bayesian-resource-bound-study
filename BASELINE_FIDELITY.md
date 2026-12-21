# Baseline fidelity

Written 2026-12-09 before `scripts/baseline_dev.py` was run. The Verdict section is filled after the run.

## Reported

- Table 1 (p. 19): percentage of sound inferred bounds for 51 cells (10 benchmarks, Opt, BayesWC and BayesPC, data-driven and, for 7 benchmarks, hybrid). Headline row: QuickSort BayesWC, 4% data-driven against 96% hybrid; QuickSort BayesPC, 0% against 100%; QuickSort Opt, 0% in both modes.
- Table 9 (p. 47): 5th, 50th and 95th percentiles of the relative gap (predicted minus true, over true) for QuickSort at input sizes 10, 100 and 1000, 18 cells of 3 numbers. Headline: Hybrid BayesWC at n = 1000, 5.07 / 60.66 / 610.58.
- All transcribed values are in `src/reported_values.json`.

## Ours

- Re-scoring of the released outputs, not re-inference. Evidence label: released-output replay. The posterior draws come from the authors' artifact repository (github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102, kept in `private/` because the repository has no licence file); the same files are part of the CC-BY-4.0 Zenodo record 10.5281/zenodo.10937074, whose 2.87 GB Docker image was not downloaded here (see FEASIBILITY.md).
- Scoring code: `src/hybrid_rescore.py`, written for this study from the paper's definitions (Section 7, Appendix C) and the coefficient layout of the released JSON. It does not import the authors' Python.
- Development slice for this stage: the QuickSort benchmark only, which is 6 of 51 Table 1 cells and all 18 Table 9 cells. The other 45 Table 1 cells are scored by the sealed runner `scripts/run_reproduction.py` in the execution stage.
- Settings that differ from the paper: none known. Percentiles use numpy linear interpolation, which is what the authors' `run_analysis.py` calls. Machine: Apple M4 Pro, Python 3.12.13, numpy 2.1.3.

## Tolerance

Stated before running:
- Table 1: each cell must match the printed percentage when rounded to the precision the paper prints (one decimal, or whole percent when printed without a decimal). Any mismatch fails the cell.
- Table 9: each of the 54 numbers must match to the two printed decimals, with an absolute tolerance of 0.005 plus 1e-9 for rounding. Any mismatch fails the cell.
- The baseline passes if all 6 QuickSort Table 1 cells and all 18 Table 9 cells pass. A failed cell is investigated (coefficient key, size path, basis) before any extension design depends on it; a mismatch that remains is reported as a discrepancy, not tuned away.

## Verdict

Filled 2026-12-09 after one run of `scripts/baseline_dev.py` (actual local execution, released-output replay; receipt `results/receipts/baseline-dev.json.gz`, exit 0, 0.25 s; output `results/baseline-dev/baseline-dev.json`, sha256 559598f235c4ab56c7672ca2e084c3601834afdb04ced8f901f1aef20d6b81de).

- Table 1, QuickSort: 6 of 6 cells within tolerance. Data-driven BayesWC 4.01% (64 of 1596 draws sound, printed 4%); hybrid BayesWC 96.03% (1500 of 1562, printed 96%); data-driven BayesPC 0.0% of 200; hybrid BayesPC 100.0% of 200; Opt 0% in both modes.
- Table 9, QuickSort: 18 of 18 cells (54 of 54 numbers) within 0.005. Hybrid BayesWC at n = 1000: 5.0688 / 60.6637 / 610.5781 against printed 5.07 / 60.66 / 610.58.
- Verdict: within tolerance on the development slice. The remaining 45 Table 1 cells are scored only by the sealed runner in the execution stage.
