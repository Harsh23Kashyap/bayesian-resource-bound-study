"""AMENDMENT-3 analyses: Table 1 under a tightness budget, on the released posterior samples of bounds.

Exploratory, sealed before the run (results/freeze-amendment-3.json). Every quantity is
defined in AMENDMENT-3.md; this module only implements those definitions.
"""
import math

import numpy as np

import hybrid_rescore as hr
import qrule

BUDGETS = [1.25, 2.0, 4.0, 10.0]
SIZES = [10, 100, 1000]
UNIFORM_MAX = 1000
VERSIONS = ["asymptotic", "n10", "n100", "n1000", "uniform_le_1000"]
STATS = ["S"] + [f"F/{c}" for c in BUDGETS]
METHODS = ["bayeswc", "bayespc"]
BLOCKS = {"bayeswc": [50, 25, 100], "bayespc": [25, 10, 50]}
MAIN_REPS, SENS_REPS = 20000, 10000
EFFECT_FLOOR = 0.01
ALPHA = 0.05
TOL = 1e-9
BATCH = 1000


def _covers(b, t):
    return b >= t - TOL * np.maximum(1.0, np.abs(t))


def draw_versions(bench, x):
    """{version: (sound flags, rho)} for every stored draw of one cell."""
    spec = hr.SPECS[bench]
    rho, fin = {}, {}
    for n in SIZES:
        b = spec["pred"](x.T, float(n))
        t = spec["truth"](float(n))
        rho[n] = 1.0 + hr.relative_gap(bench, x, n)
        fin[n] = _covers(b, t)
    ns = np.arange(1, UNIFORM_MAX + 1, dtype=float)
    uni = np.all(_covers(spec["pred"](x.T[:, :, None], ns), spec["truth"](ns)), axis=1)
    return {"asymptotic": (hr.sound_mask(bench, x), rho[1000]),
            "n10": (fin[10], rho[10]), "n100": (fin[100], rho[100]), "n1000": (fin[1000], rho[1000]),
            "uniform_le_1000": (uni, rho[1000])}


def indicators(sound, rho):
    """Draws x stats matrix: sound, then sound and rho at most c for each budget."""
    cols = [sound] + [sound & (rho <= c) for c in BUDGETS]
    return np.stack(cols, axis=1).astype(float)


class Crossover:
    """Exact c* for one cell and version, for any reweighting of the stored draws."""

    def __init__(self, sh, rh, sd, rd):
        self.grid = np.unique(np.concatenate([[1.0], rh[sh & (rh > 1.0)], rd[sd & (rd > 1.0)]]))
        self.parts = []
        for s, r in ((sh, rh), (sd, rd)):
            o = np.argsort(r, kind="stable")
            pos = np.searchsorted(r[o], self.grid, side="right")
            self.parts.append((o, s[o].astype(float), pos, len(r)))

    def shares(self, wh=None, wd=None):
        out = []
        for (o, s, pos, m), w in zip(self.parts, (wh, wd)):
            ww = np.ones(m) if w is None else w
            cum = np.concatenate([[0.0], np.cumsum(ww[o] * s)])
            out.append(cum[pos] / m)
        return out

    def cstar(self, wh=None, wd=None):
        fh, fd = self.shares(wh, wd)
        neg = np.nonzero(fh - fd < -1e-12)[0]
        if len(neg) == 0:
            return 1.0
        i = int(neg[-1])
        return math.inf if i == len(self.grid) - 1 else float(self.grid[i + 1])

    def cstar_batch(self, wh, wd):
        """c* for each row of the weight matrices (replicates x draws)."""
        f = []
        for (o, s, pos, m), w in zip(self.parts, (wh, wd)):
            cum = np.concatenate([np.zeros((w.shape[0], 1)), np.cumsum(w[:, o] * s, axis=1)], axis=1)
            f.append(cum[:, pos] / m)
        neg = (f[0] - f[1]) < -1e-12
        g = len(self.grid)
        last = g - 1 - np.argmax(neg[:, ::-1], axis=1)
        nxt = np.append(self.grid, math.inf)[np.minimum(last + 1, g)]
        return np.where(neg.any(axis=1), np.where(last == g - 1, math.inf, nxt), 1.0)


def point_stats(w_mat):
    return w_mat.mean(axis=0)


def pvalue(d):
    d = np.asarray(d)
    r = len(d)
    return float(min(1.0, 2.0 * min(1 + np.sum(d <= 0), 1 + np.sum(d >= 0)) / (r + 1)))


def pct(v):
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def pct_inv(v):
    """2.5 and 97.5 percentiles as sample values; infinite values allowed."""
    q = np.quantile(np.asarray(v, dtype=float), [0.025, 0.975], method="inverted_cdf")
    return [None if math.isinf(x) else float(x) for x in q], [bool(math.isinf(x)) for x in q]


def _ratio(a, b):
    return math.inf if b == 0 else a / b


