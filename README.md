# Hybrid AARA re-scored from the released posterior samples

[Open the website](https://harsh-bayesian-resource-bounds.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/bayesian-resource-bound-study)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

A re-scoring study of Pham, Saad and Hoffmann, "Robust Resource Bounds with Static Analysis and Bayesian Inference", PACMPL 8 (PLDI 2024), Article 150, DOI 10.1145/3656380. It re-scores the posterior samples of bounds the authors released (one MCMC run per cell) with code written from the paper's definitions. This is a reanalysis of released outputs, not a reproduction of the inference: no new inference was run, and every bootstrap seed resamples stored draws.

Copies used: paper.pdf from Zenodo record 10.5281/zenodo.10937074 (53 pages, sha256 3a0ba59b8b22; Table 1 on p. 19, Table 7 on p. 42, Table 8 on p. 45, Table 9 on p. 47) and the released outputs at github.com/LongPham7/hybrid_aara_artifact, commit 202025425d37db2bcb84af010278cbfaa1158102 (153 files). Whether the Zenodo Docker image holds byte-identical files was not checked, so every number is pinned to that commit.

Two definitions are tagged on every number. Leading-coefficient soundness (lead) is the paper's Table 1 rule. Coverage at n = 1000 (n1000) means the bound at n = 1000, the paper's largest input size, is at least the true cost there; it was named after the n = 1000 counts had been seen, so it is a post hoc choice. Inferential statements are for BayesWC only.

## Primary result: exact re-scoring of the released outputs (released-output replay)

- Table 1, fraction of sound inferred bounds (lead): 51 of 51 cells match at the printed precision. Headline: QuickSort BayesWC, 4.0% data-driven (64 of 1,596 draws) against 96.0% hybrid (1,500 of 1,562).
- QuickSort Table 9: 18 of 18 cells (54 of 54 numbers) match to two decimals; Hybrid BayesWC at n = 1000 gives 5.07, 60.66 and 610.58 at the 5th, 50th and 95th percentiles.
- Appendix Tables 2, 3, 4, 6, 8, 9 and 11 match on 351 of 351 gap percentiles in a separately implemented check (the same producer wrote both implementations; the second imports none of the first). Table 10 (Round) matches 27 of 27 and is outside the 351; Table 5 has no closed-form worst case here.

## Erratum candidate: Table 7 repeats Table 8

Printed Table 7 (MedianOfMedians, p. 42) matches 0 of 54 numbers for MedianOfMedians and repeats Table 8 (QuickSelect, p. 45) on 54 of 54. The released MedianOfMedians samples at commit 2020254 give a Hybrid BayesWC gap at n = 1000 of -0.27, 0.25 and 3.04 against 2.48, 31.90 and 328.10 printed. A copying slip in the appendix table is the candidate explanation until the GitHub files are checked against the Zenodo copy. Among the parsed values of the other appendix tables no other exact duplicate was found.

## Chain layout and draw retention (AMENDMENT-7, exploratory post-outcome diagnostic)

AMENDMENT-7 was sealed before any of its quantities was computed on the released draws.

- Layout, from the artifact code: BayesWC calls PyStan 3 with random_seed 1, which interleaves its 4 chains draw by draw; draws whose linear program is infeasible are dropped and the merge step reverses the list. A block of 400 stored draws is a quarter of iteration time, not a chain.
- A chain-stratified block bootstrap (blocks of 12 iterations inside each chain, 20,000 replicates) keeps 90 of 90 earlier draws-only ranges on the same side of 0 (for c*, the same status on containing 1). Width ratios, new over old: 0.87 to 1.22 (AMENDMENT-3) and 0.96 to 1.09 (AMENDMENT-6, n1000).
- Rank-normalised split R-hat over 8 half-chains is at most 1.0046 across the 17 BayesWC cells. Per-chain Table 1 fractions stay close: QuickSort hybrid 0.951 to 0.977, QuickSort data-driven 0.030 to 0.050. Wilson intervals with n set to the effective sample size move by at most 0.0020 per end.
- Draw retention, the Table 1 denominator: 7 of 17 BayesWC cells keep fewer than the configured 1,600 draws, and every printed Table 1 BayesWC fraction is sound over kept draws. Concat hybrid, 96.7% (1,160 of 1,200), would lie between 72.5% and 97.5% over the configured 1,600, with each dropped draw read as no bound at one end and as sound at the other.
- The sealed AMENDMENT-7 text says 6 of 17 cells keep fewer than 1,600 draws; the run shows 7 of 17. The sealed file is not edited.

## Beside it: the QuickSort tightness contrast (AMENDMENT-3, exploratory re-estimate)

Table 1 counts a bound as sound however loose it is. On QuickSort BayesWC, lead: hybrid 1,500 of 1,562 sound but 18 of 1,562 (1.15%) sound and within 4 times the true cost at n = 1000; data-driven 64 of 1,596 sound and 55 of 1,596 (3.45%) within 4 times; difference -0.0229 (nominal 95% range -0.0330 to -0.0134). n1000: 28 of 1,562 (1.79%) against 60 of 1,596 (3.76%), -0.0197 (-0.0310 to -0.0088). The contrast was first seen in AMENDMENT-2, so this is a re-estimate. The crossover c*, about 6.1 (5.2 to 7.4) on 18 qualifying hybrid draws, is close to what printed Table 9 implies; the new part is that 55 of the 64 sound data-driven draws are within 4 times.

## Exploratory diagnostic: regret of a calibrated quantile rule (AMENDMENT-5, with AMENDMENT-6)

This diagnostic does not meet a confirmatory bar: the only sealed hypothesis failed, every positive result comes from amendments written after outcomes were seen, both implementations of each analysis come from the same producer, and there are no new inference seeds.

- Setup: the 7 benchmarks run in both modes, BayesWC. In each cell m is the mode's own best sampled sound draw (smallest B(1000) / T(1000) among the draws that meet the definition) and s is the reported bound; regret R = log(s / m), loss |R|. m differs by mode and by stored draw count, so the two modes are measured against different targets. Rule Q takes q as the largest unsound share among the other 6 benchmarks, so calibration uses those benchmarks' true costs.
- Lead (the paper's Table 1 rule): mean |R| 1.84 hybrid and 3.02 data-driven, difference -1.18. Over the 7 benchmarks as units it is inconclusive: t interval -2.49 to 0.13 (p 0.069), exact Wilcoxon p 0.109, exact sign test p 0.45. With QuickSelect dropped it is +0.24 (draws-only -1.77 to 0.28), so its sign is undetermined. The draws-only range on all 7, -2.38 to -0.90, is conditional on the 19,155 of 20,000 replicates where every cell has a sound draw; the other 845 are a failure state.
- n1000 (post hoc): mean |R| 1.27 hybrid and 3.85 data-driven, difference -2.58. Also inconclusive over the 7 benchmarks as units: t interval -6.19 to 1.04 (p 0.13), Wilcoxon p 0.078, sign p 0.45. Its draws-only range, -2.97 to -2.13, is conditional on the 95,691 of 100,000 defined replicates; in the other 4,309 the sparse data-driven QuickSelect cell (3 covering draws of 1,600) has no sound draw. The benchmark-resampled sensitivity range is -5.57 to -0.33.
- Control, a constant safety factor on the posterior median (rule K): mean |R| hybrid 1.50, data-driven 4.50 (n1000).
- Signed margin log(s/T) against the true cost, which needs no m: every mode and rule is safe on 6 of 7 benchmarks, a count fixed by max-u calibration, not a matched condition. Safe slack, mean over the 6 safe Q reports: hybrid 1.74, data-driven 4.19. Unsafe shortfall of the one unsafe Q report: hybrid -0.32 (MedianOfMedians), data-driven -1.59 (QuickSelect). Because m differs by mode, the difference in |R| is not slack alone.
- Delete-one-benchmark refits (AMENDMENT-6): under n1000 the point value is below 0 in 7 of 7 folds (-1.21 to -3.68); any two folds share 5 of 6 benchmarks, so this is one sensitivity pattern, not 7 confirmations.

## The sealed held-out rule, a disclosed failed output

PROTOCOL.md (sealed 9 Dec) chose a posterior quantile q on the other 6 benchmarks and compared the held-out hybrid and data-driven BayesWC bounds at n = 1000. Point value: ratio 0.61 (mean log ratio -0.501); the sealed hypothesis (hybrid looser) is not supported. Its bootstrap did not follow PROTOCOL.md Methods 5, so the printed interval of 0.049 to 78.5 has no claimed coverage.

FINDINGS.md has every number, the per-benchmark tables (with m and the signed margins), the multiplicity notes and the unrun steps. CLAIMS.md and claims.json list each claim with its evidence.

## What was built

A static site (website/) that leads with the re-scoring and the erratum, then lets a reader pick one of the 14 two-mode cells and compare the modes: counts under both definitions, and for BayesWC the regret of each mode, m, the signed margin and the delete-one fold (BayesPC shows stored draws, within-4 counts and effective sample sizes only). It exports a record that website/tools/check_export.py ties back to the data and claims.

## How to run

From this folder, with uv and Python 3.12:

```
UV_PROJECT_ENVIRONMENT=$PWD/private/venv uv sync --frozen --project environment
git clone https://github.com/LongPham7/hybrid_aara_artifact private/src/hybrid_aara_artifact
git -C private/src/hybrid_aara_artifact checkout 202025425d37db2bcb84af010278cbfaa1158102
private/venv/bin/python -m pytest -q tests
private/venv/bin/python scripts/run_reproduction.py private/src/hybrid_aara_artifact/benchmark_suite myrun
private/venv/bin/python scripts/run_extension.py private/src/hybrid_aara_artifact/benchmark_suite myrun
private/venv/bin/python validate/compare_rerun.py myrun "$(mktemp -d)/rerun.json"
private/venv/bin/python validate/validate_hybrid.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation.json"
PYTHONPATH=../../toolkit private/venv/bin/python scripts/run_amendment2.py private/src/hybrid_aara_artifact/benchmark_suite myrun
private/venv/bin/python validate/compare_amendment2_rerun.py myrun "$(mktemp -d)/rerun-a2.json"
PYTHONPATH=../../toolkit private/venv/bin/python validate/validate_amendment2.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation-a2.json" --reps 10000
PYTHONPATH=../../toolkit private/venv/bin/python scripts/run_amendment3.py private/src/hybrid_aara_artifact/benchmark_suite myrun
private/venv/bin/python validate/compare_amendment3_rerun.py myrun "$(mktemp -d)/rerun-a3.json"
PYTHONPATH=../../toolkit private/venv/bin/python validate/validate_amendment3.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation-a3.json" --rules a4
PYTHONPATH=../../toolkit private/venv/bin/python scripts/run_amendment5.py private/src/hybrid_aara_artifact/benchmark_suite myrun
private/venv/bin/python validate/compare_amendment5_rerun.py myrun private/src/hybrid_aara_artifact/benchmark_suite "$(mktemp -d)/rerun-a5.json"
PYTHONPATH=../../toolkit private/venv/bin/python validate/validate_amendment5.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation-a5.json"
PYTHONPATH=../../toolkit private/venv/bin/python scripts/run_amendment6.py private/src/hybrid_aara_artifact/benchmark_suite myrun
PYTHONPATH=../../toolkit private/venv/bin/python validate/compare_amendment6_rerun.py myrun private/src/hybrid_aara_artifact/benchmark_suite "$(mktemp -d)/rerun-a6.json"
PYTHONPATH=../../toolkit private/venv/bin/python validate/validate_amendment6.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation-a6.json"
PYTHONPATH=../../toolkit private/venv/bin/python scripts/run_amendment7.py private/src/hybrid_aara_artifact/benchmark_suite myrun
PYTHONPATH=../../toolkit private/venv/bin/python validate/compare_amendment7_rerun.py myrun private/src/hybrid_aara_artifact/benchmark_suite "$(mktemp -d)/rerun-a7.json"
PYTHONPATH=../../toolkit private/venv/bin/python validate/validate_amendment7.py private/src/hybrid_aara_artifact/benchmark_suite main "$(mktemp -d)/validation-a8.json" --rules a8 --reps 20000
```

environment/README.md gives the input digest to check first. Recorded wall times on this laptop: extension 102 s and 164 s, AMENDMENT-2 about 460 s (validator about 310 s), AMENDMENT-3 384 s main and 164 s clean rerun (validator 106 s), AMENDMENT-5 281 s and 282 s (validator 259 s), AMENDMENT-6 209 s and 200 s (validator 204 s), AMENDMENT-7 223 s main and 223 s clean rerun (AMENDMENT-8 validator 64 s); the reproduction takes seconds. The amendment runners and validators check the seals through the toolkit's prt.integrity module, so its folder (../../toolkit beside this package in the batch layout) must be on PYTHONPATH.

Site: `cd website && npm ci && SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/ npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1). Set `SITE_BASE` to the path the host serves the site under and `SITE_URL` to its origin (proposed, not reserved) before building.

## Evidence labels

Re-scoring and extension numbers: released-output replay, actual local execution. Clean reruns from a fresh clone and a no-cache environment: reproduction 994 fields, extension 587, AMENDMENT-2 7,251, AMENDMENT-3 19,548, AMENDMENT-5 4,086, AMENDMENT-6 6,810, AMENDMENT-7 8,281, all equal. Validators, separately implemented local validation by the same producer: the first sealed-run record failed on a validator bug and is kept, the fixed one passes 36 of 36; AMENDMENT-2 30 of 30; the first AMENDMENT-3 record passed 19 of 21 and is kept, then 21 of 21 under AMENDMENT-4.md; AMENDMENT-5 20 of 20; AMENDMENT-6 15 of 15; the first AMENDMENT-7 record passed 14 of 15 (1 of 210 bootstrap endpoints failed an exact float comparison) and is kept, then 15 of 15 with 16 of 16 planted corruptions rejected under AMENDMENT-8.md. Site: locally QA checked. Fresh inference: unrun. Deployment: awaiting deployment.

## Limits

- One released MCMC run per cell; bootstrap seeds resample stored draws and are not MCMC seeds.
- 7 benchmarks chosen by the authors, not a population sample. Concat gives -10.77 of the -18.04 n1000 regret sum, and QuickSelect alone sets the data-driven q.
- Every amendment is exploratory: each was frozen after earlier results were seen. Coverage at n = 1000 was named after the counts were seen. No result here is confirmatory.
- The bootstrap ranges are nominal percentile ranges applied to extremes; their null calibration is not shown.
- BayesPC cells have effective sample sizes as low as 5.9 of 300 draws, so BayesPC is described, not tested; BayesPC stores half its configured draws in all 17 cells, for a reason not traced in code.
- Chain labels are exact only in the 10 of 17 BayesWC cells that keep all 1,600 draws; for Concat hybrid, whether a whole chain was dropped cannot be told from the file.
- QuickSort was the development slice scored before the first seal.

## Not yet run

- Fresh BayesWC and BayesPC inference with a new seed. The authors' Dockerfile toolchain (OCaml 4.06.0, core v0.11.3, Intel oneAPI MKL, an x86-64 Clp 1.17.9 binary and PyStan 3) does not fit this laptop without Docker, and the Stan seed is fixed at 1 in the source; no native install was attempted. Next step on x86-64 Linux: `docker build -t hybrid_aara .` in the artifact repository, change random_seed, rerun QuickSort BayesWC and compare it with the released QuickSort first.
- Byte comparison of the GitHub files with the Zenodo copy (command in FINDINGS.md).

## Licenses and credits

Code written for this study is MIT (LICENSE). The authors' artifact code and released outputs are not included: the GitHub repository has no licence file, so this study reimplements the scoring from the paper's definitions and the released files are fetched by the commands above. The licensed archive is Zenodo 10.5281/zenodo.10937074 (CC-BY-4.0). DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md list everything else.


An independent study of "Robust Resource Bounds with Static Analysis and Bayesian Inference" (Pham, Saad and Hoffmann); not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Published explorer

https://harsh-bayesian-resource-bounds.dhruv249983.chatgpt.site

Source: https://github.com/Harsh23Kashyap/bayesian-resource-bound-study

The primary protocol failure and exploratory status remain visible. Publication does not establish a new-inference replication or close the remaining source and manual reviews.

## Strict JSON exports

Some archived result files contain non-finite numeric values that strict JSON parsers reject. The [companion exports](interop/manifest.json) replace those values with `null` and record every original value and JSON Pointer. The original files and their evidence hashes remain unchanged. Verify the exports with `python3 tools/export_strict_json.py`.
