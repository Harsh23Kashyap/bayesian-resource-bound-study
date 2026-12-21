"""Sealed runner for AMENDMENT-6 (delete-one-benchmark influence of the AMENDMENT-5 regret contrast).

Usage: python scripts/run_amendment6.py <artifact_benchmark_suite_dir> <run_name> [--main-reps N --sens-reps N]
Writes results/amendment-6/<run_name>/amendment6.json and progress.jsonl. Refuses to start if any of the
5 seals is broken or the run directory exists; stops if an n1000 point value differs from AMENDMENT-5's.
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
import amend6 as a6  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

SEED_BASE = 2026121300
SEALS = ["results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json"]
A5_RECORD = "results/amendment-5/main/amendment5.json"


def finite(x):
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return "infinite" if math.isinf(x) else "undefined"
    return x


def check_against_a5(pt, a5rec):
    """n1000, all 7: point values must equal AMENDMENT-5's (the failure state does not arise at the point)."""
    ref = a5rec["point"]["bayeswc/n1000"]
    s = ref["summary"]
    allf = pt["folds"]["all"]
    pairs = [(allf["delta"]["Q"], s["delta_Q"]), (allf["delta"]["K"], s["delta_K"]),
             (allf["mean_L"]["hybrid/Q"], s["mean_LQ_hybrid"]), (allf["mean_L"]["data_driven/Q"], s["mean_LQ_data_driven"]),
             (allf["mean_L"]["data_driven/K"], s["mean_LK_data_driven"])]
    for b in a5.BENCHES:
        for mode in a5.MODES:
            r = ref["per_benchmark"][b][mode]
            mine = allf["per_benchmark"][b][mode]
            pairs += [(mine["m"], r["m"]), (mine["q"], r["q"]), (mine["s_Q"], r["s_Q"]), (mine["s_K"], r["s_K"]),
                      (mine["R_K"], r["R_K"])]
    bad = [(a, b) for a, b in pairs if a is None or abs(a - b) > 1e-12 * max(1.0, abs(b))]
    return len(pairs), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--main-reps", type=int, default=a6.MAIN_REPS)
    ap.add_argument("--sens-reps", type=int, default=a6.SENS_REPS)
    a = ap.parse_args()
    problems = [p for s in SEALS for p in integrity.check_seal(PKG, s)]
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "amendment-6", a.run_name)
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
    rec = {"label": "AMENDMENT-6, exploratory post-outcome diagnostic, released-output replay",
           "amendment": "AMENDMENT-6.md (sealed)", "input_files": n_files, "input_sha256": digest,
           "seed_base": SEED_BASE, "main_reps": a.main_reps, "sens_reps": a.sens_reps, "blocks": a6.BLOCKS,
           "benchmarks": a6.BENCHES, "method": "bayeswc"}
    data = {(b, mode): hr.load_coeffs(a.root, b, mode, "bayeswc") for b in a6.BENCHES for mode in a6.MODES}
    for (b, mode), x in data.items():
        _, rho, _ = a5.cell_arrays(b, x, "n1000")
        if not np.all(rho > 0):
            sys.exit(f"non-positive bound at n = 1000 in {b}/{mode}: log regret undefined")
    step("loaded")

    rec["point"] = {v: a6.point(data, v) for v in a6.VERSIONS}
    with open(os.path.join(PKG, A5_RECORD)) as f:
        a5rec = json.load(f)
    n_checked, bad = check_against_a5(rec["point"]["n1000"], a5rec)
    if bad:
        sys.exit(f"n1000 point values differ from AMENDMENT-5: {bad[:5]}")
    rec["check_against_amendment5"] = {"values_compared": n_checked, "differences": 0, "record": A5_RECORD}
    old = a5rec["point"]["bayeswc/lead"]["per_benchmark"]
    rec["lead_m_change"] = {f"{b}/{mode}": {"amendment5_m_rank_k": old[b][mode]["m"],
                                            "amendment6_m_min_sound": rec["point"]["lead"]["cells"][f"{b}/{mode}"]["m"]}
                            for b in a6.BENCHES for mode in a6.MODES}
    step("point values", values_checked_against_amendment5=n_checked)

    rec["small_sample_tests"] = {}
    for v in a6.VERSIONS:
        diffs = rec["point"][v]["folds"]["all"]["per_benchmark_diff"]
        for k in (["Q", "K", "KK"] if v == "n1000" else ["Q"]):
            vals = [diffs[k][b] for b in a6.BENCHES]
            rec["small_sample_tests"][f"{v}/delta_{k}"] = a6.small_sample(vals)
    step("small-sample tests")

    boots = {}
    boots["n1000/50"] = a6.summarise_boot(a6.boot(data, "n1000", a6.BLOCKS[0], a.main_reps, next_seed()))
    step("main bootstrap", replicates=a.main_reps)
    for L in a6.BLOCKS[1:]:
        boots[f"n1000/{L}"] = a6.summarise_boot(a6.boot(data, "n1000", L, a.sens_reps, next_seed()))
        step(f"block sensitivity {L}", replicates=a.sens_reps)
    boots["lead/50"] = a6.summarise_boot(a6.boot(data, "lead", a6.BLOCKS[0], a.sens_reps, next_seed()))
    step("lead-coefficient sensitivity", replicates=a.sens_reps)
    rec["bootstrap"] = boots

    # Influence table: one row per evaluation set, point and draws-only interval of each contrast.
    table = []
    for name, S in a6.configs():
        p = rec["point"]["n1000"]["folds"][name]
        bm = boots["n1000/50"][name]
        bl = boots["lead/50"][name]
        pl = rec["point"]["lead"]["folds"][name]
        table.append({"set": name, "benchmarks": len(S),
                      "delta_Q": p["delta"]["Q"], "delta_Q_inner95": bm["delta_Q"]["inner_draws_only"]["interval95"],
                      "delta_Q_full95_sensitivity": bm["delta_Q"]["full_benchmarks_resampled"]["interval95"],
                      "undefined_replicates": bm["delta_Q"]["inner_draws_only"]["undefined"],
                      "delta_K": p["delta"]["K"], "delta_K_inner95": bm["delta_K"]["inner_draws_only"]["interval95"],
                      "delta_KK": p["delta"]["KK"], "delta_KK_inner95": bm["delta_KK"]["inner_draws_only"]["interval95"],
                      "mean_L": p["mean_L"], "safe_of_n": p["safe_of_n"],
                      "mean_slack": {k: v["mean"] for k, v in p["slack"].items()},
                      "lead_delta_Q": pl["delta"]["Q"],
                      "lead_delta_Q_inner95": bl["delta_Q"]["inner_draws_only"]["interval95"]})
    rec["influence_table"] = table
    step("influence table")

    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "amendment6.json")) as f:
        json.dump(finite(rec), f, indent=1, allow_nan=False)
    for row in table:
        print(json.dumps(finite({k: row[k] for k in ("set", "delta_Q", "delta_Q_inner95", "undefined_replicates",
                                                     "delta_K", "delta_KK", "safe_of_n", "lead_delta_Q")})))
    print("seconds", rec["seconds"])


if __name__ == "__main__":
    main()
