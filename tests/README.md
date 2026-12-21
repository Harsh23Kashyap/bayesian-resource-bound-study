# tests

`test_core.py`: 11 tests of the scoring rule, the quantile rule and the bootstrap on synthetic inputs only; no released data needed.

`test_amend2.py`: 6 tests of the AMENDMENT-2 functions on synthetic inputs.

`test_amend3.py`: 6 tests of the AMENDMENT-3 functions on synthetic inputs, with c* checked against brute force.

`test_amend5.py`: 6 tests of the AMENDMENT-5 functions on synthetic inputs (point values against brute force, sorted soundness, the no-sound-draw convention, identity resample, bootstrap determinism, Holm and p values).

`test_amend6.py`: 7 tests of the AMENDMENT-6 functions on synthetic inputs.

`test_amend7.py`: 8 tests of the AMENDMENT-7 functions on synthetic inputs (chain labels for both layouts, quarters, split R-hat, ESS, lag-4 autocorrelation of interleaved chains, chain-block membership, Wilson intervals and the survival rule); 44 tests in total.

Run from the package folder: `private/venv/bin/python -m pytest -q tests`.
