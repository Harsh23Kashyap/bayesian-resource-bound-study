"""Sealed runner for AMENDMENT-3 (Table 1 under a tightness budget, released posterior samples of bounds).

Usage: python scripts/run_amendment3.py <artifact_benchmark_suite_dir> <run_name> [--main-reps N --sens-reps N]
Writes results/amendment-3/<run_name>/amendment3.json and progress.jsonl. Refuses to start if any of the
3 seals is broken or the run directory exists.
"""
import argparse
import json
import math
import os
import re
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import amend3 as a3  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

SEED_BASE = 2026121100
SEALS = ["results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json"]
SEALED_EXT = os.path.join(PKG, "results", "extension", "main", "extension.json")
A2_JSON = os.path.join(PKG, "results", "amendment-2", "main", "amendment2.json")
HEADLINE = ("QuickSort/bayeswc", "asymptotic", "F/4.0")


def finite(x):
    """JSON-safe copy: an infinite float becomes the string "infinite"."""
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    if isinstance(x, float) and math.isinf(x):
        return "infinite"
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--main-reps", type=int, default=a3.MAIN_REPS)
    ap.add_argument("--sens-reps", type=int, default=a3.SENS_REPS)
    a = ap.parse_args()
    problems = [p for s in SEALS for p in integrity.check_seal(PKG, s)]
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "amendment-3", a.run_name)
    os.makedirs(out, exist_ok=False)
    prog = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    seed = [SEED_BASE]

    def next_seed():
        seed[0] += 1
        return seed[0]

    def step(name):
        integrity.append_progress(prog, {"step": name, "seconds": round(time.time() - t0, 1)})

    n_files, digest = hr.input_digest(a.root)
    rec = {"label": "AMENDMENT-3, exploratory, released-output replay", "amendment": "AMENDMENT-3.md (sealed)",
           "input_files": n_files, "input_sha256": digest, "seed_base": SEED_BASE,
           "main_reps": a.main_reps, "sens_reps": a.sens_reps, "budgets": a3.BUDGETS, "versions": a3.VERSIONS,
           "stats": a3.STATS, "blocks": a3.BLOCKS}

    cells = {}
    for m in a3.METHODS:
        for b in hr.BOTH_MODES:
            xh, xd = hr.load_coeffs(a.root, b, "hybrid", m), hr.load_coeffs(a.root, b, "data_driven", m)
            point, vh, vd = a3.cell_point(b, xh, xd)
            boots = {}
            for k, L in enumerate(a3.BLOCKS[m]):
                boots[str(L)] = a3.cell_boot(vh, vd, L, a.main_reps if k == 0 else a.sens_reps, next_seed())
            cells[f"{b}/{m}"] = {"point": point, "bootstrap": boots, "main_block": a3.BLOCKS[m][0]}
            step(f"cell {b}/{m}")
    rec["cells"] = cells

    # Multiplicity at main blocks.
    def main_boot(key, v):
        c = cells[key]
        return c["bootstrap"][str(c["main_block"])][v]

    fam_all = {}
    holm = {}
    for v in a3.VERSIONS:
        fam = {f"{key}|{s}": main_boot(key, v)["p"][s] for key in cells for s in a3.STATS}
        fam_all.update({f"{v}|{k}": p for k, p in fam.items()})
        adj = a3.holm(fam)
        holm[v] = {"tests": len(fam), "adjusted_p": adj,
                   "rejected": sorted(k for k, p in adj.items() if p < a3.ALPHA),
                   "material": sorted(k for k, p in adj.items() if p < a3.ALPHA
                                      and abs(cells[k.split("|")[0]]["point"][v]["diff"][k.split("|")[1]]) >= a3.EFFECT_FLOOR)}
    adj_all = a3.holm(fam_all)
    holm["all_versions"] = {"tests": len(fam_all), "adjusted_p": adj_all,
                            "rejected": sorted(k for k, p in adj_all.items() if p < a3.ALPHA)}
    rec["holm"] = holm

    # Block-length sensitivity of the 95% interval sign.
    def sign(iv):
        return 1 if iv[0] > 0 else (-1 if iv[1] < 0 else 0)

    sens = {"differences": 0, "changed": []}
    for key, c in cells.items():
        for v in a3.VERSIONS:
            for s in a3.STATS:
                signs = {L: sign(c["bootstrap"][L][v]["diff"][s]) for L in c["bootstrap"]}
                sens["differences"] += 1
                if len(set(signs.values())) > 1:
                    sens["changed"].append({"cell": key, "version": v, "stat": s, "signs": signs})
    rec["block_sensitivity"] = sens
    step("holm and block sensitivity")

    # Headline readout.
    key, v, s = HEADLINE
    hb = main_boot(key, v)
    hp = cells[key]["point"][v]
    readout = {"cell": key, "version": v, "stat": s,
               "hybrid": hp["hybrid"][s], "data_driven": hp["data_driven"][s], "diff": hp["diff"][s],
               "counts": {"hybrid": hp["counts"]["hybrid"][s], "data_driven": hp["counts"]["data_driven"][s]},
               "draws": hp["draws"], "sound_share": {"hybrid": hp["hybrid"]["S"], "data_driven": hp["data_driven"]["S"]},
               "diff_interval95": hb["diff"][s], "ratio": hp["ratio"][s], "ratio_interval95": hb["ratio"][s],
               "p": hb["p"][s], "holm_adjusted_p": holm[v]["adjusted_p"][f"{key}|{s}"],
               "holm_adjusted_p_all_versions": holm["all_versions"]["adjusted_p"][f"{v}|{key}|{s}"],
               "cstar": hp["cstar"], "cstar_interval95": hb["cstar"]}
    readout["established"] = bool(hb["diff"][s][1] < 0 and readout["holm_adjusted_p"] < a3.ALPHA)
    fin = main_boot(key, "n1000")
    fp = cells[key]["point"]["n1000"]
    readout["n1000"] = {"hybrid": fp["hybrid"][s], "data_driven": fp["data_driven"][s], "diff": fp["diff"][s],
                        "counts": {"hybrid": fp["counts"]["hybrid"][s], "data_driven": fp["counts"]["data_driven"][s]},
                        "sound_share": {"hybrid": fp["hybrid"]["S"], "data_driven": fp["data_driven"]["S"]},
                        "diff_interval95": fin["diff"][s], "ratio_interval95": fin["ratio"][s],
                        "holm_adjusted_p": holm["n1000"]["adjusted_p"][f"{key}|{s}"]}
    behind = {}
    for v2 in a3.VERSIONS:
        behind[v2] = sorted({k.split("|")[0] for k in holm[v2]["rejected"]
                             if k.split("|")[1] != "S" and cells[k.split("|")[0]]["point"][v2]["diff"][k.split("|")[1]] < 0})
    readout["cells_with_a_holm_significant_negative_F_difference"] = behind
    rec["headline"] = readout

    # Compact Table 1 under a tightness budget.
    rec["table"] = [{"cell": key, "version": v2, "hybrid": c["point"][v2]["hybrid"], "data_driven": c["point"][v2]["data_driven"],
                     "cstar": c["point"][v2]["cstar"]} for key, c in cells.items() for v2 in a3.VERSIONS]
    step("headline and table")

    # G. Sealed rule from printed Table 1.
    with open(os.path.join(PKG, "src", "reported_values.json")) as f:
        printed = {(r["benchmark"], r["mode"], r["method"]): r["percent_sound"] for r in json.load(f)["table1"]}
    with open(SEALED_EXT) as f:
        sealed = json.load(f)
    g = {}
    for mode, m in [(mo, me) for me in a3.METHODS for mo in hr.MODES]:
        arm = f"{mode}/{m}"
        for rank, src in ((0, sealed["arms"][arm]), (1, sealed["secondary"]["level_rank_1"]["arms"][arm])):
            r = a3.printed_rule(printed, src, mode, m, rank)
            diffs = [x["abs_q_difference"] for x in r.values() if x["abs_q_difference"] is not None]
            g[f"{arm}/level_rank_{rank}"] = {"per_benchmark": r, "agree": sum(x["agree"] for x in r.values()),
                                             "of": len(r), "tied": sum(x["outcome_printed"] == "tied" for x in r.values()),
                                             "max_abs_q_difference": max(diffs) if diffs else None}
    rec["G_printed_table1_rule"] = {"arms": g,
                                   "agree_total": {str(k): sum(x["agree"] for n, x in g.items() if n.endswith(f"_{k}")) for k in (0, 1)},
                                   "records_per_level_rank": 28}
    step("G printed Table 1 rule")

    # H. Records for narrowed claims.
    with open(os.path.join(PKG, "results", "reproduction", "main", "reproduction.json")) as f:
        repro = json.load(f)["table1"]
    c1 = {}
    for b in ("Round", "EvenSplitOddTail"):
        path = os.path.join(a.root, b, "utility", "report_posterior_distribution.py")
        with open(path) as f:
            m = re.search(r"coeff_tc_one\s*<\s*([0-9.]+)", f.read())
        c1[b] = {"coefficient_checked": "linear (tc_one)", "threshold_used": hr.SPECS[b]["thr"],
                 "authors_find_invalid_input_coeffs_constant": float(m.group(1)) if m else None,
                 "authors_file": f"benchmark_suite/{b}/utility/report_posterior_distribution.py",
                 "cells": [x for x in repro if x["benchmark"] == b]}
    with open(A2_JSON) as f:
        a2 = json.load(f)
    rr = {}
    for name in ("rerun.json", "rerun-2.json"):
        p = os.path.join(PKG, "results", name)
        if os.path.exists(p):
            with open(p) as f:
                r = json.load(f)
            rr[name] = {"compared_entries": len(r.get("compared", [])), "excluded_fields": r.get("excluded_fields"),
                        "matched": r.get("matched")}
    qs_dd = hr.load_coeffs(a.root, "QuickSelect", "data_driven", "bayeswc")
    layout = {}
    for m in a3.METHODS:
        for b in hr.BOTH_MODES:
            for mode in hr.MODES:
                with open(os.path.join(hr.cell_dir(a.root, b, mode, m), "config.json")) as f:
                    cfg = json.load(f)
                st = cfg.get("stan_params", {})
                n = len(hr.load_coeffs(a.root, b, mode, m))
                planned = st["num_chains"] * st["num_stan_samples"] if st else None
                layout[f"{b}/{mode}/{m}"] = {
                    "draws": n, "configured_chains": st.get("num_chains"), "configured_samples": st.get("num_stan_samples"),
                    "configured_total": planned,
                    "blocks_can_align_with_chains": None if planned is None else bool(
                        n == planned and all(st["num_stan_samples"] % L == 0 for L in a3.BLOCKS[m]))}
    rec["H_records"] = {
        "C1_round_evenoddtail": c1,
        "C18_rerun_fields": {"amendment2_E_leaf_fields": a2["E_reconcile"]["extension_leaf_fields"], "rerun_records": rr},
        "C28_quickselect": {"data_driven_bayeswc_sound_draws": int(hr.sound_mask("QuickSelect", qs_dd).sum()),
                            "draws": len(qs_dd),
                            "amendment2_replicates_with_no_sound_draw": a2["B_per_benchmark"]["QuickSelect/bayeswc"]["bootstrap"]["50"]["replicates_with_no_sound_draw"],
                            "amendment2_handling": "a replicate with no sound draw has no median; src/amend2.py interval() drops None, so the percentile uses the other replicates"},
        "chain_layout": layout}
    step("H records")

    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "amendment3.json")) as f:
        json.dump(finite(rec), f, indent=1, allow_nan=False)
    print(json.dumps(finite({k: readout[k] for k in ("hybrid", "data_driven", "diff", "diff_interval95", "holm_adjusted_p", "established")}),
                     indent=1))
    print("seconds", rec["seconds"])


if __name__ == "__main__":
    main()
