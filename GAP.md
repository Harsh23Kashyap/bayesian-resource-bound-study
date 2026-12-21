# GAP

Paper: Pham, Saad, Hoffmann, "Robust Resource Bounds with Static Analysis and Bayesian Inference", PACMPL 8 (PLDI 2024), Article 150, doi:10.1145/3656380.

## Demonstrated

- Hybrid AARA combines a type-based static analysis (AARA in RaML) with data-driven inference on code fragments the user marks with `Raml.stat`. With Bayesian inference (BayesWC, BayesPC) it returns a set of posterior samples of symbolic cost bounds instead of one bound.
- Data: 10 OCaml benchmarks with hand-written cost models in which a comparison costs 0.5 or 1.0 depending on the element value, so random inputs rarely show the worst case. Training inputs are small (for example QuickSort lists up to length 135) and the true worst-case bounds are derived by hand.
- Table 1 (p. 19): fraction of posterior bounds whose leading coefficient reaches the true one. On the 7 benchmarks that support both modes, hybrid beats data-driven in all 14 Bayesian cells (for example QuickSort BayesWC 4% against 96%, BayesPC 0% against 100%). Opt (one LP bound) is 0% sound in all 17 Opt cells.
- Tables 2 to 11: 5th, 50th and 95th percentiles of the relative gap at n = 10, 100 and 1000. Hybrid bounds are sound but can be loose: QuickSort Hybrid BayesWC has a median gap of 60.66 at n = 1000 (Table 9).
- Assumptions: monotone resource metric, exact tick costs, no measurement noise (Section 3.2). Theorems 6.1 and 6.2 give soundness on the observed data and in the limit of infinite data, not for a finite dataset that misses worst cases.

## Reproducible here

- Released-output replay: the artifact repository holds `inference_result.json` for all 51 Table 1 cells. Re-scoring needs Python and numpy only.
- Done in this stage on the development slice (QuickSort): a scorer written for this study (`src/hybrid_rescore.py`, not the authors' code) matches 6 of 6 Table 1 cells and 18 of 18 Table 9 cells (54 of 54 numbers to two decimals). See BASELINE_FIDELITY.md.
- Not reproducible here: fresh inference. It needs the x86 Docker image (OCaml 4.06, RaML, PyStan, Volesti, MKL), and Docker is not used on this laptop. So no new MCMC seeds; any resampling is over the released draws.

## Weakness

- The paper counts sound draws and reports gap percentiles but gives no rule for which posterior bound a user should act on. Its own application paragraph (p. 3) describes a fallback ("the cloud-service provider can rerun the job with more resources") without saying how to choose the bound before the ground truth is known.
- Any such rule has to be chosen on some benchmarks and used on others. The paper has no held-out evaluation of that kind, and no interval on its fractions (draws are autocorrelated MCMC output from 4 chains).
- Soundness at a fixed posterior quantile has a price in slack. Table 9 shows hybrid BayesWC is very wide (QuickSort 95th percentile gap 610.58 at n = 1000), so the hybrid bound a rule picks may be much looser than the data-driven bound picked by the same rule.
- One cell uses a hyperparameter chosen with the ground truth in view: MedianOfMedians Hybrid BayesPC uses theta1 = 41.128 instead of the rule value 841.128 (Appendix B.2).
- Appendix Table 7 (MedianOfMedians) repeats Table 8 (QuickSelect) number for number; the released MedianOfMedians outputs give different gaps (authored diagnostic from the previous stage). Likely a copy error in the appendix, not in the experiment.

## Prior work

- The paper itself does not choose a posterior quantile or evaluate a rule on held-out benchmarks (read in full, 53 of 53 pages).
- Probabilistic WCET work (references [1, 16, 32, 34, 63, 64, 68, 77] in the paper, for example Reghenzani, Santinelli and Fornaciari, TECS 2020, doi:10.1145/3396234) reports exceedance probabilities for concrete execution times with frequentist extreme-value fits; it does not address symbolic bounds or a held-out choice of quantile across programs.
- Split-conformal calibration (for example Angelopoulos and Bates, arXiv:2107.07511) is the general recipe for picking a threshold on calibration units so that a new exchangeable unit is covered with probability at least 1 - 1/(k + 1). Applying it with benchmarks as units to posterior-quantile choice for resource bounds was not found in the search recorded in IDEAS.md.

## Outcomes

- Useful: a held-out comparison, at the quantile a leave-one-benchmark-out rule chooses without the ground truth, that shows by how much the hybrid bound is looser or tighter than the data-driven bound at n = 1000, with a 95% interval that excludes a ratio of 1, plus counts of sound, unsound and fallback outcomes per arm.
- Tie: the 95% interval for the hybrid to data-driven bound ratio lies inside 0.8 to 1.25, so the two modes pay the same slack at the rule's quantile and the gain of hybrid is only in how often the rule can answer.
- Failure: the interval covers both a ratio below 0.8 and above 1.25 (inconclusive at 7 benchmarks), or the reproduction of Table 1 fails on more than the development slice, in which case the extension is not interpreted.
