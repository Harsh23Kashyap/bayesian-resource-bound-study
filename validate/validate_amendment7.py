"""Second implementation of AMENDMENT-7 (chain layout and draw retention of the released BayesWC draws).

Written from AMENDMENT-7.md, AMENDMENT-3.md, AMENDMENT-6.md and the released posterior samples. Nothing from src/
or scripts/ is imported. Cell loading and the size-path formulas come from validate/validate_hybrid.py; the input
digest, single-sequence ACF and Geyer ESS from validate/validate_amendment2.py; the sound masks and exact c* from
validate/validate_amendment3.py; the block scheme from validate/validate_amendment5.py; the AMENDMENT-6 fold
statistics and bootstrap loop from validate/validate_amendment6.py (all validator files). The chain labels, the
chain-stratified resampling, split R-hat, multi-chain ESS, Wilson intervals, retention range and survival rules
are written here.

Exact: draw counts, retention, chain and quarter tables, u, Wilson intervals, the 1,600-draw range, the layout
check, c* on chain and quarter subsets, BayesPC counts, the 56-count check and the survival table (from the
recorded intervals). Within stated tolerances: R-hat and ESS (floating point), and the L = 12 bootstrap intervals
from an independent RNG stream (seeds 2026121491 upward), compared by percentile position.

Usage: python validate/validate_amendment7.py <benchmark_suite> <run_name> <out.json> [--reps N] [--rules a7|a8]
--rules a8 applies the two validator fixes in AMENDMENT-8.md; the first record (a7) is kept as written.
"""
import argparse
import json
import math
import os
import sys
import time
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import validate_hybrid as vh  # noqa: E402
import validate_amendment2 as va2  # noqa: E402
import validate_amendment3 as va3  # noqa: E402
import validate_amendment5 as va5  # noqa: E402
import validate_amendment6 as va6  # noqa: E402
from prt import integrity  # noqa: E402

BOTH = list(vh.BOTH)
MODES = ("hybrid", "data_driven")
CELLS = [(b, m) for b in BOTH for m in MODES] + [(b, "data_driven") for b in vh.DD_ONLY]
CONFIGURED = 1600
VERSIONS = ("lead", "n1000")
A3V = {"lead": "asymptotic", "n1000": "n1000"}
SEALS = ("results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json")
SEED0 = 2026121490
Z = NormalDist().inv_cdf(0.975)
TOL_REL = 1e-9
TOL_DIAG = 1e-6        # R-hat and ESS: relative, floating-point order of summation only
TOL_POS = 4.0          # bootstrap endpoint: position in the validator's distribution within 4 SE plus 2 / R
RULES = {"rules": "a7"}  # "a8": AMENDMENT-8.md fixes (endpoint equality at 1e-9 relative, c* width ratio checked)


def close(a, b, tol=TOL_REL):
    if a is None or b is None or isinstance(a, (str, bool, list)) or isinstance(b, (str, bool, list)):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def close_list(a, b, tol=TOL_REL):
    if a is None or b is None:
        return a is None and b is None
    return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))


# chain labels (AMENDMENT-7 Definitions, written from the text)

def labels(M, kind):
    i = np.arange(M)
    r = M - 1 - i                      # Stan index (end) or kept rank (three), stored first = last
    nc = 4 if kind == "end" else 3
    return r % nc, r // nc, nc


def chain_positions(M, kind):
    ch, it, nc = labels(M, kind)
    return [np.nonzero(ch == c)[0][np.argsort(it[ch == c], kind="stable")] for c in range(nc)]


def quarter_positions(M):
    """4 contiguous quarters of the stored file, quarter c = stored i with floor(4 i / M) = c (stored order).
    The text fixes contiguity, not the rounding of unequal quarter sizes; floor(4 i / M) is the reading that
    matches the producer's per-quarter draw counts (391, 390, 391, 390 for M = 1,562; an array split would give
    391, 391, 390, 390). Split R-hat is unchanged by reversing the order inside each group."""
    q = (4 * np.arange(M)) // M
    return [np.nonzero(q == c)[0] for c in range(4)]


# diagnostics (Vehtari, Gelman, Simpson, Carpenter and Buerkner 2021)

_ND = NormalDist()


def avg_rank(x):
    o = np.argsort(x, kind="stable")
    r = np.empty(x.size)
    xs = x[o]
    start = 0
    for k in range(1, x.size + 1):
        if k == x.size or xs[k] != xs[start]:
            r[o[start:k]] = (start + 1 + k) / 2.0
            start = k
    return r


def zscale(x):
    S = x.size
    p = (avg_rank(x) - 3.0 / 8.0) / (S + 0.25)
    return np.array([_ND.inv_cdf(v) for v in p])


def split(groups):
    out = []
    for g in groups:
        h = g.size // 2
        out += [g[:h], g[g.size - h:]]
    return out


def rhat_basic(groups):
    n = min(g.size for g in groups)
    gs = [g[:n] for g in groups]
    W = np.mean([np.var(g, ddof=1) for g in gs])
    if W == 0:
        return None
    B = n * np.var([np.mean(g) for g in gs], ddof=1)
    return float(math.sqrt(((n - 1) / n * W + B / n) / W))


