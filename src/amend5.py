"""AMENDMENT-5 analyses: within-cell regret of leave-one-benchmark-out bound rules on the released draws.

Exploratory, sealed before the run (results/freeze-amendment-5.json). Every quantity is defined
in AMENDMENT-5.md; this module only implements those definitions.
"""
import math

import numpy as np

import amend2
import hybrid_rescore as hr
import qrule

EVAL_N = 1000
TOL = 1e-9
BENCHES = hr.BOTH_MODES
MODES = ["hybrid", "data_driven"]
VERSIONS = ["n1000", "lead"]
BLOCKS = [50, 25, 100]
MAIN_REPS, SENS_REPS = 200000, 20000
BATCH = 2000
ALPHA = 0.05
QGRID = [round(i / 100, 2) for i in range(1, 100)]
QSHOW = [0.5, 0.9, 0.95, 0.99]


def cell_arrays(bench, x, version):
    """(order key, rho = B(1000) / T(1000), sound flags) for every stored draw of one cell."""
    spec = hr.SPECS[bench]
    t = float(spec["truth"](float(EVAL_N)))
    b = spec["pred"](x.T, float(EVAL_N))
    rho = b / t
    if version == "n1000":
        return rho.copy(), rho, b >= t - TOL * max(1.0, abs(t))
    if version == "lead":
        return x[:, spec["lead"]].copy(), rho, hr.sound_mask(bench, x)
    raise ValueError(version)


def sorted_batch(key, rho, sound, idx):
    """Rows of idx are draw indices; returns rho sorted by key per row and the unsound count per row."""
    order = np.argsort(key[idx], axis=1, kind="stable")
    return np.take_along_axis(rho[idx], order, axis=1), np.sum(~sound[idx], axis=1)


def cell_summary(rs, k):
    """u, m and median rho per row from a sorted batch (rows x M)."""
    n, m_draws = rs.shape
    u = k / m_draws
    rows = np.arange(n)
    m = np.where(k < m_draws, rs[rows, np.minimum(k, m_draws - 1)], 1.0)
    med = rs[:, qrule.rank_at(0.5, m_draws)]
    return u, m, med


def rank_vec(q, m_draws):
    return np.minimum(m_draws - 1, np.ceil(q * m_draws - 1e-12).astype(int))


def rules(batch):
    """batch: {bench: (rs, k)} for one mode. Returns per-bench arrays of s_Q, s_K, m, u, q, kfac."""
    summ = {b: cell_summary(*batch[b]) for b in BENCHES}
    U = np.stack([summ[b][0] for b in BENCHES], axis=1)
    INV = np.stack([1.0 / summ[b][2] for b in BENCHES], axis=1)
    out = {}
    for j, b in enumerate(BENCHES):
        others = [i for i in range(len(BENCHES)) if i != j]
        rs, _ = batch[b]
        q = U[:, others].max(axis=1)
        rank = rank_vec(q, rs.shape[1])
        s_q = rs[np.arange(rs.shape[0]), rank]
        kfac = INV[:, others].max(axis=1)
        s_k = kfac * summ[b][2]
        out[b] = {"u": summ[b][0], "m": summ[b][1], "q": q, "s_Q": s_q, "kfac": kfac, "s_K": s_k,
                  "sound_Q": s_q >= _thr_rho(b), "sound_K": s_k >= _thr_rho(b)}
    return out


def _thr_rho(bench):
    t = float(hr.SPECS[bench]["truth"](float(EVAL_N)))
    return 1.0 - TOL * max(1.0, abs(t)) / t


def losses(res_h, res_d):
    """Per bench (rows x 7): L_Q hybrid, L_Q data-driven, L_K data-driven, and signed R values."""
    lq_h = np.stack([np.abs(np.log(res_h[b]["s_Q"] / res_h[b]["m"])) for b in BENCHES], axis=1)
    lq_d = np.stack([np.abs(np.log(res_d[b]["s_Q"] / res_d[b]["m"])) for b in BENCHES], axis=1)
    lk_d = np.stack([np.abs(np.log(res_d[b]["s_K"] / res_d[b]["m"])) for b in BENCHES], axis=1)
    return lq_h, lq_d, lk_d


