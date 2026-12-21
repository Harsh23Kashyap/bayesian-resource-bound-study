"""AMENDMENT-7 analyses: chain layout and draw retention of the released BayesWC draws.

Exploratory post-outcome diagnostic, sealed before the run (results/freeze-amendment-7.json).
Every quantity is defined in AMENDMENT-7.md; this module only implements those definitions.
"""
import math
from statistics import NormalDist

import numpy as np

import amend3 as a3
import amend5 as a5
import amend6 as a6
import hybrid_rescore as hr
import qrule

CHAINS = 4
CONFIGURED = 1600
TOL = 1e-9
LAGS = 12
BLOCK_MAIN = 12
BLOCK_SENS = [6, 25]
MAIN_REPS, SENS_REPS = 20000, 10000
BATCH = 1000
ALL_BENCHES = hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY
MODES = ["hybrid", "data_driven"]
A3_VERSION = {"lead": "asymptotic", "n1000": "n1000"}


def bw_cells():
    """The 17 BayesWC cells as (bench, mode)."""
    return [(b, m) for b in ALL_BENCHES for m in MODES if not (m == "hybrid" and b in hr.DATA_DRIVEN_ONLY)]


# Layout

def layout(m_draws, kind="end"):
    """(chain label, iteration) for each stored draw index 0..M-1."""
    r = m_draws - 1 - np.arange(m_draws)
    if kind == "end":
        return r % CHAINS, r // CHAINS
    if kind == "three":
        return r % 3, r // 3
    raise ValueError(kind)


def chain_positions(chain, it):
    """{label: stored indices of that chain sorted by iteration}."""
    out = {}
    for c in np.unique(chain):
        idx = np.nonzero(chain == c)[0]
        out[int(c)] = idx[np.argsort(it[idx], kind="stable")]
    return out


def quarters(m_draws):
    """Labels 0..3 for the 4 contiguous stored quarters (stored first = last iterations)."""
    return np.minimum(CHAINS - 1, (np.arange(m_draws) * CHAINS) // m_draws)


# Draw-level variables

def variables(bench, x):
    """Per-draw arrays: lead coefficient, log rho (None if no true cost), and S/F4 indicators per version."""
    spec = hr.SPECS[bench]
    lead = x[:, spec["lead"]].astype(float)
    out = {"lead_coef": lead, "S/lead": hr.sound_mask(bench, x)}
    if spec["truth"] is None:
        out["log_rho"] = None
        return out
    _, rho, s1000 = a5.cell_arrays(bench, x, "n1000")
    out["rho"] = rho
    out["log_rho"] = np.log(rho) if np.all(rho > 0) else None
    out["S/n1000"] = s1000
    out["F4/lead"] = out["S/lead"] & (rho <= 4.0)
    out["F4/n1000"] = s1000 & (rho <= 4.0)
    return out


# Autocorrelation and rank normalisation

def rank_normal(x):
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="stable")
    ranks = np.empty(len(x))
    xs = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    nd = NormalDist()
    p = (ranks - 0.375) / (len(x) + 0.25)
    return np.array([nd.inv_cdf(v) for v in p])


def acf(x, max_lag):
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    v = float(np.dot(x, x))
    if v == 0:
        return None
    return [float(np.dot(x[:-k], x[k:]) / v) for k in range(1, max_lag + 1)]


# Split R-hat and multi-chain ESS

def split_groups(groups):
    """Each group (iteration order) cut into two halves of equal length; all halves trimmed to the shortest."""
    halves = []
    for g in groups:
        n = len(g) // 2
        halves += [g[:n], g[len(g) - n:]]
    n = min(len(h) for h in halves)
    return np.stack([h[:n] for h in halves])


def rhat_plain(mat):
    """Classic R-hat on rows (chains) x draws; None when every value is equal."""
    c, n = mat.shape
    if n < 2:
        return None
    means = mat.mean(axis=1)
    w = mat.var(axis=1, ddof=1).mean()
    b = n * means.var(ddof=1)
    if w == 0:
        return None if b == 0 else math.inf
    var_plus = (n - 1) / n * w + b / n
    return float(math.sqrt(var_plus / w))


def rhat_rank(values, groups_idx):
    """Rank-normalised split R-hat, max of bulk and folded (Vehtari et al. 2021)."""
    z = rank_normal(values)
    med = np.median(values)
    zf = rank_normal(np.abs(values - med))
    bulk = rhat_plain(split_groups([z[g] for g in groups_idx]))
    fold = rhat_plain(split_groups([zf[g] for g in groups_idx]))
    vals = [v for v in (bulk, fold) if v is not None]
    return max(vals) if vals else None