def rhat_rank(x, pos):
    """Rank-normalise over all M draws of the cell (folded: around the median of all M), then split each group
    into halves (the middle draw of an odd group is left out) and truncate the halves to the shortest one. With
    unequal chain lengths the text does not say whether ranks are taken before or after the split; ranks over all
    draws is the reading that matches the record (QuickSort hybrid 0.99985162; ranks after the split give 0.99985064)."""
    zb_all, zf_all = zscale(x), zscale(np.abs(x - np.median(x)))
    zb = split([zb_all[p] for p in pos])
    zf = split([zf_all[p] for p in pos])
    a, b = rhat_basic(zb), rhat_basic(zf)
    return None if a is None or b is None else max(a, b)


def rhat_plain(x, pos):
    return rhat_basic(split([x[p].astype(float) for p in pos]))


def autocov(g):
    n = g.size
    c = g - g.mean()
    f = np.fft.rfft(c, 2 * n)
    return np.fft.irfft(f * np.conj(f))[:n] / n


def ess_multi(groups):
    n = min(g.size for g in groups)
    gs = [g[:n].astype(float) for g in groups]
    m = len(gs)
    ac = np.array([autocov(g) for g in gs])
    means = np.array([g.mean() for g in gs])
    W = np.mean(ac[:, 0] * n / (n - 1))
    if W == 0:
        return None
    vplus = W * (n - 1) / n + (np.var(means, ddof=1) if m > 1 else 0.0)
    rho = 1.0 - (W - ac.mean(axis=0)) / vplus
    rho[0] = 1.0
    t = 0
    pairs = []
    while t + 1 < n:
        p = rho[t] + rho[t + 1]
        if p < 0:
            break
        pairs.append(p)
        t += 2
    for i in range(1, len(pairs)):
        pairs[i] = min(pairs[i], pairs[i - 1])
    tau = -1.0 + 2.0 * sum(pairs)
    return float(m * n / tau)


def wilson(p, n):
    den = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / den
    h = Z / den * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return [c - h, c + h]


def acf_lags(x):
    return [va2.acf(x, k) for k in range(1, 13)]


# cells

def cell_arrays(cells, b, m):
    c = cells[(b, m, "bayeswc")]["c"].astype(float)
    lead = c[vh.SPEC[b][1]]
    out = {"M": lead.size, "lead": lead, "ind": {}}
    if b in BOTH:
        tab = va3.draw_table(b, cells[(b, m, "bayeswc")]["c"])
        for v in VERSIONS:
            s, r, _ = tab[A3V[v]]
            out["ind"][f"S/{v}"] = s.astype(bool)
            out["ind"][f"F4/{v}"] = (s & (r <= 4.0)).astype(bool)
            out[f"tab/{v}"] = (s, r)
        out["log_rho"] = np.log(tab["n1000"][1])
    else:
        out["ind"]["S/lead"] = lead >= vh.SPEC[b][2]
        if b != "EvenSplitOddTail":
            # true worst-case cost at n = 1000 from the artifact's get_ground_truth_cost (utility/cost_evaluation.py):
            # BubbleSort n (n - 1); Round 2 ** trunc(log2(n + 1)) - 1
            T = 1000.0 * 999.0 if b == "BubbleSort" else float(2 ** math.trunc(math.log2(1001)) - 1)
            B = vh.predicted(b, c, 1000.0)
            rho = B / T
            out["log_rho"] = np.log(rho)
            sn = B >= T - 1e-9 * max(1.0, T)
            out["ind"]["S/n1000"] = sn
            out["ind"]["F4/lead"] = out["ind"]["S/lead"] & (rho <= 4.0)
            out["ind"]["F4/n1000"] = sn & (rho <= 4.0)
        else:
            out["ind"]["F4/lead"] = None
    return out


def cell_record(a, kind):
    M = a["M"]
    pos = chain_positions(M, kind)
    qpos = quarter_positions(M)
    rl = zscale(a["lead"])
    rec = {"draws": M, "dropped": CONFIGURED - M, "retention": M / CONFIGURED, "layout": kind, "chains": len(pos),
           "acf_rank_lead_stored_order": acf_lags(rl)}
    if "log_rho" in a:
        rec["acf_rank_log_rho_stored_order"] = acf_lags(zscale(a["log_rho"]))
    vars_ = {"lead_coef": a["lead"]}
    if "log_rho" in a:
        vars_["log_rho"] = a["log_rho"]
    rec["rhat"] = {k: rhat_rank(x, pos) for k, x in vars_.items()}
    rec["rhat_quarters"] = {k: rhat_rank(x, qpos) for k, x in vars_.items()}
    rec["ess_multi"] = {k: ess_multi(split([zscale(x)[p] for p in pos])) for k, x in vars_.items()}
    ind = {}
    for name, s in a["ind"].items():
        if s is None:
            continue
        k = int(s.sum())
        e = ess_multi(split([s[p] for p in pos]))
        r = {"count": k, "share": k / M, "rhat_split": rhat_plain(s, pos), "rhat_quarters": rhat_plain(s, qpos),
             "ess_multi": e, "ess_single_sequence_stored_order": va2.ess_geyer(s.astype(float)),
             "interval95_wilson_ess": wilson(k / M, e) if e is not None else wilson(k / M, M),
             "interval95_wilson_naive": wilson(k / M, M),
             "per_chain": [{"draws": int(p.size), "count": int(s[p].sum()), "share": float(s[p].mean())} for p in pos],
             "per_quarter": [{"draws": int(p.size), "count": int(s[p].sum()), "share": float(s[p].mean())} for p in qpos],
             "interval95_ess_note": "n = ESS" if e is not None else "constant indicator: n = M"}
        if name.startswith("S/"):   # u and the 1,600-draw range are defined on S only (AMENDMENT-7 Definitions)
            r.update({"over_configured_1600": [k / CONFIGURED, (k + CONFIGURED - M) / CONFIGURED], "u": 1 - k / M,
                      "u_per_chain": [1 - float(s[p].mean()) for p in pos],
                      "u_per_quarter": [1 - float(s[p].mean()) for p in qpos]})
        ind[name] = r
    rec["indicators"] = ind
    return rec, pos, qpos


