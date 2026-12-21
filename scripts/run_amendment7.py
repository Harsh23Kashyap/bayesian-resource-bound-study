"""Sealed runner for AMENDMENT-7 (chain layout and draw retention of the released BayesWC draws).

Usage: python scripts/run_amendment7.py <artifact_benchmark_suite_dir> <run_name> [--main-reps N --sens-reps N]
Writes results/amendment-7/<run_name>/amendment7.json and progress.jsonl. Refuses to start if any of the
6 seals is broken or the run directory exists; stops if a point Table 1 count differs from AMENDMENT-3's.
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
import amend7 as a7  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

SEED_BASE = 2026121400
SEALS = ["results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json"]
A3_RECORD = "results/amendment-3/main/amendment3.json"
A6_RECORD = "results/amendment-6/main/amendment6.json"


def finite(x):
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        x = x.item()
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return "infinite" if math.isinf(x) else "undefined"
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--main-reps", type=int, default=a7.MAIN_REPS)
    ap.add_argument("--sens-reps", type=int, default=a7.SENS_REPS)
    a = ap.parse_args()
    problems = [p for s in SEALS for p in integrity.check_seal(PKG, s)]
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "amendment-7", a.run_name)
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
    rec = {"label": "AMENDMENT-7, exploratory post-outcome diagnostic, released-output replay",
           "amendment": "AMENDMENT-7.md (sealed)", "input_files": n_files, "input_sha256": digest,
           "seed_base": SEED_BASE, "main_reps": a.main_reps, "sens_reps": a.sens_reps,
           "block_main_iterations": a7.BLOCK_MAIN, "block_sensitivity_iterations": a7.BLOCK_SENS}
    data = {(b, m): hr.load_coeffs(a.root, b, m, "bayeswc") for b, m in a7.bw_cells()}
    for (b, m), x in data.items():
        if hr.SPECS[b]["truth"] is not None:
            _, rho, _ = a5.cell_arrays(b, x, "n1000")
            if not np.all(rho > 0):
                sys.exit(f"non-positive bound at n = 1000 in {b}/{m}")
    # Descriptive draw counts for BayesPC (no chain analysis).
    rec["bayespc_counts"] = {}
    for b in a7.ALL_BENCHES:
        for m in a7.MODES:
            if m == "hybrid" and b in hr.DATA_DRIVEN_ONLY:
                continue
            with open(os.path.join(hr.cell_dir(a.root, b, m, "bayespc"), "config.json")) as f:
                cfg = json.load(f)
            rec["bayespc_counts"][f"{b}/{m}"] = {"stored": int(len(hr.load_coeffs(a.root, b, m, "bayespc"))),
                                                 "configured_hmc_num_samples": cfg["hmc_params"]["num_samples"]}
    step("loaded", cells=len(data))

    # A. Layout check, Concat hybrid rule.
    base = {}
    for (b, m), x in data.items():
        r, _ = a7.cell_record(b, m, x, "end")
        base[(b, m)] = r
    acf_c = base[("Concat", "hybrid")]["acf_rank_lead_stored_order"]
    lag3_max = all(acf_c[2] > acf_c[k - 1] for k in (1, 2, 4, 5, 6))
    concat_main = "three" if lag3_max else "end"
    concat_alt = "end" if concat_main == "three" else "three"
    full = [(b, m) for (b, m), x in data.items() if len(x) == a7.CONFIGURED]
    lag4 = [f"{b}/{m}" for (b, m) in full
            if base[(b, m)]["acf_rank_lead_stored_order"] is not None
            and all(base[(b, m)]["acf_rank_lead_stored_order"][3] > base[(b, m)]["acf_rank_lead_stored_order"][k - 1]
                    for k in (1, 2, 3, 5, 6))]
    rec["A_layout_check"] = {
        "acf_rank_lead": {f"{b}/{m}": base[(b, m)]["acf_rank_lead_stored_order"] for (b, m) in data},
        "acf_rank_log_rho": {f"{b}/{m}": base[(b, m)].get("acf_rank_log_rho_stored_order") for (b, m) in data},
        "cells_with_1600_draws": len(full), "cells_1600_where_lag4_is_largest_of_lags_1_to_6": lag4,
        "concat_hybrid_lag3_largest_of_1_2_4_5_6": bool(lag3_max), "concat_hybrid_main_layout": concat_main}
    step("layout check", concat_hybrid_layout=concat_main, lag4_cells=len(lag4))

    # B. Per-cell records with the main layout.
    kinds = {k: ("end" if k != ("Concat", "hybrid") else concat_main) for k in data}
    cellrec, groups = {}, {}
    for k, x in data.items():
        r, g = a7.cell_record(k[0], k[1], x, kinds[k])
        cellrec[f"{k[0]}/{k[1]}"] = r
        groups[k] = g
    r_alt, g_alt = a7.cell_record("Concat", "hybrid", data[("Concat", "hybrid")], concat_alt)
    rec["B_cells"] = cellrec
    rec["B_concat_hybrid_other_layout"] = r_alt
    with open(os.path.join(PKG, A3_RECORD)) as f:
        a3rec = json.load(f)
    bad = []
    for b in hr.BOTH_MODES:
        pt = a3rec["cells"][f"{b}/bayeswc"]["point"]
        for v, a3v in a7.A3_VERSION.items():
            for m in a7.MODES:
                c = cellrec[f"{b}/{m}"]["indicators"]
                if c[f"S/{v}"]["count"] != pt[a3v]["counts"][m]["S"] or c[f"F4/{v}"]["count"] != pt[a3v]["counts"][m]["F/4.0"]:
                    bad.append((b, m, v))
    if bad:
        sys.exit(f"point counts differ from AMENDMENT-3: {bad}")
    rec["B_check_against_amendment3"] = {"cells": 14, "versions": 2, "counts_compared": 56, "differences": 0}
    rec["B_cstar_subsets"] = {b: a7.cstar_subsets(b, data[(b, "hybrid")], data[(b, "data_driven")],
                                                  groups[(b, "hybrid")], groups[(b, "data_driven")])
                              for b in hr.BOTH_MODES}
    summ = {}
    for var in ("lead_coef", "log_rho"):
        vals = [(k, r["rhat"].get(var)) for k, r in cellrec.items() if r["rhat"].get(var) is not None]
        kq = max(vals, key=lambda t: t[1])
        summ[f"max_rhat/{var}"] = {"cell": kq[0], "value": kq[1], "cells_over_1.01": [k for k, v in vals if v > 1.01]}
    for var in ("S/lead", "S/n1000", "F4/lead", "F4/n1000"):
        vals = [(k, r["indicators"][var]["rhat_split"]) for k, r in cellrec.items()
                if var in r["indicators"] and r["indicators"][var]["rhat_split"] is not None]
        kq = max(vals, key=lambda t: t[1])
        summ[f"max_rhat/{var}"] = {"cell": kq[0], "value": kq[1], "cells_defined": len(vals),
                                   "cells_over_1.01": [k for k, v in vals if v > 1.01]}
    rec["B_summary"] = summ
    step("per-cell records")

    # C. Chain-stratified bootstrap.
    pos = {k: a7.chain_positions(*a7.layout(len(x), kinds[k])) for k, x in data.items()}
    pos_alt = dict(pos)
    pos_alt[("Concat", "hybrid")] = a7.chain_positions(*a7.layout(len(data[("Concat", "hybrid")]), concat_alt))
    c1 = {}
    for L, reps in [(a7.BLOCK_MAIN, a.main_reps)] + [(L, a.sens_reps) for L in a7.BLOCK_SENS]:
        c1[str(L)] = {b: a7.boot_c1(b, data[(b, "hybrid")], data[(b, "data_driven")], pos[(b, "hybrid")],
                                    pos[(b, "data_driven")], L, reps, next_seed()) for b in hr.BOTH_MODES}
        step(f"C1 block {L}", replicates=reps)
    c1["concat_other_layout_12"] = a7.boot_c1("Concat", data[("Concat", "hybrid")], data[("Concat", "data_driven")],
                                              pos_alt[("Concat", "hybrid")], pos[("Concat", "data_driven")],
                                              a7.BLOCK_MAIN, a.sens_reps, next_seed())
    step("C1 Concat other layout", replicates=a.sens_reps)
    d2 = {k: data[k] for k in data if k[0] in hr.BOTH_MODES}
    c2 = {}
    c2["n1000/12"] = a7.boot_c2(d2, "n1000", pos, a7.BLOCK_MAIN, a.main_reps, next_seed())
    step("C2 n1000 block 12", replicates=a.main_reps)
    c2["lead/12"] = a7.boot_c2(d2, "lead", pos, a7.BLOCK_MAIN, a.main_reps, next_seed())
    step("C2 lead block 12", replicates=a.main_reps)
    for L in a7.BLOCK_SENS:
        c2[f"n1000/{L}"] = a7.boot_c2(d2, "n1000", pos, L, a.sens_reps, next_seed())
        step(f"C2 n1000 block {L}", replicates=a.sens_reps)
    c2["n1000/12/concat_other_layout"] = a7.boot_c2(d2, "n1000", pos_alt, a7.BLOCK_MAIN, a.sens_reps, next_seed())
    step("C2 n1000 Concat other layout", replicates=a.sens_reps)
    rec["C1_bootstrap"] = c1
    rec["C2_bootstrap"] = c2

    # Survival against the earlier intervals.
    with open(os.path.join(PKG, A6_RECORD)) as f:
        a6rec = json.load(f)
    surv = {"C1": {}, "C2": {}}
    for L in [str(a7.BLOCK_MAIN)] + [str(x) for x in a7.BLOCK_SENS]:
        rows = {}
        for b in hr.BOTH_MODES:
            for v, a3v in a7.A3_VERSION.items():
                old = a3rec["cells"][f"{b}/bayeswc"]["bootstrap"]["50"][a3v]
                new = c1[L][b][v]
                rows[f"{b}/{v}"] = {
                    "diff_S": a7.survive_contrast(new["diff_S"], old["diff"]["S"]),
                    "diff_F4": a7.survive_contrast(new["diff_F4"], old["diff"]["F/4.0"]),
                    "cstar": a7.survive_cstar(new["cstar"], old["cstar"]),
                    "width_ratio_shares": {
                        "hybrid_S": a7.width_ratio(new["hybrid_S"], old["hybrid"]["S"]),
                        "data_driven_S": a7.width_ratio(new["data_driven_S"], old["data_driven"]["S"]),
                        "hybrid_F4": a7.width_ratio(new["hybrid_F4"], old["hybrid"]["F/4.0"]),
                        "data_driven_F4": a7.width_ratio(new["data_driven_F4"], old["data_driven"]["F/4.0"])}}
        surv["C1"][L] = rows
    for key, oldkey in [("n1000/12", "n1000/50"), ("lead/12", "lead/50"), ("n1000/6", "n1000/50"),
                        ("n1000/25", "n1000/50"), ("n1000/12/concat_other_layout", "n1000/50")]:
        rows = {}
        for name, _ in a6.configs():
            for k in a6.CONTRASTS:
                old = a6rec["bootstrap"][oldkey][name][f"delta_{k}"]["inner_draws_only"]
                new = c2[key][name][f"delta_{k}"]
                r = a7.survive_contrast(new["interval95"], old["interval95"])
                r["undefined_earlier"] = old["undefined"]
                r["undefined_chain_aware"] = new["undefined"]
                r["replicates_chain_aware"] = new["defined"] + new["undefined"]
                rows[f"{name}/delta_{k}"] = r
        surv["C2"][key] = rows

    def count(rows_list):
        tot = sum(len(r) for r in rows_list)
        ok = sum(1 for r in rows_list for x in r.values() if x["survives"])
        return ok, tot

    main_c1 = [{f"{k}/{q}": v[q] for q in ("diff_S", "diff_F4", "cstar")} for k, v in surv["C1"]["12"].items()]
    ok1, tot1 = count(main_c1)
    ok2, tot2 = count([surv["C2"]["n1000/12"], surv["C2"]["lead/12"]])
    failed = [k for r in main_c1 for k, x in r.items() if not x["survives"]]
    failed += [f"{key}/{k}" for key in ("n1000/12", "lead/12") for k, x in surv["C2"][key].items() if not x["survives"]]
    rec["survival"] = surv
    rec["primary"] = {"block_iterations": a7.BLOCK_MAIN, "C1_survive": ok1, "C1_compared": tot1,
                      "C2_survive": ok2, "C2_compared": tot2, "survive": ok1 + ok2, "compared": tot1 + tot2,
                      "not_surviving": failed, "rhat_summary": summ}
    step("survival", survive=ok1 + ok2, compared=tot1 + tot2)
    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "amendment7.json")) as f:
        json.dump(finite(rec), f, indent=1, allow_nan=False)
    print(json.dumps(finite(rec["primary"]), indent=1))
    print("concat hybrid layout", concat_main, "lag4 cells", len(lag4), "of", len(full))
    print("seconds", rec["seconds"])


if __name__ == "__main__":
    main()
