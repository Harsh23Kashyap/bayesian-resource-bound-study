"""AMENDMENT-6 analyses: delete-one-benchmark influence of the AMENDMENT-5 regret contrast.

Exploratory post-outcome diagnostic, sealed before the run (results/freeze-amendment-6.json).
Every quantity is defined in AMENDMENT-6.md; this module only implements those definitions.
"""
import itertools
import math

import numpy as np

import amend5 as a5
import qrule

BENCHES = a5.BENCHES
MODES = a5.MODES
VERSIONS = ["n1000", "lead"]
RULES = ["Q", "K"]
CONTRASTS = {"Q": (("hybrid", "Q"), ("data_driven", "Q")),
             "K": (("hybrid", "Q"), ("data_driven", "K")),
             "KK": (("hybrid", "K"), ("data_driven", "K"))}
BLOCKS = [50, 25, 100]
MAIN_REPS, SENS_REPS = 100000, 20000
BATCH = 2000


def configs(benches=BENCHES):
    """Evaluation sets: 'all' and one 'drop:<b>' per benchmark, in fixed order."""
    out = [("all", list(benches))]
    out += [(f"drop:{d}", [b for b in benches if b != d]) for d in benches]
    return out


def cell_batch(key, rho, sound, idx):
    """Rows of idx are draw indices. Sorted rho, u, m (smallest rho among sound draws, nan if none), median rho."""
    m_draws = idx.shape[1]
    order = np.argsort(key[idx], axis=1, kind="stable")
    rs = np.take_along_axis(rho[idx], order, axis=1)
    sd = sound[idx]
    k = np.sum(~sd, axis=1)
    mn = np.where(sd, rho[idx], np.inf).min(axis=1)
    return {"rs": rs, "u": k / m_draws, "m": np.where(np.isfinite(mn), mn, np.nan),
            "med": rs[:, qrule.rank_at(0.5, m_draws)]}


def fold(cells, S):
    """cells: {mode: {bench: cell_batch}}. Both rules for every held-out h in S, trained on S without h."""
    out = {}
    for mode in MODES:
        c = cells[mode]
        U = np.stack([c[b]["u"] for b in S], axis=1)
        INV = np.stack([1.0 / c[b]["med"] for b in S], axis=1)
        res = {}
        for j, h in enumerate(S):
            oth = [i for i in range(len(S)) if i != j]
            rs = c[h]["rs"]
            n, m_draws = rs.shape
            q = U[:, oth].max(axis=1)
            s_q = rs[np.arange(n), a5.rank_vec(q, m_draws)]
            f = INV[:, oth].max(axis=1)
            s_k = f * c[h]["med"]
            m = c[h]["m"]
            t = a5._thr_rho(h)
            with np.errstate(invalid="ignore"):
                res[h] = {"q": q, "kfac": f, "s_Q": s_q, "s_K": s_k, "m": m,
                          "R_Q": np.log(s_q / m), "R_K": np.log(s_k / m),
                          "safe_Q": s_q >= t, "safe_K": s_k >= t,
                          "slack_Q": np.log(s_q), "slack_K": np.log(s_k)}
        out[mode] = res
    return out


def losses(fr, S):
    """{(mode, rule): rows x |S| array of |R|} (nan where m is undefined)."""
    return {(mode, r): np.stack([np.abs(fr[mode][h][f"R_{r}"]) for h in S], axis=1) for mode in MODES for r in RULES}


def diffs(L):
    return {name: L[a] - L[b] for name, (a, b) in CONTRASTS.items()}


def build_cells(arrs, idx_by_cell):
    return {mode: {b: cell_batch(*arrs[(b, mode)], idx_by_cell[(b, mode)]) for b in BENCHES} for mode in MODES}