def cstar_point(sh, rh, sd, rd):
    if sh.mean() < sd.mean():
        return math.inf
    jh, jd = va3.jumps(sh, rh), va3.jumps(sd, rd)
    return float(va3.cstar_weighted(jh, np.ones((1, jh.size)), np.array([float(sh.size)]),
                                    jd, np.ones((1, jd.size)), np.array([float(sd.size)]))[0])


def cstar_subsets(ah, ad, gh, gd):
    out = {}
    for v in VERSIONS:
        sh, rh = ah[f"tab/{v}"]
        sd, rd = ad[f"tab/{v}"]
        out[v] = {"all": cstar_point(sh, rh, sd, rd),
                  "per_chain": [cstar_point(sh[p], rh[p], sd[q], rd[q]) for p, q in zip(gh[0], gd[0])],
                  "per_quarter": [cstar_point(sh[p], rh[p], sd[q], rd[q]) for p, q in zip(gh[1], gd[1])]}
    return out


# chain-stratified bootstrap (AMENDMENT-7 C)

_BLOCK_INDEX = va5.block_index   # stored-order block scheme, kept before boot_c2 patches the module attribute


def strat_index(rng, pos, L, R):
    parts = []
    for p in pos:
        idx, _ = _BLOCK_INDEX(rng, p.size, L, R)
        parts.append(p[idx])
    return np.concatenate(parts, axis=1)


def boot_c1(ah, ad, ph, pd, L, R, seed):
    rng = np.random.default_rng(seed)
    Ih, Id = strat_index(rng, ph, L, R), strat_index(rng, pd, L, R)
    out = {}
    for v in VERSIONS:
        sh, rh = ah[f"tab/{v}"]
        sd, rd = ad[f"tab/{v}"]
        fh, fd = sh & (rh <= 4.0), sd & (rd <= 4.0)
        Sh, Sd, Fh, Fd = sh[Ih].mean(1), sd[Id].mean(1), fh[Ih].mean(1), fd[Id].mean(1)
        cs = np.empty(R)
        for a0 in range(0, R, 2000):
            sl = slice(a0, min(R, a0 + 2000))
            Wh = np.stack([np.bincount(r, minlength=sh.size) for r in Ih[sl]]).astype(float)
            Wd = np.stack([np.bincount(r, minlength=sd.size) for r in Id[sl]]).astype(float)
            c = va3.cstar_weighted(va3.jumps(sh, rh), Wh[:, sh], Wh.sum(1), va3.jumps(sd, rd), Wd[:, sd], Wd.sum(1))
            c[Sh[sl] < Sd[sl]] = np.inf
            cs[sl] = c
        out[v] = {"hybrid_S": Sh, "data_driven_S": Sd, "diff_S": Sh - Sd, "hybrid_F4": Fh, "data_driven_F4": Fd,
                  "diff_F4": Fh - Fd, "cstar": cs}
    return out


def boot_c2(cells, v, posmap, L, R, seed):
    """AMENDMENT-6 inner draws-only loop from the validator, with the chain-stratified index in place of the
    stored-order block index (keyed by draw count: under the main layout every cell with M draws has the same
    chain labels)."""
    orig = va5.block_index

    def patched(rng, M, L_, R_):
        return strat_index(rng, posmap[M], L_, R_), None

    va5.block_index = patched
    try:
        return va6.boot_config(cells, v, L, R, seed, 2000)
    finally:
        va5.block_index = orig


def position(arr, val):
    if isinstance(val, str):
        val = math.inf if val == "infinite" else math.nan
    a = arr[~np.isnan(arr)]
    return float(np.mean(a <= val)) if a.size else None


def pos_ok(p, target, R):
    if p is None:
        return False
    return abs(p - target) <= TOL_POS * math.sqrt(target * (1 - target) * 2 / R) + 2.0 / R


def bracket_ok(arr, val, target, R):
    """The producer's endpoint is an attained value of a discrete statistic: accept when the target probability
    lies between the validator's P(X < val) and P(X <= val), widened by TOL_POS standard errors plus 2 / R."""
    a = arr[~np.isnan(arr)]
    if RULES["rules"] == "a8" and math.isfinite(val):
        # Two programs can print the same jump point one unit apart in the last place.
        eps = 1e-9 * max(1.0, abs(val))
        lt, le = float(np.mean(a < val - eps)), float(np.mean(a <= val + eps))
    else:
        lt, le = float(np.mean(a < val)), float(np.mean(a <= val))
    tol = TOL_POS * math.sqrt(target * (1 - target) * 2 / R) + 2.0 / R
    return lt - tol <= target <= le + tol


