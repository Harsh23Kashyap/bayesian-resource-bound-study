# IDEAS

## Candidates

1. Leave-one-benchmark-out quantile rule (chosen). Pick the posterior quantile q from 6 benchmarks so every training cell would be sound, apply it to the 7th, and compare hybrid against data-driven at that q: held-out outcome (sound, unsound, fallback), slack at n = 1000, and the input size at which an unsound bound first fails. Ties to Harsh's question 1. Needs only released draws.
2. Matched slack at each cell's own smallest sound quantile (the scout's first pick). Rejected after the development check: ordering draws by leading coefficient puts the first sound draw right at the true coefficient in both modes, so the matched slack measures only lower-order terms and is close to zero by construction. It also uses the ground truth to pick q, which a user cannot do.
3. Uncertainty on Table 1: block-bootstrap intervals on all 51 sound fractions. Cheap, but a summary of the paper's own numbers rather than a new result; kept as a secondary output of the reproduction.
4. Extrapolation stress test: for every posterior draw, the first input size at which the bound drops below the true cost, as a multiple of the largest training size. Kept as a secondary measure for unsound reports under the rule.
5. Hyperparameter sensitivity by re-inference (theta1 for MedianOfMedians Hybrid BayesPC, gamma0 for BayesWC). Rejected for this laptop: needs the x86 toolchain. Bounded instead by re-running the rule with that cell dropped.
6. Checker-miss estimate (question 2): treat the static part as a checker and estimate how often data-driven draws violate it without the true bound. Rejected: the released files do not separate which hybrid constraints came from the static part, so the check would need re-inference.
7. Method selection (question 3): predict from training-data features whether BayesWC or BayesPC gives the sound and tighter bound on a held-out benchmark. Rejected for now: 7 benchmarks give too few units for a selector.

## Novelty check

About 10 minutes, 2026-12-09.
- The paper's own Sections 7 and 8 and Appendices B and C (read in full): no quantile choice, no held-out evaluation across benchmarks, no intervals on Table 1.
- Paper's related work on measurement-based probabilistic WCET with extreme-value theory, closest: Reghenzani, Santinelli, Fornaciari, "Dealing with Uncertainty in pWCET Estimations", ACM TECS 19(5), 2020, https://doi.org/10.1145/3396234; Jiménez Gil et al., "Open Challenges for Probabilistic Measurement-Based Worst-Case Execution Time", IEEE ESL 9(3), 2017. Both treat a concrete execution time per program, not symbolic bounds or cross-program choice of quantile.
- Data-driven complexity inference: Goldsmith, Aiken, Wilkerson, "Measuring Empirical Computational Complexity", ESEC/FSE 2007, https://doi.org/10.1145/1287624.1287681 (point estimates by regression).
- Same group, later: arXiv:2309.01261, "Worst-Case Input Generation for Concurrent Programs under Non-Monotone Resource Metrics" (worst-case input generation, not posterior quantile choice).
- Split-conformal calibration: Angelopoulos and Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", arXiv:2107.07511. The rule here is a conformal-style threshold with benchmarks as units.
- Searches run: arXiv export API for ("resource bound" AND Bayesian), (conformal AND "static analysis"), (Pham AND Hoffmann); no match for the chosen idea. The OpenAlex list of the 13 works citing the paper could not be read (HTTP 429 on three tries), so citing works are not checked; this stays an open item for the next stage.

## Chosen hypothesis

Mechanism: in hybrid mode the static part fixes the cost of the code outside the `Raml.stat` fragment, so only a small share of posterior draws is unsound in every benchmark (critical quantiles from 0 to about 0.43 in Table 1), while in data-driven mode the share is near 1 on the hard benchmarks (QuickSort 0.96, QuickSelect 0.998). A leave-one-benchmark-out rule therefore takes a low quantile for hybrid and a quantile near the posterior maximum for data-driven. Because hybrid BayesWC posteriors are very wide (Table 9), the hybrid bound at its low quantile can still be looser than the data-driven bound near its maximum.

Prediction for the primary endpoint (BayesWC, 7 held-out benchmarks): the mean of log(hybrid bound / data-driven bound) at n = 1000, each at its own rule-chosen quantile, is above 0 (hybrid looser), with the 95% interval above log(1.25).

Outcomes that can be told apart:
- Hybrid looser: interval above log(1.25). Hybrid buys reliability with slack; data-driven at the right quantile is tighter but the right quantile is near its maximum draw.
- Hybrid tighter: interval below log(0.8). Hybrid buys reliability and tightness together.
- Tie: interval inside log(0.8) to log(1.25).
- Inconclusive: anything else.
Secondary, stated in advance: both modes have about 1 unsound held-out report in 7 per method under the rule (the conformal floor is 6 of 7 sound under exchangeability), and data-driven BayesPC falls back on all 7 held-out benchmarks because 3 of its 7 cells have no sound draw.
