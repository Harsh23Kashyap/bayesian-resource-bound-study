"""POST HOC diagnostic, not in PROTOCOL.md: how many benchmark pairs enter each bootstrap replicate.

Replays the sealed primary bootstrap (scripts/run_extension.py boot) for the given seeds with the
same random stream and records, per replicate, the number of held-out benchmarks where both
BayesWC modes report a bound. Also reports the percentile interval over replicates with at least
4 pairs (the protocol's minimum for a decision). Does not change any sealed result.

Usage: python scripts/posthoc_pair_counts.py <artifact_benchmark_suite_dir> <run_name> [--seeds 1 ...]
"""
import argparse
import collections
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, "../../toolkit")
import extension as ex  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
import run_extension as rx  # noqa: E402
from prt import integrity  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 11)))
    a = ap.parse_args()
    out = os.path.join(PKG, "results", "posthoc", a.run_name)
    os.makedirs(out, exist_ok=False)
    data = ex.load_all(a.root, hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY)
    npairs, full_all, full_ge4, single = [], [], [], collections.Counter()
    for s in a.seeds:
        rng = np.random.default_rng(s)
        for _ in range(a.reps):
            d = rx.primary_d(rx.point_light(ex.resample_data(data, rng, rx.BLOCKS), rx.PRIMARY), rx.PRIMARY)
            vals = np.array([d[b] for b in sorted(d)])
            if len(vals) == 0:
                npairs.append(0)
                continue
            m = float(rng.choice(vals, size=len(vals), replace=True).mean())
            npairs.append(len(vals))
            full_all.append(m)
            if len(vals) >= 4:
                full_ge4.append(m)
            if len(vals) == 1:
                single[sorted(d)[0]] += 1
    rec = {"label": "POST HOC diagnostic, not a protocol analysis", "seeds": a.seeds, "reps": a.reps,
           "replicates": len(npairs),
           "pairs_per_replicate": {str(k): v for k, v in sorted(collections.Counter(npairs).items())},
           "single_pair_benchmark": dict(single),
           "interval95_full_replay": rx.interval(full_all),
           "interval95_full_replicates_with_ge4_pairs": rx.interval(full_ge4),
           "replicates_with_ge4_pairs": len(full_ge4)}
    with integrity.open_new(os.path.join(out, "pair-counts.json")) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
