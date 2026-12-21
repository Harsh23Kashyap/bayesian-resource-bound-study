"""Discriminating-power check on the development slice (QuickSort, 4 Bayesian cells).

Usage: python scripts/dev_power.py <artifact_benchmark_suite_dir> <out_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import hybrid_rescore as hr  # noqa: E402
import qrule  # noqa: E402

BENCH = "QuickSort"
BLOCK = {"bayeswc": 50, "bayespc": 20}
Q_GRID = [0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.9, 0.95, 0.99, 0.998, 1.0]
REPS = 2000


def acf(x, lag):
    x = x - x.mean()
    return float(np.dot(x[:-lag], x[lag:]) / np.dot(x, x)) if np.dot(x, x) > 0 else float("nan")


def log_ratio_at(coeffs, q, lead):
    s = qrule.sort_by_lead(coeffs, lead)
    row = s[qrule.rank_at(q, len(s))]
    return float(np.log1p(hr.relative_gap(BENCH, row[None, :], 1000)[0]))


def main(root, out_dir):
    os.makedirs(out_dir, exist_ok=False)
    lead = hr.SPECS[BENCH]["lead"]
    rng = np.random.default_rng(20261209)
    out = {"benchmark": BENCH, "reps": REPS, "cells": {}}
    for mode in hr.MODES:
        for method in ("bayeswc", "bayespc"):
            c = hr.load_coeffs(root, BENCH, mode, method)
            sound = hr.sound_mask(BENCH, c)
            lc = c[:, lead]
            boot_u, boot_lr = [], {q: [] for q in Q_GRID}
            for _ in range(REPS):
                idx = qrule.block_resample(len(c), BLOCK[method], rng)
                u = qrule.critical_quantile(sound[idx])
                boot_u.append(np.nan if u is None else u)
                for q in Q_GRID:
                    boot_lr[q].append(log_ratio_at(c[idx], q, lead))
            out["cells"][f"{mode}/{method}"] = {
                "draws": len(c), "distinct_lead_values": int(len(np.unique(lc))),
                "critical_quantile": qrule.critical_quantile(sound),
                "acf_lead": {lag: acf(lc, lag) for lag in (1, 10, 50) if lag < len(lc)},
                "boot_critical_quantile_sd": float(np.nanstd(boot_u)),
                "boot_no_sound_draw_share": float(np.mean(np.isnan(boot_u))),
                "log_pred_over_true_n1000": {q: log_ratio_at(c, q, lead) for q in Q_GRID},
                "boot_log_ratio_sd": {q: float(np.std(v)) for q, v in boot_lr.items()},
            }
    with open(os.path.join(out_dir, "dev-power.json"), "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
