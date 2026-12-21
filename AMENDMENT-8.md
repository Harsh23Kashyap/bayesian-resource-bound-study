# AMENDMENT-8: validator fixes for AMENDMENT-7 (validator only)

Date: 2026-12-11, final pass, stages 10 and 11. No producer file, seal, runner or result of AMENDMENT-7 changes. Written after the first AMENDMENT-7 validation record failed; nothing here is confirmatory.

## What failed

The first AMENDMENT-7 validation record (results/amendment-7-validation.json, kept unedited, `--rules a7`, 20,000 validator replicates, seeds 2026121491 upward) did not pass. 14 of 15 checks passed and 15 of 16 planted corruptions were rejected. Every exact check passed: 1,129 leaves of the 17 BayesWC cells and the other Concat hybrid layout, every split R-hat, quarter R-hat and ESS within 1e-6 relative (0 differ), the layout check, the BayesPC counts, the 56 counts against AMENDMENT-3, c* on every chain and quarter subset, the survival table (246 rows) and the primary count of 90 of 90. The C2 bootstrap check passed (48 of 48 intervals).

1. C1 bootstrap, 1 of 210 endpoints: the lower c* endpoint for Concat at n = 1000. The producer prints 2.095074544462718; the validator's own distribution holds the same jump point as 2.0950745444627175, one unit in the last place lower. The test compared by exact float equality, so all of that atom's replicates counted as below the producer's value and its position read 0.0507 against 0.025. The validator's own 2.5th percentile is the same jump point (2.0950745444627175, in the record's stream, seed 2026121492, and in two development streams); that atom holds positions 0.0108 to 0.0507 of the record's 20,000 replicates, so 0.025 falls inside it. This is a comparison bug, not a difference in the bootstrap.
2. Planted corruption not rejected: multiplying the QuickSort lead C1 c* upper endpoint by 1.5. The exact survival check compared the c* side and finiteness but not the c* width ratio, so a changed c* interval with an unchanged survival row passed the exact part.

## Fixes (`--rules a8`)

1. A bootstrap endpoint is located in the validator's distribution with a relative tolerance of 1e-9 on equality (P(X < v - e) and P(X <= v + e), e = 1e-9 max(1, |v|)). The 4-SE position rule is unchanged.
2. The survival check also recomputes the c* width ratio (new width / earlier width) when both c* intervals are finite.
3. Everything else unchanged: same validator file, seeds, replicate count (20,000), tolerances and corruption list.

Second record: `private/venv/bin/python -B validate/validate_amendment7.py private/src/hybrid_aara_artifact/benchmark_suite main results/amendment-8-validation.json --reps 20000 --rules a8`. results/validation-disposition.json names it as superseding the first record.