def side(iv):
    if iv[0] > 0:
        return "above"
    if iv[1] < 0:
        return "below"
    return "contains 0"


def fin(x):
    return x not in ("infinite",) and not (isinstance(x, float) and math.isinf(x))


def survive_cstar(new, old):
    def st(iv):
        lo, hi = [math.inf if x == "infinite" else x for x in iv]
        return {"contains_1": lo <= 1.0 <= hi, "end_infinite": [math.isinf(lo), math.isinf(hi)]}
    return st(new) == st(old)


def width(iv):
    return iv[1] - iv[0]


# checks

def check_cells(prod, mine_cells, mine_alt):
    """Exact and floating-point comparison of every B_cells leaf."""
    bad_exact, bad_diag, n = [], [], 0
    pairs = [(k, prod["B_cells"].get(k), mine_cells[k]) for k in mine_cells]
    pairs.append(("Concat/hybrid (three)", prod.get("B_concat_hybrid_other_layout"), mine_alt))
    for key, p, m in pairs:
        if p is None:
            bad_exact.append((key, "missing"))
            continue
        for f in ("draws", "dropped", "retention", "layout", "chains"):
            n += 1
            if not close(p[f], m[f]):
                bad_exact.append((key, f, p[f], m[f]))
        for f in ("acf_rank_lead_stored_order", "acf_rank_log_rho_stored_order"):
            if f in m or f in p:
                n += 1
                if not close_list(p.get(f), m.get(f), 1e-9):
                    bad_exact.append((key, f))
        for f in ("rhat", "rhat_quarters", "ess_multi"):
            for k2 in set(p[f]) | set(m[f]):
                n += 1
                if not close(p[f].get(k2), m[f].get(k2), TOL_DIAG):
                    bad_diag.append((key, f, k2, p[f].get(k2), m[f].get(k2)))
        if set(p["indicators"]) != set(m["indicators"]):
            bad_exact.append((key, "indicator keys", sorted(p["indicators"]), sorted(m["indicators"])))
        for name in set(p["indicators"]) & set(m["indicators"]):
            pi, mi = p["indicators"][name], m["indicators"][name]
            n += 1
            if set(pi) != set(mi) or pi.get("interval95_ess_note") != mi.get("interval95_ess_note"):
                bad_exact.append((key, name, "field set or ESS note", sorted(set(pi) ^ set(mi))))
            for f in ("count", "share", "u", "over_configured_1600", "interval95_wilson_naive",
                      "u_per_chain", "u_per_quarter", "per_chain", "per_quarter"):
                if f not in mi and f not in pi:
                    continue
                n += 1
                a_, b_ = pi.get(f), mi.get(f)
                ok = (close_list(a_, b_) if f in ("over_configured_1600", "interval95_wilson_naive", "u_per_chain", "u_per_quarter")
                      else (a_ == b_ if f in ("per_chain", "per_quarter") and not
                            all(isinstance(x, dict) for x in (a_ or [])) else
                            (all(x["draws"] == y["draws"] and x["count"] == y["count"] and close(x["share"], y["share"])
                                 for x, y in zip(a_, b_)) and len(a_) == len(b_)) if f in ("per_chain", "per_quarter")
                            else close(a_, b_)))
                if not ok:
                    bad_exact.append((key, name, f))
            for f in ("rhat_split", "rhat_quarters", "ess_multi", "ess_single_sequence_stored_order"):
                n += 1
                if not close(pi.get(f), mi.get(f), TOL_DIAG):
                    bad_diag.append((key, name, f, pi.get(f), mi.get(f)))
            n += 1
            e = pi.get("ess_multi")
            want = wilson(pi["count"] / pi_draws(p), e if e is not None else pi_draws(p))
            if not close_list(pi.get("interval95_wilson_ess"), want, 1e-9):
                bad_exact.append((key, name, "interval95_wilson_ess"))
    return n, bad_exact, bad_diag


def pi_draws(p):
    return p["draws"]