def point(data, version):
    """Point values of A and B for one version. data: {(bench, mode): coeffs}."""
    arrs = {k: a5.cell_arrays(k[0], x, version) for k, x in data.items()}
    idx = {k: np.arange(len(v[1]))[None, :] for k, v in arrs.items()}
    cells = build_cells(arrs, idx)
    out = {}
    for name, S in configs():
        fr = fold(cells, S)
        L = losses(fr, S)
        D = diffs(L)
        rec = {"benchmarks": S,
               "mean_L": {f"{mode}/{r}": _f(np.mean(L[(mode, r)][0])) for mode in MODES for r in RULES},
               "delta": {k: _f(np.mean(v[0])) for k, v in D.items()},
               "per_benchmark_diff": {k: {h: _f(v[0, j]) for j, h in enumerate(S)} for k, v in D.items()},
               "safe_of_n": {f"{mode}/{r}": int(sum(bool(fr[mode][h][f"safe_{r}"][0]) for h in S))
                             for mode in MODES for r in RULES},
               "slack": {}, "per_benchmark": {}}
        for mode in MODES:
            for r in RULES:
                v = [float(fr[mode][h][f"slack_{r}"][0]) for h in S]
                rec["slack"][f"{mode}/{r}"] = {"mean": float(np.mean(v)), "min": float(min(v)), "max": float(max(v))}
        for h in S:
            rec["per_benchmark"][h] = {mode: {k: _f(fr[mode][h][k][0]) if not k.startswith("safe") else bool(fr[mode][h][k][0])
                                              for k in fr[mode][h]} for mode in MODES}
        out[name] = rec
    cellrec = {f"{b}/{mode}": {"draws": int(cells[mode][b]["rs"].shape[1]), "u": float(cells[mode][b]["u"][0]),
                               "m": _f(cells[mode][b]["m"][0]), "median_rho": float(cells[mode][b]["med"][0])}
               for b in BENCHES for mode in MODES}
    return {"folds": out, "cells": cellrec}


def _f(x):
    x = float(x)
    return None if math.isnan(x) else x


def boot(data, version, block, reps, seed):
    """Two-level bootstrap over all evaluation sets. Returns {config: {stat: array}}."""
    rng = np.random.default_rng(seed)
    arrs = {k: a5.cell_arrays(k[0], x, version) for k, x in data.items()}
    cfgs = configs()
    out = {}
    for name, S in cfgs:
        o = {f"inner_{k}": np.empty(reps) for k in CONTRASTS}
        o.update({f"full_{k}": np.empty(reps) for k in CONTRASTS})
        o.update({f"meanL_{mode}/{r}": np.empty(reps) for mode in MODES for r in RULES})
        o.update({f"safe_{mode}/{r}": np.empty(reps, dtype=np.int8) for mode in MODES for r in RULES})
        o.update({f"slack_{mode}/{r}": np.empty(reps) for mode in MODES for r in RULES})
        o["no_sound_cells"] = np.empty(reps, dtype=np.int8)
        if name == "all":
            o.update({f"per_{k}": np.empty((reps, len(S))) for k in CONTRASTS})
        out[name] = o
    for lo in range(0, reps, BATCH):
        n = min(BATCH, reps - lo)
        sl = slice(lo, lo + n)
        idx = {}
        for mode in MODES:
            for b in BENCHES:
                m_draws = len(arrs[(b, mode)][1])
                idx[(b, mode)] = np.stack([qrule.block_resample(m_draws, block, rng) for _ in range(n)])
        cells = build_cells(arrs, idx)
        for name, S in cfgs:
            o = out[name]
            fr = fold(cells, S)
            L = losses(fr, S)
            D = diffs(L)
            pick = rng.integers(0, len(S), size=(n, len(S)))
            for k, v in D.items():
                o[f"inner_{k}"][sl] = v.mean(axis=1)
                o[f"full_{k}"][sl] = np.take_along_axis(v, pick, axis=1).mean(axis=1)
                if name == "all":
                    o[f"per_{k}"][sl] = v
            for mode in MODES:
                for r in RULES:
                    o[f"meanL_{mode}/{r}"][sl] = L[(mode, r)].mean(axis=1)
                    o[f"safe_{mode}/{r}"][sl] = sum(fr[mode][h][f"safe_{r}"].astype(np.int8) for h in S)
                    o[f"slack_{mode}/{r}"][sl] = np.mean([fr[mode][h][f"slack_{r}"] for h in S], axis=0)
            o["no_sound_cells"][sl] = sum(np.isnan(cells[mode][b]["m"]).astype(np.int8) for mode in MODES for b in S)
    return out