def cell_point(bench, xh, xd):
    vh, vd = draw_versions(bench, xh), draw_versions(bench, xd)
    out = {}
    for v in VERSIONS:
        wh, wd = indicators(*vh[v]), indicators(*vd[v])
        ph, pd = point_stats(wh), point_stats(wd)
        cs = Crossover(vh[v][0], vh[v][1], vd[v][0], vd[v][1]).cstar()
        out[v] = {"draws": {"hybrid": len(xh), "data_driven": len(xd)},
                  "counts": {"hybrid": dict(zip(STATS, map(int, wh.sum(axis=0)))),
                             "data_driven": dict(zip(STATS, map(int, wd.sum(axis=0))))},
                  "hybrid": dict(zip(STATS, map(float, ph))), "data_driven": dict(zip(STATS, map(float, pd))),
                  "diff": dict(zip(STATS, map(float, ph - pd))),
                  "ratio": {s: _ratio(float(ph[i]), float(pd[i])) for i, s in enumerate(STATS) if s != "S"},
                  "cstar": cs}
    return out, vh, vd


def cell_boot(vh, vd, block, reps, seed):
    """Block bootstrap of the two mode cells of one benchmark and method, all versions at once."""
    rng = np.random.default_rng(seed)
    mh, md = len(vh["asymptotic"][0]), len(vd["asymptotic"][0])
    mats = {v: (indicators(*vh[v]), indicators(*vd[v])) for v in VERSIONS}
    cross = {v: Crossover(vh[v][0], vh[v][1], vd[v][0], vd[v][1]) for v in VERSIONS}
    H = {v: np.empty((reps, len(STATS))) for v in VERSIONS}
    D = {v: np.empty((reps, len(STATS))) for v in VERSIONS}
    C = {v: np.empty(reps) for v in VERSIONS}
    for lo in range(0, reps, BATCH):
        n = min(BATCH, reps - lo)
        wh, wd = np.zeros((n, mh)), np.zeros((n, md))
        for i in range(n):
            wh[i] = np.bincount(qrule.block_resample(mh, block, rng), minlength=mh)
            wd[i] = np.bincount(qrule.block_resample(md, block, rng), minlength=md)
        for v in VERSIONS:
            a, b = mats[v]
            # einsum, not BLAS matmul: Accelerate raises spurious floating-point warnings on matmul here
            H[v][lo:lo + n] = np.einsum("ij,jk->ik", wh, a, optimize=False) / mh
            D[v][lo:lo + n] = np.einsum("ij,jk->ik", wd, b, optimize=False) / md
            C[v][lo:lo + n] = cross[v].cstar_batch(wh, wd)
    out = {}
    for v in VERSIONS:
        diff = H[v] - D[v]
        rec = {"block": block, "replicates": reps, "hybrid": {}, "data_driven": {}, "diff": {}, "p": {}, "ratio": {}}
        for j, s in enumerate(STATS):
            rec["hybrid"][s] = pct(H[v][:, j])
            rec["data_driven"][s] = pct(D[v][:, j])
            rec["diff"][s] = pct(diff[:, j])
            rec["p"][s] = pvalue(diff[:, j])
            if s != "S":
                zero = D[v][:, j] == 0
                rat = np.where(zero, math.inf, H[v][:, j] / np.where(zero, 1.0, D[v][:, j]))
                both_zero = int(np.sum(zero & (H[v][:, j] == 0)))
                rat = rat[~(zero & (H[v][:, j] == 0))]
                ends, inf = pct_inv(rat) if len(rat) else ([None, None], [False, False])
                rec["ratio"][s] = {"interval95": ends, "end_infinite": inf,
                                   "replicates_data_driven_zero": int(np.sum(zero)),
                                   "replicates_both_zero_left_out": both_zero}
        ends, inf = pct_inv(C[v])
        rec["cstar"] = {"interval95": ends, "end_infinite": inf,
                        "replicates_infinite": int(np.sum(np.isinf(C[v]))),
                        "replicates_equal_1": int(np.sum(C[v] == 1.0))}
        out[v] = rec
    return out


def holm(pvals):
    """Holm step-down adjusted p values for a {key: p} family."""
    keys = sorted(pvals, key=lambda k: (pvals[k], k))
    m = len(keys)
    adj, running = {}, 0.0
    for i, k in enumerate(keys):
        running = max(running, min(1.0, (m - i) * pvals[k]))
        adj[k] = running
    return adj


def printed_rule(printed, sealed_arms, mode, method, level_rank, benches=hr.BOTH_MODES):
    """Section G: q and outcome of the sealed rule predicted from printed Table 1 fractions alone."""
    u = {}
    for b in benches:
        p = printed[(b, mode, method)]
        u[b] = None if p == 0 else 1.0 - p / 100.0
    recs = {}
    for j in benches:
        q = qrule.choose_q([u[b] for b in benches if b != j], level_rank)
        sealed = sealed_arms[j]
        if q == qrule.FALLBACK:
            pred = "fallback"
            qd = None if sealed["q"] is None else math.inf
        else:
            uj = u[j]
            if uj is None:
                pred = "unsound"
            elif uj == 0 or uj < q:
                pred = "sound"
            elif uj > q:
                pred = "unsound"
            else:
                pred = "tied"
            qd = None if sealed["q"] is None else abs(q - sealed["q"])
        recs[j] = {"printed_percent": printed[(j, mode, method)], "u_printed": u[j],
                   "q_printed": None if q == qrule.FALLBACK else q, "q_sealed": sealed["q"],
                   "abs_q_difference": qd, "outcome_printed": pred, "outcome_sealed": sealed["outcome"],
                   "agree": pred == sealed["outcome"]}
    return recs