def exact_part(prod, cells, a3rec, a6rec, root):
    """Everything compared exactly or at floating-point tolerance. Returns checks list."""
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})

    n_files, digest = va2.input_digest(root)
    add("input digest of the 153 released files equals the producer's",
        n_files == prod["input_files"] == 153 and digest == prod["input_sha256"], f"{n_files}, {digest[:16]}")

    arrs = {(b, m): cell_arrays(cells, b, m) for b, m in CELLS}
    mine, groups = {}, {}
    for k, a in arrs.items():
        r, pos, qpos = cell_record(a, "end")
        mine[f"{k[0]}/{k[1]}"] = r
        groups[k] = (pos, qpos)
    # A: layout check
    acf_c = mine["Concat/hybrid"]["acf_rank_lead_stored_order"]
    lag3 = all(acf_c[2] > acf_c[k - 1] for k in (1, 2, 4, 5, 6))
    main_kind = "three" if lag3 else "end"
    full = [k for k in CELLS if arrs[k]["M"] == CONFIGURED]
    lag4 = [f"{b}/{m}" for b, m in full
            if all(mine[f"{b}/{m}"]["acf_rank_lead_stored_order"][3] > mine[f"{b}/{m}"]["acf_rank_lead_stored_order"][j - 1]
                   for j in (1, 2, 3, 5, 6))]
    A = prod["A_layout_check"]
    add("A: cells with 1,600 draws, lag-4 cells, Concat hybrid rule and main layout recomputed",
        A["cells_with_1600_draws"] == len(full) and sorted(A["cells_1600_where_lag4_is_largest_of_lags_1_to_6"]) == sorted(lag4)
        and A["concat_hybrid_lag3_largest_of_1_2_4_5_6"] == lag3 and A["concat_hybrid_main_layout"] == main_kind,
        f"{len(full)} full cells; lag4 {lag4}; Concat lag3 largest {lag3}; layout {main_kind}")
    acf_bad = [k for k in mine if not close_list(A["acf_rank_lead"][k], mine[k]["acf_rank_lead_stored_order"], 1e-9)
               or not close_list(A["acf_rank_log_rho"][k], mine[k].get("acf_rank_log_rho_stored_order"), 1e-9)]
    add("A: rank-normalised ACF at lags 1 to 12, 17 cells, both variables", not acf_bad, acf_bad)
    alt_kind = "end" if main_kind == "three" else "three"
    if main_kind != "end":
        r, pos, qpos = cell_record(arrs[("Concat", "hybrid")], main_kind)
        mine["Concat/hybrid"], groups[("Concat", "hybrid")] = r, (pos, qpos)
    alt, apos, aq = cell_record(arrs[("Concat", "hybrid")], alt_kind)
    n, bad_exact, bad_diag = check_cells(prod, mine, alt)
    add("B: every exact leaf of 17 cells plus the other Concat hybrid layout (counts, shares, u, chain and quarter "
        "tables, retention, 1,600-draw range, Wilson intervals, layout)", not bad_exact, f"{n} leaves; {bad_exact[:6]}")
    add(f"B: split R-hat, quarter R-hat, multi-chain and single-sequence ESS within {TOL_DIAG} relative",
        not bad_diag, f"{len(bad_diag)} differ; {bad_diag[:6]}")
    # BayesPC counts
    bpc_bad = []
    for b in BOTH + vh.DD_ONLY:
        for m in (MODES if b in BOTH else ("data_driven",)):
            with open(os.path.join(root, b, "bin", m, "bayespc", "config.json")) as f:
                cfg = json.load(f)
            st = int(cells[(b, m, "bayespc")]["c"].shape[1])
            p = prod["bayespc_counts"].get(f"{b}/{m}", {})
            if p.get("stored") != st or p.get("configured_hmc_num_samples") != cfg["hmc_params"]["num_samples"]:
                bpc_bad.append((b, m))
    add("BayesPC stored and configured draw counts, 17 cells", not bpc_bad and len(prod["bayespc_counts"]) == 17, bpc_bad)
    # 56 counts against AMENDMENT-3
    bad3 = []
    for b in BOTH:
        pt = a3rec["cells"][f"{b}/bayeswc"]["point"]
        for v in VERSIONS:
            for m in MODES:
                c = mine[f"{b}/{m}"]["indicators"]
                if c[f"S/{v}"]["count"] != pt[A3V[v]]["counts"][m]["S"] or c[f"F4/{v}"]["count"] != pt[A3V[v]]["counts"][m]["F/4.0"]:
                    bad3.append((b, m, v))
    add("56 point S and F(4) counts equal the AMENDMENT-3 record", not bad3 and prod["B_check_against_amendment3"]["differences"] == 0, bad3)
    # c* subsets
    cs_bad = []
    for b in BOTH:
        mc = cstar_subsets(arrs[(b, "hybrid")], arrs[(b, "data_driven")], groups[(b, "hybrid")], groups[(b, "data_driven")])
        for v in VERSIONS:
            p = prod["B_cstar_subsets"][b][v]
            for f in ("all", "per_chain", "per_quarter"):
                pv = p[f] if isinstance(p[f], list) else [p[f]]
                mv = mc[v][f] if isinstance(mc[v][f], list) else [mc[v][f]]
                pv = [math.inf if x == "infinite" else x for x in pv]
                if not close_list(pv, mv):
                    cs_bad.append((b, v, f, pv, mv))
    add("c* on all draws, each chain and each quarter, 7 benchmarks x 2 versions", not cs_bad, cs_bad[:4])
    # summary maxima
    sm_bad = []
    for var in ("lead_coef", "log_rho"):
        vals = {k: r["rhat"].get(var) for k, r in mine.items() if r["rhat"].get(var) is not None}
        kq = max(vals, key=vals.get)
        p = prod["B_summary"][f"max_rhat/{var}"]
        if p["cell"] != kq or not close(p["value"], vals[kq], TOL_DIAG):
            sm_bad.append(var)
    for var in ("S/lead", "S/n1000", "F4/lead", "F4/n1000"):
        vals = {k: r["indicators"][var]["rhat_split"] for k, r in mine.items()
                if var in r["indicators"] and r["indicators"][var]["rhat_split"] is not None}
        kq = max(vals, key=vals.get)
        p = prod["B_summary"][f"max_rhat/{var}"]
        if p["cell"] != kq or p["cells_defined"] != len(vals) or not close(p["value"], vals[kq], TOL_DIAG):
            sm_bad.append(var)
    add("largest split R-hat per variable: cell, value and defined-cell count", not sm_bad, sm_bad)
    # survival table from the recorded intervals
    sv_bad, n_sv = [], 0
    for L in ("12", "6", "25"):
        for b in BOTH:
            for v in VERSIONS:
                old = a3rec["cells"][f"{b}/bayeswc"]["bootstrap"]["50"][A3V[v]]
                new = prod["C1_bootstrap"][L][b][v]
                row = prod["survival"]["C1"][L][f"{b}/{v}"]
                for q, o in (("diff_S", old["diff"]["S"]), ("diff_F4", old["diff"]["F/4.0"])):
                    n_sv += 1
                    if row[q]["survives"] != (side(new[q]) == side(o)) or not close(row[q]["width_ratio"], width(new[q]) / width(o)):
                        sv_bad.append((L, b, v, q))
                n_sv += 1
                if row["cstar"]["survives"] != survive_cstar(new["cstar"]["interval95"], old["cstar"]["interval95"]):
                    sv_bad.append((L, b, v, "cstar"))
                if RULES["rules"] == "a8":
                    ni, oi = new["cstar"]["interval95"], old["cstar"]["interval95"]
                    if all(isinstance(x, (int, float)) for x in ni + oi) and width(oi) > 0:
                        n_sv += 1
                        if not close(row["cstar"]["width_ratio"], width(ni) / width(oi)):
                            sv_bad.append((L, b, v, "cstar width ratio"))
    for key, oldkey in [("n1000/12", "n1000/50"), ("lead/12", "lead/50"), ("n1000/6", "n1000/50"),
                        ("n1000/25", "n1000/50"), ("n1000/12/concat_other_layout", "n1000/50")]:
        for name, _ in va6.sets():
            for t in ("Q", "K", "KK"):
                n_sv += 1
                old = a6rec["bootstrap"][oldkey][name][f"delta_{t}"]["inner_draws_only"]
                new = prod["C2_bootstrap"][key][name][f"delta_{t}"]
                row = prod["survival"]["C2"][key][f"{name}/delta_{t}"]
                if (row["survives"] != (side(new["interval95"]) == side(old["interval95"]))
                        or row["undefined_earlier"] != old["undefined"] or row["undefined_chain_aware"] != new["undefined"]
                        or new["defined"] + new["undefined"] != (prod["main_reps"] if key in ("n1000/12", "lead/12") else prod["sens_reps"])):
                    sv_bad.append((key, name, t))
    add("survival table: side, width ratio, c* status, undefined counts and replicate totals from the recorded "
        "intervals (blocks 12, 6, 25 and the other Concat layout)", not sv_bad, f"{n_sv} rows; {sv_bad[:6]}")
    surv12 = [prod["survival"]["C1"]["12"][f"{b}/{v}"][q]["survives"] for b in BOTH for v in VERSIONS for q in ("diff_S", "diff_F4", "cstar")]
    surv12 += [prod["survival"]["C2"][k][f"{name}/delta_{t}"]["survives"] for k in ("n1000/12", "lead/12")
               for name, _ in va6.sets() for t in ("Q", "K", "KK")]
    P = prod["primary"]
    add("primary: survive and compared counts at L = 12", P["compared"] == len(surv12) == 90 and P["survive"] == sum(surv12)
        and P["C1_compared"] == 42 and P["C2_compared"] == 48 and len(P["not_surviving"]) == len(surv12) - sum(surv12),
        f"{sum(surv12)} of {len(surv12)}")
    add("replicates, blocks and seed base as sealed (20,000 main, 10,000 sensitivity; L = 12, 6, 25; seeds from 2026121401)",
        prod["main_reps"] == 20000 and prod["sens_reps"] == 10000 and prod["block_main_iterations"] == 12
        and prod["block_sensitivity_iterations"] == [6, 25] and prod["seed_base"] == 2026121400, "")
    return checks, arrs, groups, mine, main_kind