def interval(v):
    """Percentile 95% interval over defined replicates, with counts."""
    v = np.asarray(v, dtype=float)
    ok = np.isfinite(v)
    d = v[ok]
    rec = {"defined": int(ok.sum()), "undefined": int((~ok).sum())}
    if len(d):
        rec.update({"interval95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                    "replicates_below_0": int(np.sum(d < 0)), "replicates_above_0": int(np.sum(d > 0))})
    else:
        rec["interval95"] = None
    return rec


def hist(v):
    vals, counts = np.unique(np.asarray(v), return_counts=True)
    return {str(int(a)): int(c) for a, c in zip(vals, counts)}


def summarise_boot(bt):
    out = {}
    for name, o in bt.items():
        rec = {"replicates": int(len(o["inner_Q"]))}
        for k in CONTRASTS:
            rec[f"delta_{k}"] = {"inner_draws_only": interval(o[f"inner_{k}"]),
                                 "full_benchmarks_resampled": interval(o[f"full_{k}"])}
        rec["mean_L"] = {f"{mode}/{r}": interval(o[f"meanL_{mode}/{r}"]) for mode in MODES for r in RULES}
        rec["safe_histogram"] = {f"{mode}/{r}": hist(o[f"safe_{mode}/{r}"]) for mode in MODES for r in RULES}
        rec["mean_slack"] = {f"{mode}/{r}": interval(o[f"slack_{mode}/{r}"]) for mode in MODES for r in RULES}
        rec["no_sound_cells_histogram"] = hist(o["no_sound_cells"])
        if name == "all":
            rec["per_benchmark"] = {k: {b: interval(o[f"per_{k}"][:, j]) for j, b in enumerate(BENCHES)}
                                    for k in CONTRASTS}
        out[name] = rec
    return out


# Small-sample tests on per-benchmark differences (no scipy in the locked environment).

def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b) by Lentz's continued fraction."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if x > (a + 1.0) / (a + b + 2.0):
        return 1.0 - betainc(b, a, 1.0 - x)
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(math.log(x) * a + math.log(1.0 - x) * b + lbeta) / a
    tiny = 1e-300
    f, c, d = 1.0, 1.0, 0.0
    for i in range(0, 400):
        m = i // 2
        if i == 0:
            num = 1.0
        elif i % 2 == 0:
            num = (m * (b - m) * x) / ((a + 2.0 * m - 1.0) * (a + 2.0 * m))
        else:
            num = -((a + m) * (a + b + m) * x) / ((a + 2.0 * m) * (a + 2.0 * m + 1.0))
        d = 1.0 + num * d
        d = tiny if abs(d) < tiny else d
        d = 1.0 / d
        c = 1.0 + num / c
        c = tiny if abs(c) < tiny else c
        cd = c * d
        f *= cd
        if abs(1.0 - cd) < 1e-15:
            break
    return front * (f - 1.0)


def t_sf2(t, df):
    """Two-sided p of Student's t."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def t_quantile(p_two_sided, df):
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if t_sf2(mid, df) > p_two_sided:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def t_test(d):
    d = np.asarray(d, dtype=float)
    n = len(d)
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    se = sd / math.sqrt(n)
    t = mean / se
    tq = t_quantile(0.05, n - 1)
    return {"n": n, "mean": mean, "sd": sd, "t": t, "df": n - 1, "p_two_sided": t_sf2(t, n - 1),
            "interval95": [mean - tq * se, mean + tq * se], "t_crit": tq}


def ranks_abs(d):
    a = np.abs(d)
    order = np.argsort(a, kind="stable")
    r = np.empty(len(a))
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and a[order[j + 1]] == a[order[i]]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def wilcoxon_exact(d):
    d = np.asarray(d, dtype=float)
    d = d[d != 0]
    n = len(d)
    r = ranks_abs(d)
    w = float(r[d > 0].sum())
    centre = r.sum() / 2.0
    dist = [sum(r[i] for i in range(n) if s[i]) for s in itertools.product([0, 1], repeat=n)]
    obs = abs(w - centre)
    p = sum(1 for x in dist if abs(x - centre) >= obs - 1e-9) / len(dist)
    return {"n_nonzero": n, "W_plus": w, "p_two_sided_exact": float(p)}


def sign_test(d):
    d = np.asarray(d, dtype=float)
    pos, neg = int(np.sum(d > 0)), int(np.sum(d < 0))
    n = pos + neg
    tail = sum(math.comb(n, i) for i in range(min(pos, neg) + 1)) / 2 ** n
    return {"positive": pos, "negative": neg, "p_two_sided_exact": float(min(1.0, 2.0 * tail))}


def small_sample(d):
    return {"values": [float(x) for x in d], "t": t_test(d), "wilcoxon": wilcoxon_exact(d), "sign": sign_test(d)}