def point(data, version):
    """Point values for one method's 14 cells. data: {(bench, mode): coeffs}."""
    arrs = {k: cell_arrays(k[0], x, version) for k, x in data.items()}
    res = {}
    for mode in MODES:
        batch = {}
        for b in BENCHES:
            key, rho, sound = arrs[(b, mode)]
            batch[b] = sorted_batch(key, rho, sound, np.arange(len(rho))[None, :])
        res[mode] = rules(batch)
    lq_h, lq_d, lk_d = losses(res["hybrid"], res["data_driven"])
    per = {}
    for j, b in enumerate(BENCHES):
        rec = {}
        for mode in MODES:
            r = res[mode][b]
            rs, _ = sorted_batch(*arrs[(b, mode)], np.arange(len(arrs[(b, mode)][1]))[None, :])
            m = float(r["m"][0])
            rec[mode] = {"draws": int(rs.shape[1]), "u": float(r["u"][0]), "m": m, "q": float(r["q"][0]),
                         "s_Q": float(r["s_Q"][0]), "R_Q": float(math.log(r["s_Q"][0] / m)),
                         "sound_Q": bool(r["sound_Q"][0]), "kfac": float(r["kfac"][0]), "s_K": float(r["s_K"][0]),
                         "R_K": float(math.log(r["s_K"][0] / m)), "sound_K": bool(r["sound_K"][0]),
                         "median_rho": float(rs[0, qrule.rank_at(0.5, rs.shape[1])]),
                         "R_at_q": {str(q): float(math.log(rs[0, qrule.rank_at(q, rs.shape[1])] / m)) for q in QSHOW},
                         "share_sound_within_4": float(np.mean((rs[0] >= _thr_rho(b)) & (rs[0] <= 4.0)))}
        rec["dQ"] = float(lq_h[0, j] - lq_d[0, j])
        rec["dK"] = float(lq_h[0, j] - lk_d[0, j])
        per[b] = rec
    curve = {}
    for mode in MODES:
        rows = []
        for q in QGRID:
            vals, sound = [], 0
            for b in BENCHES:
                rs, _ = sorted_batch(*arrs[(b, mode)], np.arange(len(arrs[(b, mode)][1]))[None, :])
                v = rs[0, qrule.rank_at(q, rs.shape[1])]
                vals.append(abs(math.log(v / res[mode][b]["m"][0])))
                sound += int(v >= _thr_rho(b))
            rows.append({"q": q, "mean_abs_R": float(np.mean(vals)), "sound_of_7": sound})
        curve[mode] = rows
    summary = {"delta_Q": float(np.mean(lq_h[0] - lq_d[0])), "delta_K": float(np.mean(lq_h[0] - lk_d[0])),
               "mean_LQ_hybrid": float(lq_h[0].mean()), "mean_LQ_data_driven": float(lq_d[0].mean()),
               "mean_LK_data_driven": float(lk_d[0].mean()),
               "sound_of_7": {f"{mode}/{r}": int(sum(bool(res[mode][b][f"sound_{r}"][0]) for b in BENCHES))
                              for mode in MODES for r in ("Q", "K")}}
    return {"summary": summary, "per_benchmark": per, "operating_curve": curve}


