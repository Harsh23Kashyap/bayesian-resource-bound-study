# AMENDMENT-1: validator fix (no change to the protocol, the runners or any result)

Date: 2026-12-09, stages 10 and 11.

## What failed
The first validation record, results/extension-validation.json, did not pass. 35 of 36 checks passed; one failed: "arm data_driven/bayespc: q, outcome, log ratio and failure multiple per held-out benchmark". The 7 held-out records in that arm are fallbacks. The sealed output writes a fallback as `{"q": null, "outcome": "fallback", "log_ratio": null}`; the validator wrote a fallback as `{"outcome": "fallback"}` and flagged the missing keys as differences. All 7 outcomes agreed (fallback in both).

Because the uncorrupted outputs already failed, the 13 corruption tests in that record were rejected for the wrong reason and carry no information.

## Fix
validate/validate_hybrid.py now (1) accepts a fallback record whose q, log ratio and failure multiple are absent or null and rejects one that carries any value, and (2) runs the corruption tests only after the uncorrupted outputs pass. Nothing else changed: same inputs, same definitions, same bootstrap seeds (10001 to 10004, 4 x 1000 replicates).

## New record
results/amendment-1-validation.json: passed, 36 of 36 checks, 13 of 13 corruption tests rejected. The failed record is kept unedited and is superseded in results/validation-disposition.json.
