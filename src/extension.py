"""Leave-one-benchmark-out quantile rule on released Hybrid AARA posteriors.

For each arm (mode x Bayesian method) and each held-out benchmark among the 7 that
have both modes, the rule picks q from the other 6 benchmarks (qrule.choose_q) and
reports the held-out draw at rank ceil(q * M) by leading coefficient. Outcomes:
sound, unsound or fallback; log(predicted / true) at n = 1000; and, for unsound
reports, the first input size at which the bound drops below the true cost,
divided by the largest training input size.
"""
import numpy as np

import hybrid_rescore as hr
import qrule

ARMS = [(mode, method) for method in ("bayeswc", "bayespc") for mode in hr.MODES]
EVAL_N = 1000


def load_all(root, benches=hr.BOTH_MODES):
    data = {}
    for b in benches:
        for mode, method in ARMS:
            if mode == "hybrid" and b not in hr.BOTH_MODES:
                continue
            data[(b, mode, method)] = hr.load_coeffs(root, b, mode, method)
    return data


def order_key(bench, coeffs, by):
    if by == "lead":
        return coeffs[:, hr.SPECS[bench]["lead"]]
    return hr.relative_gap(bench, coeffs, EVAL_N)


def summarise_cell(bench, coeffs, by="lead"):
    """Sorted draws plus the critical quantile under the chosen ordering."""
    s = coeffs[np.argsort(order_key(bench, coeffs, by), kind="stable")]
    return s, qrule.critical_quantile(hr.sound_mask(bench, s)) if by == "lead" else _crit_any(bench, s)


def _crit_any(bench, s):
    # Under a non-lead ordering soundness need not be monotone in rank: the
    # critical quantile is the smallest rank from which every draw is sound.
    sound = hr.sound_mask(bench, s)
    if not sound[-1]:
        return None
    bad = np.nonzero(~sound)[0]
    k = 0 if len(bad) == 0 else int(bad[-1]) + 1
    return k / len(s)


def lobo(data, mode, method, held_out_set=hr.BOTH_MODES, train_extra=(), level_rank=0, by="lead",
         drop_cells=()):
    """Run the rule for one arm. Returns {benchmark: record}."""
    summ = {}
    for b in list(held_out_set) + list(train_extra):
        key = (b, mode, method)
        if key in data and key not in drop_cells:
            summ[b] = summarise_cell(b, data[key], by)
    out = {}
    for b in held_out_set:
        if b not in summ:
            continue
        train = [summ[t][1] for t in summ if t != b]
        q = qrule.choose_q(train, level_rank)
        s, _ = summ[b]
        if q == qrule.FALLBACK:
            out[b] = {"q": None, "outcome": "fallback", "log_ratio": None}
            continue
        row = s[qrule.rank_at(q, len(s))]
        sound = bool(hr.sound_mask(b, row[None, :])[0])
        out[b] = {"q": q, "outcome": "sound" if sound else "unsound",
                  "log_ratio": float(np.log1p(hr.relative_gap(b, row[None, :], EVAL_N)[0])), "row": row}
    return out


def paired_differences(res_h, res_d):
    """Per benchmark: hybrid log ratio minus data-driven log ratio, where both report."""
    return {b: res_h[b]["log_ratio"] - res_d[b]["log_ratio"] for b in res_h
            if b in res_d and res_h[b]["log_ratio"] is not None and res_d[b]["log_ratio"] is not None}


def resample_data(data, rng, blocks):
    return {k: v[qrule.block_resample(len(v), blocks[k[2]], rng)] for k, v in data.items()}


def failure_multiple(bench, row, train_max):
    n = qrule.first_unsound_size(hr.SPECS[bench]["pred"], hr.SPECS[bench]["truth"], row)
    return None if n is None else n / train_max
