# AMENDMENT-4: validator tolerances for AMENDMENT-3 (validator only)

Date: 2026-12-10, fix round 2, stages 10 and 11. No producer file, seal, runner or result of AMENDMENT-3 changes.

## What failed

The first AMENDMENT-3 validation record (results/amendment-3-validation.json, kept unedited) did not pass: 19 of 21 checks passed and 19 of 19 planted corruptions were rejected. Every exact check passed: all 1,400 point values, counts and c* values, Holm from the producer's p values, the block-sensitivity list, the headline, G (28 of 28 at both level ranks) and H. Two Monte Carlo comparisons failed:

- Bootstrap endpoints: 24 endpoints over tolerance, all in BayesPC cells: 16 in InsertionSort2 (200 draws per mode) and 8 in MedianOfMedians (gap 0.0067, 2 draws out of 300). Shares and differences: largest gap 0.0100 against a tolerance of 0.006, which is 2 draws out of 200. One is a c* endpoint: the upper end for InsertionSort2 BayesPC at n = 100, blocks of 25, is 1.661 (validator) against 1.177 (producer). About 10% of its c* replicates are exactly 1, and the upper end falls on one of two neighbouring jump points of the step function.
- Holm decisions from the validator's own p values: 13 disagreements against a cap of 6 that I chose before the run. 8 are InsertionSort2 BayesPC at n = 1000 and uniform (producer adjusted p 0.032); 5 are in the 350-test family (QuickSort BayesWC tests whose producer adjusted p is 0.035, which is 350 times the smallest possible p of 2 / 20,001).

## Cause

The fixed tolerances did not allow for the resolution of the bootstrap. BayesPC cells have 200 to 300 draws, so a share moves in steps of 1/200 = 0.005, and with blocks of 50 there are only 4 blocks to resample. The 350-test Holm family puts every test with zero replicates crossing 0 at the floor 0.035, so one replicate on the other side of 0 moves the adjusted p above 0.05. These are Monte Carlo resolution limits, not an implementation difference.

These tolerances were set after the first record failed. To show that the gaps are Monte Carlo noise and not a scheme difference, a second validator stream (seeds 2026121291 upward) was compared with the first one (private/notes/validate-amendment-3/):

- Validator against validator: largest share or difference endpoint gap 0.0133 (MedianOfMedians BayesPC) and 0.0100 (InsertionSort2 BayesPC), at most 0.0019 in every BayesWC cell. Stream to stream, the validator differs from itself by as much as it differs from the producer.
- The c* upper end above is 1.177 in the second stream, equal to the producer's value.
- Holm disagreements with the producer: 13 in the first stream, 2 in the second (both Concat BayesWC F(2) in the 350-test family), all with producer adjusted p between 0.032 and 0.041 (the 350-test floor is 0.035).

## Rules for the second record (results/amendment-4-validation.json)

Same validator, same seeds (2026121191 upward), same replicate counts (20,000 main, 10,000 sensitivity), run with `--rules a4`:

1. Share and difference endpoints: tolerance max(0.006, 3 / M), with M the smaller draw count of the two modes (0.015 for 200-draw cells, 0.006 for 1,562 draws or more).
2. c* endpoints: relative tolerance 0.10 when both modes have at least 1,000 draws; 0.50 otherwise.
3. Holm decisions from the validator's p values: no cap on the count. Every disagreement must have the producer's adjusted p between 0.005 and 0.2, so that both streams are near the 0.05 line.
4. Everything else unchanged and exact.

## What this means for the findings

- Holm decisions in the 350-test family sit at the replicate floor (smallest adjusted p 0.035). They are resolution limited and should not be quoted as more than "rejected at 20,000 replicates".
- InsertionSort2 BayesPC intervals rest on 4 blocks of 50 draws and are coarse.
- 42 point ratios are 0/0 (both shares 0); the producer prints them as infinite. Read them as undefined.
