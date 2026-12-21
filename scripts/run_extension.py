"""Sealed runner for the extension in PROTOCOL.md.

Usage: python scripts/run_extension.py <artifact_benchmark_suite_dir> <run_name> [--reps 2000] [--seeds 1 2 3 4 5 6 7 8 9 10]
Writes results/extension/<run_name>/ and refuses to start if the seal is broken
or the run directory exists.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import extension as ex  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402

BLOCKS = {"bayeswc": 50, "bayespc": 25}
BLOCKS_ALT = {"bayeswc": 100, "bayespc": 50}
PRIMARY = "bayeswc"
MOM_PC = ("MedianOfMedians", "hybrid", "bayespc")


def strip(res):
    return {b: {k: v for k, v in r.items() if k != "row"} for b, r in res.items()}


def point(data, root, **kw):
    arms = {}
    for mode, method in ex.ARMS:
        extra = hr.DATA_DRIVEN_ONLY if (kw.get("dd_extra") and mode == "data_driven") else ()
        res = ex.lobo(data, mode, method, train_extra=extra, level_rank=kw.get("level_rank", 0),
                      by=kw.get("by", "lead"), drop_cells=kw.get("drop_cells", ()))
        for b, r in res.items():
            if r["outcome"] == "unsound":
                r["failure_multiple"] = ex.failure_multiple(b, r["row"], hr.max_training_size(root, b))
        arms[f"{mode}/{method}"] = res
    return arms


def counts(res):
    return {o: sum(r["outcome"] == o for r in res.values()) for o in ("sound", "unsound", "fallback")}


def primary_d(arms, method=PRIMARY):
    return ex.paired_differences(arms[f"hybrid/{method}"], arms[f"data_driven/{method}"])


def boot(data, seed, reps, blocks, method, **kw):
    rng = np.random.default_rng(seed)
    full, inner = [], []
    for _ in range(reps):
        d = primary_d(point_light(ex.resample_data(data, rng, blocks), method, **kw), method)
        vals = np.array([d[b] for b in sorted(d)])
        if len(vals) == 0:
            continue
        inner.append(float(vals.mean()))
        full.append(float(rng.choice(vals, size=len(vals), replace=True).mean()))
    return full, inner


def point_light(data, method, **kw):
    return {f"{mode}/{method}": ex.lobo(data, mode, method, level_rank=kw.get("level_rank", 0),
                                        drop_cells=kw.get("drop_cells", ())) for mode in hr.MODES}


def interval(v):
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 11)))
    a = ap.parse_args()
    problems = integrity.check_seal(PKG)
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "extension", a.run_name)
    os.makedirs(out, exist_ok=False)
    prog = os.path.join(out, "progress.jsonl")
    t0 = time.time()
    data = ex.load_all(a.root, hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY)
    arms = point(data, a.root)
    d = primary_d(arms)
    n_files, digest = hr.input_digest(a.root)
    rec = {"input_files": n_files, "input_sha256": digest, "protocol": "PROTOCOL.md (sealed)", "reps": a.reps, "seeds": a.seeds, "blocks": BLOCKS,
           "arms": {k: strip(v) for k, v in arms.items()}, "counts": {k: counts(v) for k, v in arms.items()},
           "primary": {"method": PRIMARY, "per_benchmark_log_ratio_diff": d,
                       "mean_log_ratio_diff": float(np.mean(list(d.values()))) if d else None,
                       "pairs": len(d)}}
    rec["primary"]["ratio"] = float(np.exp(rec["primary"]["mean_log_ratio_diff"])) if d else None
    pooled_full, pooled_inner, per_seed = [], [], {}
    for s in a.seeds:
        full, inner = boot(data, s, a.reps, BLOCKS, PRIMARY)
        per_seed[s] = {"full": interval(full), "inner": interval(inner), "kept": len(full)}
        pooled_full += full
        pooled_inner += inner
        integrity.append_progress(prog, {"seed": s, "kept": len(full), "seconds": round(time.time() - t0, 1)})
    rec["primary"]["interval95_full"] = interval(pooled_full)
    rec["primary"]["interval95_inner"] = interval(pooled_inner)
    rec["primary"]["ratio_interval95_full"] = [float(np.exp(x)) for x in rec["primary"]["interval95_full"]]
    rec["primary"]["per_seed"] = per_seed
    alt_full, _ = boot(data, a.seeds[0], a.reps, BLOCKS_ALT, PRIMARY)
    sec = {"block_length_alt": {"blocks": BLOCKS_ALT, "interval95_full": interval(alt_full)}}
    for name, kw in {"level_rank_1": {"level_rank": 1}, "dd_train_with_dd_only": {"dd_extra": True},
                     "order_by_gap_n1000": {"by": "gap"}, "drop_mom_hybrid_bayespc": {"drop_cells": (MOM_PC,)}}.items():
        arms2 = point(data, a.root, **kw)
        d2 = primary_d(arms2)
        dpc = primary_d(arms2, "bayespc")
        sec[name] = {"counts": {k: counts(v) for k, v in arms2.items()},
                     "arms": {k: strip(v) for k, v in arms2.items()},
                     "primary_mean_log_ratio_diff": float(np.mean(list(d2.values()))) if d2 else None,
                     "bayespc_pairs": len(dpc)}
        integrity.append_progress(prog, {"secondary": name, "seconds": round(time.time() - t0, 1)})
    rec["secondary"] = sec
    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(os.path.join(out, "extension.json")) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"primary": {k: v for k, v in rec["primary"].items() if k != "per_seed"},
                      "counts": rec["counts"], "seconds": rec["seconds"]}, indent=1))


if __name__ == "__main__":
    main()