def boot(data, version, block, reps, seed, keep_per_bench=True):
    """Refitted two-level bootstrap: blocks of draws in all 14 cells, then the 7 benchmarks with replacement."""
    rng = np.random.default_rng(seed)
    arrs = {k: cell_arrays(k[0], x, version) for k, x in data.items()}
    nb = len(BENCHES)
    out = {"inner_Q": np.empty(reps), "inner_K": np.empty(reps), "full_Q": np.empty(reps), "full_K": np.empty(reps),
           "dQ": np.empty((reps, nb)), "dK": np.empty((reps, nb)),
           "unsound_Q_h": np.empty(reps, dtype=int), "unsound_Q_d": np.empty(reps, dtype=int),
           "unsound_K_d": np.empty(reps, dtype=int), "no_sound_cell": np.empty(reps, dtype=int)}
    for lo in range(0, reps, BATCH):
        n = min(BATCH, reps - lo)
        res, nosound = {}, np.zeros(n, dtype=int)
        for mode in MODES:
            batch = {}
            for b in BENCHES:
                key, rho, sound = arrs[(b, mode)]
                idx = np.stack([qrule.block_resample(len(rho), block, rng) for _ in range(n)])
                batch[b] = sorted_batch(key, rho, sound, idx)
                nosound += (batch[b][1] == len(rho)).astype(int)
            res[mode] = rules(batch)
        lq_h, lq_d, lk_d = losses(res["hybrid"], res["data_driven"])
        dq, dk = lq_h - lq_d, lq_h - lk_d
        pick = rng.integers(0, nb, size=(n, nb))
        sl = slice(lo, lo + n)
        out["inner_Q"][sl], out["inner_K"][sl] = dq.mean(axis=1), dk.mean(axis=1)
        out["full_Q"][sl] = np.take_along_axis(dq, pick, axis=1).mean(axis=1)
        out["full_K"][sl] = np.take_along_axis(dk, pick, axis=1).mean(axis=1)
        out["dQ"][sl], out["dK"][sl] = dq, dk
        out["unsound_Q_h"][sl] = sum((~res["hybrid"][b]["sound_Q"]).astype(int) for b in BENCHES)
        out["unsound_Q_d"][sl] = sum((~res["data_driven"][b]["sound_Q"]).astype(int) for b in BENCHES)
        out["unsound_K_d"][sl] = sum((~res["data_driven"][b]["sound_K"]).astype(int) for b in BENCHES)
        out["no_sound_cell"][sl] = nosound
    return out


def pvalue(d):
    d = np.asarray(d)
    return float(min(1.0, 2.0 * min(1 + np.sum(d <= 0), 1 + np.sum(d >= 0)) / (len(d) + 1)))


def pct(v):
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def holm(pvals):
    keys = sorted(pvals, key=lambda k: (pvals[k], k))
    m = len(keys)
    adj, running = {}, 0.0
    for i, k in enumerate(keys):
        running = max(running, min(1.0, (m - i) * pvals[k]))
        adj[k] = running
    return adj


def summarise_boot(bt):
    rec = {"replicates": int(len(bt["inner_Q"]))}
    for k in ("inner_Q", "inner_K", "full_Q", "full_K"):
        rec[k] = {"interval95": pct(bt[k]), "p": pvalue(bt[k]), "replicates_below_0": int(np.sum(bt[k] < 0)),
                  "replicates_above_0": int(np.sum(bt[k] > 0))}
    rec["per_benchmark"] = {b: {"dQ": {"interval95": pct(bt["dQ"][:, j]), "p": pvalue(bt["dQ"][:, j])},
                                "dK": {"interval95": pct(bt["dK"][:, j]), "p": pvalue(bt["dK"][:, j])}}
                            for j, b in enumerate(BENCHES)}
    for k in ("unsound_Q_h", "unsound_Q_d", "unsound_K_d", "no_sound_cell"):
        vals, counts = np.unique(bt[k], return_counts=True)
        rec[f"histogram_{k}"] = {str(int(v)): int(c) for v, c in zip(vals, counts)}
    return rec


def ess_record(bench, x):
    """Descriptive mixing record for one cell (Geyer initial monotone sequence, amend2.ess)."""
    _, rho, s1000 = cell_arrays(bench, x, "n1000")
    lead_sound = hr.sound_mask(bench, x)
    f4_lead = lead_sound & (rho <= 4.0)
    f4_1000 = s1000 & (rho <= 4.0)
    return {"draws": int(len(rho)), "ess_sound_n1000": amend2.ess(s1000.astype(float)),
            "ess_sound_lead": amend2.ess(lead_sound.astype(float)),
            "ess_F4_lead": amend2.ess(f4_lead.astype(float)), "ess_F4_n1000": amend2.ess(f4_1000.astype(float)),
            "ess_log_rho_1000": amend2.ess(np.log(rho)),
            "count_F4_lead": int(f4_lead.sum()), "count_F4_n1000": int(f4_1000.sum())}


def block_counts(flags, block):
    return [int(flags[s:s + block].sum()) for s in range(0, len(flags), block)]
