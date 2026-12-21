"""Sealed runner for AMENDMENT-2 (exploratory analyses on the released posterior samples of bounds).

Usage: python scripts/run_amendment2.py <artifact_benchmark_suite_dir> <run_name> [--reps 10000]
Writes results/amendment-2/<run_name>/amendment2.json and progress.jsonl. Refuses to start if
either seal (results/freeze.json, results/freeze-amendment-2.json) is broken or the run directory exists.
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
sys.path.insert(0, os.path.join(PKG, "validate"))
sys.path.insert(0, "../../toolkit")
import amend2 as a2  # noqa: E402
import extension as ex  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

SEED_BASE = 2026121000
SEALED_EXT = os.path.join(PKG, "results", "extension", "main", "extension.json")
PAPER_TXT = os.path.join(PKG, "private", "paper", "paper.txt")


class Seeds:
    def __init__(self):
        self.i = 0

    def next(self):
        self.i += 1
        return SEED_BASE + self.i


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}/{i}")
    else:
        yield path, x


def validator_replay(root):
    """Replays validate_hybrid.bootstrap (seeds 10001 to 10004, 4 x 1000, blocks of 50) with counters."""
    import validate_hybrid as vh
    cells, _ = vh.load_cells(root)
    block = vh.BLOCKS["bayeswc"]
    prep = {}
    for b in vh.BOTH:
        for mode in ("data_driven", "hybrid"):
            c = cells[(b, mode, "bayeswc")]["c"]
            M = c.shape[1]
            prep[(b, mode)] = (c, [np.arange(s, min(s + block, M)) for s in range(0, M, block)])
    full, pairs_hist, no_pair, dropped_outer, single_pair_kept = [], {}, 0, 0, 0
    for seed in [1, 2, 3, 4]:
        rng = np.random.default_rng(10_000 + seed)
        for _ in range(1000):
            cs = {}
            for k, (c, blocks) in prep.items():
                pick = rng.integers(0, len(blocks), len(blocks))
                cs[k] = c[:, np.concatenate([blocks[i] for i in pick])]
            u = {k: vh.critical(k[0], v, "lead") for k, v in cs.items()}
            dj = {}
            for h in vh.BOTH:
                lr = []
                for mode in ("data_driven", "hybrid"):
                    train = [u[(b, mode)] for b in vh.BOTH if b != h]
                    if any(x is None for x in train):
                        break
                    c = cs[(h, mode)]
                    o = np.argsort(c[vh.SPEC[h][1]], kind="stable")
                    r = min(int(math.ceil(max(train) * o.size)), o.size - 1)
                    lr.append(np.log(vh.predicted(h, c[:, o[r]], 1000) / vh.truth(h, 1000)))
                if len(lr) == 2:
                    dj[h] = lr[1] - lr[0]
            pairs_hist[str(len(dj))] = pairs_hist.get(str(len(dj)), 0) + 1
            if not dj:
                no_pair += 1
                continue
            pick = rng.integers(0, len(vh.BOTH), len(vh.BOTH))
            vals = [dj[vh.BOTH[i]] for i in pick if vh.BOTH[i] in dj]
            if vals:
                full.append(np.mean(vals))
                single_pair_kept += len(dj) == 1
            else:
                dropped_outer += 1
    return {"replicates": 4000, "kept": len(full), "no_pair_replicates": no_pair,
            "dropped_because_outer_draw_hit_no_reporting_benchmark": dropped_outer,
            "pairs_per_replicate": pairs_hist, "single_pair_replicates_kept": single_pair_kept,
            "interval95_full": [float(np.percentile(full, 2.5)), float(np.percentile(full, 97.5))],
            "estimand_note": "outer step draws 7 of the 7 benchmark slots and averages only those that report; "
                             "the producer draws len(pairs) values from the reporting benchmarks"}


def question_section():
    with open(os.path.join(PKG, "PROTOCOL.md")) as f:
        text = f.read()
    m = re.search(r"^## Question\n(.*?)^## ", text, flags=re.S | re.M)
    body = m.group(1).strip() if m else ""
    return {"words": len(body.split()), "text": body,
            "PROTOCOL.md_sha256": integrity.sha256_file(os.path.join(PKG, "PROTOCOL.md"))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--reps", type=int, default=10000)
    a = ap.parse_args()
    problems = integrity.check_seal(PKG) + integrity.check_seal(PKG, "results/freeze-amendment-2.json")
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "amendment-2", a.run_name)
    os.makedirs(out, exist_ok=False)
    prog = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    seeds = Seeds()

    def step(name):
        integrity.append_progress(prog, {"step": name, "seconds": round(time.time() - t0, 1)})

    data = ex.load_all(a.root, hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY)
    data_all = {(b, mode, m): hr.load_coeffs(a.root, b, mode, m) for b, mode, m in hr.cells()}
    n_files, digest = hr.input_digest(a.root)
    with open(SEALED_EXT) as f:
        sealed = json.load(f)
    rec = {"label": "AMENDMENT-2, exploratory, released-output replay", "amendment": "AMENDMENT-2.md (sealed)",
           "input_files": n_files, "input_sha256": digest, "reps": a.reps, "seed_base": SEED_BASE,
           "sealed_extension_sha256": integrity.sha256_file(SEALED_EXT)}

    # A. identity
    ident = {}
    for mode, method in ex.ARMS:
        arm = f"{mode}/{method}"
        for rank, src in ((0, sealed["arms"][arm]), (1, sealed["secondary"]["level_rank_1"]["arms"][arm])):
            chk = a2.identity_check(data, mode, method, rank)
            agree = all(chk[b]["predicted"] == src[b]["outcome"] for b in hr.BOTH_MODES)
            n_unsound = sum(chk[b]["predicted"] == "unsound" for b in hr.BOTH_MODES)
            ident[f"{arm}/level_rank_{rank}"] = {"per_benchmark": chk, "agrees_with_sealed_outcomes": agree,
                                                "unsound": n_unsound, "max_unsound_by_construction": rank + 1}
    rec["A_identity"] = ident
    rec["A_cost_order_u"] = {f"{mode}/{method}": a2.cost_order_u(data, mode, method) for mode, method in ex.ARMS}
    cost_dd = sealed["secondary"]["order_by_gap_n1000"]["arms"]
    rec["A_cost_order_single_pair"] = {b: cost_dd["hybrid/bayeswc"][b]["log_ratio"] - cost_dd["data_driven/bayeswc"][b]["log_ratio"]
                                       for b in hr.BOTH_MODES if cost_dd["data_driven/bayeswc"][b]["outcome"] != "fallback"
                                       and cost_dd["hybrid/bayeswc"][b]["outcome"] != "fallback"}
    rec["mixing"] = {f"{b}/{mode}/{m}": a2.mixing(b, data[(b, mode, m)]) for b in hr.BOTH_MODES
                     for mode in hr.MODES for m in ("bayeswc", "bayespc")}
    step("A identity, cost-order u, mixing")

    # B. per-benchmark soundness against predicted cost, no pooled mean
    per_b = {}
    for m in ("bayeswc", "bayespc"):
        for b in hr.BOTH_MODES:
            sh, sd = a2.cell_stats(b, data[(b, "hybrid", m)]), a2.cell_stats(b, data[(b, "data_driven", m)])
            entry = {"point": {"hybrid": sh, "data_driven": sd, "diff": a2.diff_stats(sh, sd)},
                     "curve": {"cost_multiples": a2.CURVE_MULTIPLES, "hybrid": a2.curve(b, data[(b, "hybrid", m)]),
                               "data_driven": a2.curve(b, data[(b, "data_driven", m)])},
                     "bootstrap": {}}
            for L in a2.BLOCKS[m]:
                entry["bootstrap"][str(L)] = a2.per_benchmark_boot(data, b, m, L, a.reps, seeds.next())
            per_b[f"{b}/{m}"] = entry
        step(f"B per-benchmark {m}")
    rec["B_per_benchmark"] = per_b

    # C. slack with fixed estimands
    arms = sealed["arms"]
    both_sound = [b for b in hr.BOTH_MODES if arms["hybrid/bayeswc"][b]["outcome"] == "sound"
                  and arms["data_driven/bayeswc"][b]["outcome"] == "sound"]
    d = sealed["primary"]["per_benchmark_log_ratio_diff"]
    qs = {(b, mode): arms[f"{mode}/bayeswc"][b]["q"] for b in hr.BOTH_MODES for mode in hr.MODES}
    rec["C_both_sound"] = {"benchmarks": both_sound, "pairs": len(both_sound),
                           "mean_D": float(np.mean([d[b] for b in both_sound])),
                           "ratio": float(math.exp(np.mean([d[b] for b in both_sound]))),
                           "fixed_q": {}}
    for L in a2.BLOCKS["bayeswc"]:
        rec["C_both_sound"]["fixed_q"][str(L)] = a2.fixed_q_boot(data, "bayeswc", qs, both_sound, L, a.reps, seeds.next())
    step("C fixed q")
    refit = {}
    for m in ("bayeswc", "bayespc"):
        for L in a2.BLOCKS[m]:
            refit[f"{m}/{L}"] = a2.refit_boot(data, m, L, a.reps, seeds.next(), both_sound)
        step(f"C refit {m}")
    rec["C_refit"] = refit

    # D. same quantile
    same = {}
    for m in ("bayeswc", "bayespc"):
        points, subsets = {}, {}
        for q in a2.SAME_Q:
            pt = a2.same_q_point(data, m, q)
            subsets[q] = [b for b in hr.BOTH_MODES if pt[b]["sound_hybrid"] and pt[b]["sound_data_driven"]]
            vals = [pt[b]["D"] for b in hr.BOTH_MODES]
            points[q] = {"point": pt, "mean_D_all7": float(np.mean(vals)), "ratio_all7": float(math.exp(np.mean(vals))),
                         "both_sound_subset": subsets[q],
                         "mean_D_both_sound": float(np.mean([pt[b]["D"] for b in subsets[q]])) if subsets[q] else None,
                         "bootstrap": {}}
        for L in a2.BLOCKS[m]:
            boot = a2.same_q_boot(data, m, a2.SAME_Q, L, a.reps, seeds.next(), subsets)
            for q in a2.SAME_Q:
                points[q]["bootstrap"][str(L)] = boot[str(q)]
        for q in a2.SAME_Q:
            same[f"{m}/{q}"] = points[q]
        step(f"D same quantile {m}")
    rec["D_same_quantile"] = same

    # E. reconciliation
    rec["E_reconcile"] = {
        "extension_leaf_fields": {run: {"all": len(dict(leaves(json.load(open(os.path.join(PKG, "results", "extension", run, "extension.json")))))),
                                        "excluding_/seconds": len(set(dict(leaves(json.load(open(os.path.join(PKG, "results", "extension", run, "extension.json"))))))
                                                                  - {"/seconds"})}
                                  for run in ("main", "rerun", "rerun2")},
        "validator_bootstrap_replay": validator_replay(a.root),
        "protocol_question_section": question_section(),
        "protocol_seal": json.load(open(os.path.join(PKG, "results", "freeze.json")))["sealed_at"],
    }
    step("E reconcile")

    # F. appendix tables
    with open(PAPER_TXT) as f:
        printed = a2.parse_tables(f.read())
    rec["F_tables"] = {"printed": {str(k): v for k, v in printed.items()}, "audit": a2.audit_tables(data_all, printed),
                       "paper_txt_sha256": integrity.sha256_file(PAPER_TXT)}
    step("F tables")

    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "amendment2.json")) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"both_sound": rec["C_both_sound"]["benchmarks"], "mean_D": rec["C_both_sound"]["mean_D"],
                      "seconds": rec["seconds"]}, indent=1))


if __name__ == "__main__":
    main()
