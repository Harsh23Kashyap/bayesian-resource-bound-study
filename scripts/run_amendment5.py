"""Sealed runner for AMENDMENT-5 (within-cell regret of bound rules on the released posterior samples).

Usage: python scripts/run_amendment5.py <artifact_benchmark_suite_dir> <run_name> [--main-reps N --sens-reps N]
Writes results/amendment-5/<run_name>/amendment5.json and progress.jsonl. Refuses to start if any of the
4 seals is broken or the run directory exists.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import amend5 as a5  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

SEED_BASE = 2026121200
SEALS = ["results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json"]
HEADLINE_CELL = ("QuickSort", "bayeswc")


def finite(x):
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return "infinite" if math.isinf(x) else "undefined"
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--main-reps", type=int, default=a5.MAIN_REPS)
    ap.add_argument("--sens-reps", type=int, default=a5.SENS_REPS)
    a = ap.parse_args()
    problems = [p for s in SEALS for p in integrity.check_seal(PKG, s)]
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "amendment-5", a.run_name)
    os.makedirs(out, exist_ok=False)
    prog = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    seed = [SEED_BASE]

    def next_seed():
        seed[0] += 1
        return seed[0]

    def step(name, **kw):
        integrity.append_progress(prog, {"step": name, "seconds": round(time.time() - t0, 1), **kw})

    n_files, digest = hr.input_digest(a.root)
    rec = {"label": "AMENDMENT-5, exploratory, released-output replay", "amendment": "AMENDMENT-5.md (sealed)",
           "input_files": n_files, "input_sha256": digest, "seed_base": SEED_BASE, "main_reps": a.main_reps,
           "sens_reps": a.sens_reps, "blocks": a5.BLOCKS, "benchmarks": a5.BENCHES}
    data = {m: {(b, mode): hr.load_coeffs(a.root, b, mode, m) for b in a5.BENCHES for mode in a5.MODES}
            for m in ("bayeswc", "bayespc")}
    for m, d in data.items():
        for (b, mode), x in d.items():
            _, rho, _ = a5.cell_arrays(b, x, "n1000")
            if not np.all(rho > 0):
                sys.exit(f"non-positive bound at n = 1000 in {b}/{mode}/{m}: log regret undefined")
    step("loaded")

    # Point values: both methods, both soundness versions.
    rec["point"] = {f"{m}/{v}": a5.point(data[m], v) for m in ("bayeswc", "bayespc") for v in a5.VERSIONS}
    step("point values")

    # Primary bootstrap: BayesWC, n1000, blocks of 50, main replicates.
    boots = {}
    bt = a5.boot(data["bayeswc"], "n1000", a5.BLOCKS[0], a.main_reps, next_seed())
    boots["n1000/50"] = a5.summarise_boot(bt)
    step("primary bootstrap", replicates=a.main_reps)
    for L in a5.BLOCKS[1:]:
        boots[f"n1000/{L}"] = a5.summarise_boot(a5.boot(data["bayeswc"], "n1000", L, a.sens_reps, next_seed()))
        step(f"block sensitivity {L}")
    boots["lead/50"] = a5.summarise_boot(a5.boot(data["bayeswc"], "lead", a5.BLOCKS[0], a.sens_reps, next_seed()))
    step("lead-coefficient sensitivity")
    rec["bootstrap"] = boots

    # Holm family: 2 full-level contrasts and 14 per-benchmark contrasts, primary bootstrap.
    main = boots["n1000/50"]
    fam = {"full_Q": main["full_Q"]["p"], "full_K": main["full_K"]["p"]}
    for b in a5.BENCHES:
        fam[f"{b}|dQ"] = main["per_benchmark"][b]["dQ"]["p"]
        fam[f"{b}|dK"] = main["per_benchmark"][b]["dK"]["p"]
    adj = a5.holm(fam)
    floor = 2.0 / (a.main_reps + 1)
    rec["holm"] = {"tests": len(fam), "raw_p": fam, "adjusted_p": adj, "replicate_floor_raw": floor,
                   "family_floor_adjusted": len(fam) * floor,
                   "rejected": sorted(k for k, p in adj.items() if p < a5.ALPHA),
                   "at_floor": sorted(k for k, p in fam.items() if p <= floor * (1 + 1e-12))}

    # Primary readout (sealed reading rule).
    pt = rec["point"]["bayeswc/n1000"]["summary"]
    iv = main["full_Q"]["interval95"]
    p_adj = adj["full_Q"]
    if iv[1] < 0 and p_adj < a5.ALPHA:
        verdict = "sealed direction supported: hybrid rule closer to its own tightest sound bound"
    elif iv[0] > 0 and p_adj < a5.ALPHA:
        verdict = "opposite of the sealed direction: data-driven rule closer to its own tightest sound bound"
    else:
        verdict = "inconclusive"
    ivk = main["full_K"]["interval95"]
    if ivk[1] < 0 and adj["full_K"] < a5.ALPHA:
        verdict_k = "sealed direction supported against the safety-factor control"
    elif ivk[0] > 0 and adj["full_K"] < a5.ALPHA:
        verdict_k = "opposite of the sealed direction against the safety-factor control"
    else:
        verdict_k = "inconclusive"
    rec["primary"] = {"estimand": "mean over the 7 BayesWC benchmarks of |R_Q hybrid| - |R_Q data-driven|, n = 1000 soundness",
                      "point": pt["delta_Q"], "interval95_full": iv, "interval95_inner": main["inner_Q"]["interval95"],
                      "p_raw": fam["full_Q"], "holm_adjusted_p": p_adj, "at_floor": "full_Q" in rec["holm"]["at_floor"],
                      "verdict": verdict,
                      "control": {"estimand": "mean over 7 of |R_Q hybrid| - |R_K data-driven|", "point": pt["delta_K"],
                                  "interval95_full": ivk, "interval95_inner": main["inner_K"]["interval95"],
                                  "p_raw": fam["full_K"], "holm_adjusted_p": adj["full_K"],
                                  "at_floor": "full_K" in rec["holm"]["at_floor"], "verdict": verdict_k}}
    step("holm and primary readout")

    # Descriptive mixing: every Bayesian cell; F(4) block counts for the AMENDMENT-3 headline cell.
    ess = {}
    for m in ("bayeswc", "bayespc"):
        for (b, mode), x in data[m].items():
            ess[f"{b}/{mode}/{m}"] = a5.ess_record(b, x)
    rec["ess"] = ess
    b, m = HEADLINE_CELL
    blocks = {}
    for mode in a5.MODES:
        x = data[m][(b, mode)]
        _, rho, _ = a5.cell_arrays(b, x, "n1000")
        f4 = hr.sound_mask(b, x) & (rho <= 4.0)
        cnt = a5.block_counts(f4, 50)
        blocks[mode] = {"block": 50, "blocks": len(cnt), "counts": cnt, "nonempty_blocks": int(sum(c > 0 for c in cnt)),
                        "largest_block_count": int(max(cnt)), "total": int(f4.sum())}
    rec["headline_cell_F4_block_counts"] = blocks
    step("ess and block counts")

    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "amendment5.json")) as f:
        json.dump(finite(rec), f, indent=1, allow_nan=False)
    print(json.dumps(finite(rec["primary"]), indent=1))
    print("seconds", rec["seconds"])


if __name__ == "__main__":
    main()