def ess_multi(mat):
    """Stan's multi-chain ESS on rows (chains) x draws; None when constant."""
    c, n = mat.shape
    w_rows = mat.var(axis=1, ddof=1)
    w = w_rows.mean()
    if w == 0:
        return None
    means = mat.mean(axis=1)
    var_plus = (n - 1) / n * w + (means.var(ddof=1) if c > 1 else 0.0)
    acov = np.zeros(n)
    for row in mat:
        y = row - row.mean()
        f = np.fft.rfft(y, 2 * n)
        ac = np.fft.irfft(f * np.conj(f))[:n] / n
        acov += ac
    acov /= c
    rho = 1.0 - (w - acov) / var_plus
    rho[0] = 1.0
    pairs = []
    t = 0
    while t + 1 < n:
        p = rho[t] + rho[t + 1]
        if p <= 0:
            break
        pairs.append(min(p, pairs[-1]) if pairs else p)
        t += 2
    tau = -1.0 + 2.0 * sum(pairs)
    tau = max(tau, 1.0 / math.log10(c * n))
    return float(c * n / tau)


def wilson(p, n, z=1.959963984540054):
    if n is None or n <= 0:
        return None
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, centre - half), min(1.0, centre + half)]


# Per-cell record (Analysis B)

def cell_record(bench, mode, x, labels_kind="end"):
    m_draws = len(x)
    chain, it = layout(m_draws, labels_kind)
    pos = chain_positions(chain, it)
    groups = [pos[c] for c in sorted(pos)]
    qlab = quarters(m_draws)
    qgroups = [np.nonzero(qlab == q)[0] for q in range(CHAINS)]
    v = variables(bench, x)
    rec = {"draws": m_draws, "dropped": CONFIGURED - m_draws, "retention": m_draws / CONFIGURED,
           "layout": labels_kind, "chains": len(groups),
           "acf_rank_lead_stored_order": acf(rank_normal(v["lead_coef"]), LAGS)}
    if v.get("log_rho") is not None:
        rec["acf_rank_log_rho_stored_order"] = acf(rank_normal(v["log_rho"]), LAGS)
    cont = {"lead_coef": v["lead_coef"]}
    if v.get("log_rho") is not None:
        cont["log_rho"] = v["log_rho"]
    rec["rhat"] = {k: rhat_rank(val, groups) for k, val in cont.items()}
    rec["rhat_quarters"] = {k: rhat_rank(val, qgroups) for k, val in cont.items()}
    rec["ess_multi"] = {k: ess_multi(split_groups([rank_normal(val)[g] for g in groups])) for k, val in cont.items()}
    ind = {k: v[k] for k in ("S/lead", "S/n1000", "F4/lead", "F4/n1000") if k in v}
    rec["indicators"] = {}
    for k, flags in ind.items():
        f = flags.astype(float)
        p = float(f.mean())
        ess = ess_multi(split_groups([f[g] for g in groups]))
        rec["indicators"][k] = {
            "count": int(flags.sum()), "share": p,
            "rhat_split": rhat_plain(split_groups([f[g] for g in groups])),
            "rhat_quarters": rhat_plain(split_groups([f[g] for g in qgroups])),
            "ess_multi": ess, "ess_single_sequence_stored_order": _ess_single(f),
            "interval95_wilson_ess": wilson(p, ess) if ess is not None else wilson(p, m_draws),
            "interval95_ess_note": "n = ESS" if ess is not None else "constant indicator: n = M",
            "interval95_wilson_naive": wilson(p, m_draws),
            "per_chain": [{"draws": int(len(g)), "count": int(flags[g].sum()), "share": float(f[g].mean())} for g in groups],
            "per_quarter": [{"draws": int(len(g)), "count": int(flags[g].sum()), "share": float(f[g].mean())}
                            for g in qgroups]}
        if k.startswith("S/"):
            s = int(flags.sum())
            d = CONFIGURED - m_draws
            rec["indicators"][k]["over_configured_1600"] = [s / CONFIGURED, (s + d) / CONFIGURED]
            rec["indicators"][k]["u"] = 1.0 - p
            rec["indicators"][k]["u_per_chain"] = [1.0 - float(f[g].mean()) for g in groups]
            rec["indicators"][k]["u_per_quarter"] = [1.0 - float(f[g].mean()) for g in qgroups]
    return rec, {"groups": groups, "qgroups": qgroups}


def _ess_single(f):
    import amend2
    return amend2.ess(f)


def cstar_subsets(bench, xh, xd, gh, gd):
    """c* per version on chain c of each mode and on quarter c of each mode."""
    out = {}
    vh, vd = a3.draw_versions(bench, xh), a3.draw_versions(bench, xd)
    for v, a3v in A3_VERSION.items():
        sh, rh = vh[a3v]
        sd, rd = vd[a3v]
        rec = {"all": a3.Crossover(sh, rh, sd, rd).cstar()}
        for name in ("groups", "qgroups"):
            vals = []
            for c in range(CHAINS):
                ih = gh[name][c] if c < len(gh[name]) else None
                idd = gd[name][c] if c < len(gd[name]) else None
                if ih is None or idd is None:
                    vals.append(None)
                    continue
                vals.append(a3.Crossover(sh[ih], rh[ih], sd[idd], rd[idd]).cstar())
            rec["per_chain" if name == "groups" else "per_quarter"] = vals
        out[v] = rec
    return out


# Chain-stratified block bootstrap (Analysis C)