def boot_part(prod, cells, arrs, groups, R):
    checks = []
    t0 = time.time()
    bad, n = [], 0
    seed = SEED0
    for b in BOTH:
        seed += 1
        bt = boot_c1(arrs[(b, "hybrid")], arrs[(b, "data_driven")], groups[(b, "hybrid")][0], groups[(b, "data_driven")][0], 12, R, seed)
        for v in VERSIONS:
            p = prod["C1_bootstrap"]["12"][b][v]
            for q in ("hybrid_S", "data_driven_S", "diff_S", "hybrid_F4", "data_driven_F4", "diff_F4"):
                for e, tgt in zip(p[q], (0.025, 0.975)):
                    n += 1
                    if not bracket_ok(bt[v][q], e, tgt, R):
                        bad.append((b, v, q, e, position(bt[v][q], e)))
            for e, tgt in zip(p["cstar"]["interval95"], (0.025, 0.975)):
                n += 1
                ev = math.inf if e == "infinite" else e
                if not bracket_ok(bt[v]["cstar"], ev, tgt, R):
                    bad.append((b, v, "cstar", e, position(bt[v]["cstar"], ev)))
            n += 1
            if (p["cstar"]["replicates_infinite"] > 0) != bool(np.isinf(bt[v]["cstar"]).any()) and \
                    not va6.share_ok(p["cstar"]["replicates_infinite"], p["replicates"], int(np.isinf(bt[v]["cstar"]).sum()), R):
                bad.append((b, v, "cstar replicates_infinite"))
    checks.append({"name": f"C1 at L = 12: 7 benchmarks x 2 versions x 7 intervals, producer endpoints inside the "
                           f"validator's own chain-stratified distribution ({R} replicates)",
                   "ok": not bad, "detail": f"{n} endpoints; {bad[:6]}; {time.time() - t0:.0f} s"})
    posmap = {}
    for b, m in [(b, m) for b in BOTH for m in MODES]:
        M = arrs[(b, m)]["M"]
        posmap[M] = groups[(b, m)][0]
    bad2, n2 = [], 0
    for v, key in (("n1000", "n1000/12"), ("lead", "lead/12")):
        seed += 1
        bc = boot_c2(cells, v, posmap, 12, R, seed)
        for name, _ in va6.sets():
            for t in ("Q", "K", "KK"):
                p = prod["C2_bootstrap"][key][name][f"delta_{t}"]
                arr = bc[name]["_arrays"][f"delta_{t}/inner_draws_only"]
                mine_und = bc[name][f"delta_{t}"]["inner_draws_only"]["undefined"]
                n2 += 1
                ok = va6.share_ok(p["undefined"], p["defined"] + p["undefined"], mine_und, R)
                for e, tgt in zip(p["interval95"], (0.025, 0.975)):
                    full = np.concatenate([arr, np.full(0, np.nan)])
                    ok = ok and pos_ok(position(full, e), tgt, arr.size)
                if not ok:
                    bad2.append((key, name, t, p["interval95"], bc[name][f"delta_{t}"]["inner_draws_only"]["interval95"],
                                 p["undefined"], mine_und))
    checks.append({"name": f"C2 at L = 12, versions n1000 and lead: 8 sets x 3 contrasts, endpoints by percentile "
                           f"position and undefined shares within 4 SE ({R} replicates)",
                   "ok": not bad2, "detail": f"{n2} intervals; {bad2[:4]}; {time.time() - t0:.0f} s"})
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--reps", type=int, default=10000)
    ap.add_argument("--rules", choices=("a7", "a8"), default="a7")
    a = ap.parse_args()
    RULES["rules"] = a.rules
    t0 = time.time()
    prod_path = os.path.join(PKG, "results", "amendment-7", a.run, "amendment7.json")
    with open(prod_path) as f:
        prod = json.load(f)
    with open(os.path.join(PKG, "results/amendment-3/main/amendment3.json")) as f:
        a3rec = json.load(f)
    with open(os.path.join(PKG, "results/amendment-6/main/amendment6.json")) as f:
        a6rec = json.load(f)
    cells, _ = vh.load_cells(a.root)
    n_files, digest = va2.input_digest(a.root)
    checks = []
    seal_probs = [p for s in SEALS for p in integrity.check_seal(PKG, s)]
    checks.append({"name": "6 seals intact (PROTOCOL, AMENDMENT-2, -3, -5, -6, -7)", "ok": not seal_probs, "detail": seal_probs})
    ex, arrs, groups, mine, kind = exact_part(prod, cells, a3rec, a6rec, a.root)
    checks += ex
    checks += boot_part(prod, cells, arrs, groups, a.reps)

    # planted corruptions: each must make at least one exact check fail
    def rejects(p_mut=None, cells_mut=None):
        cm = cells_mut if cells_mut is not None else cells
        ch, *_ = exact_part(p_mut if p_mut is not None else prod, cm, a3rec, a6rec, a.root)
        return not all(c["ok"] for c in ch)

    def cp(x):
        return json.loads(json.dumps(x))

    corr = []

    def plant(name, fn_prod=None, fn_cells=None):
        p = cp(prod) if fn_prod else None
        if fn_prod:
            fn_prod(p)
        c = None
        if fn_cells:
            c = {k: dict(v) for k, v in cells.items()}
            fn_cells(c)
        corr.append({"name": name, "rejected": bool(rejects(p, c))})

    def rev(c):
        k = ("QuickSort", "hybrid", "bayeswc")
        c[k]["c"] = c[k]["c"][:, ::-1].copy()

    def drop(c):
        k = ("ZAlgorithm", "hybrid", "bayeswc")
        c[k]["c"] = c[k]["c"][:, 1:].copy()

    def flip(c):
        a_, b_ = ("Concat", "hybrid", "bayeswc"), ("Concat", "data_driven", "bayeswc")
        c[a_], c[b_] = c[b_], c[a_]

    def score(c):
        k = ("MapAppend", "data_driven", "bayeswc")
        x = c[k]["c"].copy()
        j = int(np.argmax(x[vh.SPEC["MapAppend"][1]] >= vh.SPEC["MapAppend"][2]))
        x[vh.SPEC["MapAppend"][1], j] = 0.5
        c[k]["c"] = x

    def swap_two(c):
        k = ("InsertionSort2", "hybrid", "bayeswc")
        x = c[k]["c"].copy()
        x[:, [0, 1]] = x[:, [1, 0]]
        c[k]["c"] = x

    plant("reorder: QuickSort hybrid draws reversed in stored order", fn_cells=rev)
    plant("reorder: two adjacent InsertionSort2 hybrid draws swapped", fn_cells=swap_two)
    plant("membership: first stored ZAlgorithm hybrid draw removed", fn_cells=drop)
    plant("label flip: Concat hybrid and data-driven cells swapped", fn_cells=flip)
    plant("score change: one MapAppend data-driven leading coefficient set to 0.5", fn_cells=score)
    plant("record: QuickSort hybrid S/lead count + 1", fn_prod=lambda p: p["B_cells"]["QuickSort/hybrid"]["indicators"]["S/lead"].__setitem__("count", 1501))
    plant("record: Concat hybrid retention 1.0", fn_prod=lambda p: p["B_cells"]["Concat/hybrid"].__setitem__("retention", 1.0))
    plant("record: QuickSort hybrid per-chain counts permuted",
          fn_prod=lambda p: p["B_cells"]["QuickSort/hybrid"]["indicators"]["S/lead"].__setitem__(
              "per_chain", p["B_cells"]["QuickSort/hybrid"]["indicators"]["S/lead"]["per_chain"][::-1]))
    plant("record: ZAlgorithm hybrid split R-hat of lead_coef + 0.01",
          fn_prod=lambda p: p["B_cells"]["ZAlgorithm/hybrid"]["rhat"].__setitem__("lead_coef", p["B_cells"]["ZAlgorithm/hybrid"]["rhat"]["lead_coef"] + 0.01))
    plant("record: Concat hybrid main layout relabelled 'three'", fn_prod=lambda p: p["A_layout_check"].__setitem__("concat_hybrid_main_layout", "three"))
    plant("record: survival of QuickSort/lead diff_S flipped to false",
          fn_prod=lambda p: p["survival"]["C1"]["12"]["QuickSort/lead"]["diff_S"].__setitem__("survives", False))
    plant("record: primary survive 90 changed to 89", fn_prod=lambda p: p["primary"].__setitem__("survive", 89))
    plant("record: 1,600-draw range of Concat hybrid S/lead narrowed",
          fn_prod=lambda p: p["B_cells"]["Concat/hybrid"]["indicators"]["S/lead"].__setitem__("over_configured_1600", [0.8, 0.9]))
    plant("record: QuickSort c* per-quarter order reversed",
          fn_prod=lambda p: p["B_cstar_subsets"]["QuickSort"]["lead"].__setitem__("per_quarter", p["B_cstar_subsets"]["QuickSort"]["lead"]["per_quarter"][::-1]))

    plant("record: QuickSort lead C1 c* upper endpoint times 1.5 (interval changed, survival row not)",
          fn_prod=lambda p: p["C1_bootstrap"]["12"]["QuickSort"]["lead"]["cstar"].__setitem__(
              "interval95", [p["C1_bootstrap"]["12"]["QuickSort"]["lead"]["cstar"]["interval95"][0],
                             1.5 * p["C1_bootstrap"]["12"]["QuickSort"]["lead"]["cstar"]["interval95"][1]]))
    plant("record: input digest changed", fn_prod=lambda p: p.__setitem__("input_sha256", "0" * 64))

    passed = all(c["ok"] for c in checks) and all(c["rejected"] for c in corr)
    rec = {"validator": "validate/validate_amendment7.py", "amendment": "AMENDMENT-7.md",
           "inputs": {os.path.relpath(prod_path, PKG): va2_sha(prod_path)},
           "raw_inputs": {"root": os.path.relpath(a.root, PKG), "files": n_files, "input_digest": digest},
           "imports": ["validate/validate_hybrid.py", "validate/validate_amendment2.py", "validate/validate_amendment3.py",
                       "validate/validate_amendment5.py", "validate/validate_amendment6.py", "toolkit prt.integrity (seal check)"],
           "bootstrap_replicates_validator": a.reps, "seed0": SEED0, "main_layout": kind, "rules": a.rules,
           "tolerances": {"exact": f"relative {TOL_REL}", "rhat_ess": f"relative {TOL_DIAG}",
                          "bootstrap": f"endpoint position within {TOL_POS} SE plus 2 / R of 0.025 or 0.975, or inside the "
                                       "validator's 1.5th to 3.5th (96.5th to 98.5th) percentile for lattice-valued shares and c*"},
           "passed": bool(passed), "checks": checks, "corruption_tests": corr, "seconds": round(time.time() - t0, 1)}
    with integrity.open_new(a.out) as f:
        json.dump(rec, f, indent=1, default=str)
    for c in checks:
        print("PASS" if c["ok"] else "FAIL", c["name"], "|", c["detail"][:300])
    for c in corr:
        print("REJECTED" if c["rejected"] else "NOT REJECTED", c["name"])
    print("passed", passed, "seconds", rec["seconds"])
    sys.exit(0 if passed else 1)


def va2_sha(path):
    return vh.sha(path)


if __name__ == "__main__":
    main()