def chain_block_indices(pos, block, rng):
    """One replicate: each chain's draws resampled in blocks of `block` iterations; returns stored indices."""
    parts = []
    for c in sorted(pos):
        p = pos[c]
        parts.append(p[qrule.block_resample(len(p), block, rng)])
    return np.concatenate(parts)


def boot_c1(bench, xh, xd, pos_h, pos_d, block, reps, seed):
    """AMENDMENT-3 quantities under the chain-stratified bootstrap; versions lead and n1000."""
    rng = np.random.default_rng(seed)
    mh, md = len(xh), len(xd)
    vh, vd = a3.draw_versions(bench, xh), a3.draw_versions(bench, xd)
    mats = {v: (a3.indicators(*vh[a3v]), a3.indicators(*vd[a3v])) for v, a3v in A3_VERSION.items()}
    cross = {v: a3.Crossover(vh[a3v][0], vh[a3v][1], vd[a3v][0], vd[a3v][1]) for v, a3v in A3_VERSION.items()}
    H = {v: np.empty((reps, len(a3.STATS))) for v in A3_VERSION}
    D = {v: np.empty((reps, len(a3.STATS))) for v in A3_VERSION}
    C = {v: np.empty(reps) for v in A3_VERSION}
    for lo in range(0, reps, BATCH):
        n = min(BATCH, reps - lo)
        wh, wd = np.zeros((n, mh)), np.zeros((n, md))
        for i in range(n):
            wh[i] = np.bincount(chain_block_indices(pos_h, block, rng), minlength=mh)
            wd[i] = np.bincount(chain_block_indices(pos_d, block, rng), minlength=md)
        for v in A3_VERSION:
            a, b = mats[v]
            H[v][lo:lo + n] = np.einsum("ij,jk->ik", wh, a, optimize=False) / mh
            D[v][lo:lo + n] = np.einsum("ij,jk->ik", wd, b, optimize=False) / md
            C[v][lo:lo + n] = cross[v].cstar_batch(wh, wd)
    out = {}
    js, j4 = a3.STATS.index("S"), a3.STATS.index("F/4.0")
    for v in A3_VERSION:
        diff = H[v] - D[v]
        ends, inf = a3.pct_inv(C[v])
        out[v] = {"block_iterations": block, "replicates": reps,
                  "hybrid_S": a3.pct(H[v][:, js]), "data_driven_S": a3.pct(D[v][:, js]), "diff_S": a3.pct(diff[:, js]),
                  "hybrid_F4": a3.pct(H[v][:, j4]), "data_driven_F4": a3.pct(D[v][:, j4]),
                  "diff_F4": a3.pct(diff[:, j4]),
                  "cstar": {"interval95": ends, "end_infinite": inf,
                            "replicates_infinite": int(np.sum(np.isinf(C[v]))),
                            "replicates_equal_1": int(np.sum(C[v] == 1.0))}}
    return out


def boot_c2(data, version, pos, block, reps, seed):
    """AMENDMENT-6 draws-only contrasts on the 8 evaluation sets under the chain-stratified bootstrap."""
    rng = np.random.default_rng(seed)
    arrs = {k: a5.cell_arrays(k[0], x, version) for k, x in data.items()}
    cfgs = a6.configs()
    out = {name: {k: np.empty(reps) for k in a6.CONTRASTS} for name, _ in cfgs}
    for lo in range(0, reps, a6.BATCH):
        n = min(a6.BATCH, reps - lo)
        sl = slice(lo, lo + n)
        idx = {key: np.stack([chain_block_indices(pos[key], block, rng) for _ in range(n)]) for key in arrs}
        cells = a6.build_cells(arrs, idx)
        for name, S in cfgs:
            D = a6.diffs(a6.losses(a6.fold(cells, S), S))
            for k, v in D.items():
                out[name][k][sl] = v.mean(axis=1)
    return {name: {f"delta_{k}": a6.interval(v) for k, v in o.items()} for name, o in out.items()}


# Survival (fixed in AMENDMENT-7.md)

def side(iv):
    if iv is None:
        return None
    lo, hi = iv
    if lo is None or hi is None:
        return "open"
    if lo > 0:
        return "above"
    if hi < 0:
        return "below"
    return "contains 0"


def width_ratio(new, old):
    if new is None or old is None or None in new or None in old:
        return None
    w = old[1] - old[0]
    return None if w == 0 else (new[1] - new[0]) / w


def survive_contrast(new, old):
    return {"earlier": old, "chain_aware": new, "earlier_side": side(old), "chain_aware_side": side(new),
            "survives": side(new) == side(old), "width_ratio": width_ratio(new, old)}


def cstar_status(rec):
    ends, inf = rec["interval95"], rec["end_infinite"]
    lo = ends[0]
    contains1 = lo is not None and lo <= 1.0
    return {"contains_1": bool(contains1), "end_infinite": list(map(bool, inf))}


def survive_cstar(new, old):
    a, b = cstar_status(new), cstar_status(old)
    return {"earlier": old["interval95"], "chain_aware": new["interval95"],
            "earlier_status": b, "chain_aware_status": a, "survives": a == b,
            "width_ratio": width_ratio(new["interval95"], old["interval95"])}
