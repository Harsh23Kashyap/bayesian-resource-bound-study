"""Second implementation of AMENDMENT-6 (delete-one-benchmark influence of the AMENDMENT-5 regret contrast).

Written from AMENDMENT-6.md, AMENDMENT-5.md, PROTOCOL.md and the released posterior samples. Nothing from src/ or
scripts/ is imported. Cell loading and the size-path formulas come from validate/validate_hybrid.py; the input
digest and leaf walker from validate/validate_amendment2.py; the block resampling scheme and the exact rank from
validate/validate_amendment5.py (all three are validator files).

Point values, fold records, small-sample tests, the m change under the leading-coefficient order and the
influence table are recomputed exactly. Bootstrap intervals, defined-replicate shares and histograms come from an
independent RNG stream (seeds 2026121391 upward) and are compared within the Monte Carlo tolerances in TOL,
fixed before the comparison was run.

Usage: python validate/validate_amendment6.py <benchmark_suite> <run_name> <out.json> [--main-reps N --sens-reps N]
"""
import argparse
import copy
import hashlib
import json
import math
import os
import sys
import time
from fractions import Fraction
from itertools import product

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import validate_hybrid as vh  # noqa: E402
import validate_amendment2 as va2  # noqa: E402
import validate_amendment5 as va5  # noqa: E402
from prt import integrity  # noqa: E402

BOTH = list(vh.BOTH)
MODES = ("hybrid", "data_driven")
VERSIONS = ("n1000", "lead")
RULES = ("Q", "K")
SEED0 = 2026121390
SEALS = ("results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json")
TOL_REL = 1e-9
TOL = {"endpoint_sd": 4.0,   # producer endpoint must sit at the validator's 2.5th or 97.5th percentile within
                             # 4 combined standard errors (probability units) plus 2 / R
       "share_sd": 4.0}      # undefined shares, below/above-0 shares and histogram shares: 4 combined SE plus 2 / R


def close(a, b, tol=TOL_REL):
    if a is None or b is None or isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def sets():
    yield "all", list(BOTH)
    for d in BOTH:
        yield f"drop:{d}", [b for b in BOTH if b != d]


# cells

def draw_arrays(b, c):
    T = float(vh.truth(b, 1000))
    rho = vh.predicted(b, c.astype(float), 1000) / T
    lead = c[vh.SPEC[b][1]].astype(float)
    return {"T": T, "rho": rho, "lead": lead, "tol": 1e-9 * max(1.0, T),
            "sound": {"n1000": rho * T >= T - 1e-9 * max(1.0, T), "lead": lead >= vh.SPEC[b][2]}}


def safe(a, s):
    return bool(s * a["T"] >= a["T"] - a["tol"])


def sorted_cell(a, v):
    key = a["rho"] if v == "n1000" else a["lead"]
    o = np.argsort(key, kind="stable")
    s, r = a["sound"][v][o], a["rho"][o]
    M, k = s.size, int(np.sum(~a["sound"][v]))
    assert not s[:k].any() and s[k:].all(), "sound draws do not form the top of the order"
    m = float(np.min(r[s])) if k < M else None
    if v == "n1000" and m is not None:
        assert m == float(r[k])
    return {"r": r, "M": M, "k": k, "uf": Fraction(k, M), "u": k / M, "m": m,
            "med": float(r[va5.rank_of(Fraction(1, 2), M)])}


def fold_point(arrs, sc, S):
    per = {}
    for h in S:
        rec = {}
        for mode in MODES:
            x, a = sc[(h, mode)], arrs[(h, mode)]
            train = [sc[(o, mode)] for o in S if o != h]
            qf = max(o["uf"] for o in train)
            sQ = float(x["r"][va5.rank_of(qf, x["M"])])
            kfac = max(1.0 / o["med"] for o in train)
            sK = kfac * x["med"]
            m = x["m"]
            rec[mode] = {"q": float(qf), "kfac": kfac, "s_Q": sQ, "s_K": sK, "m": m,
                         "R_Q": math.log(sQ / m) if m else None, "R_K": math.log(sK / m) if m else None,
                         "safe_Q": safe(a, sQ), "safe_K": safe(a, sK), "slack_Q": math.log(sQ), "slack_K": math.log(sK)}
        per[h] = rec
    n = len(S)
    L = {f"{mode}/{r}": [abs(per[h][mode][f"R_{r}"]) for h in S] for mode in MODES for r in RULES}
    diff = {"Q": {h: abs(per[h]["hybrid"]["R_Q"]) - abs(per[h]["data_driven"]["R_Q"]) for h in S},
            "K": {h: abs(per[h]["hybrid"]["R_Q"]) - abs(per[h]["data_driven"]["R_K"]) for h in S},
            "KK": {h: abs(per[h]["hybrid"]["R_K"]) - abs(per[h]["data_driven"]["R_K"]) for h in S}}
    slack = {}
    for mode in MODES:
        for r in RULES:
            vals = [per[h][mode][f"slack_{r}"] for h in S]
            slack[f"{mode}/{r}"] = {"mean": sum(vals) / n, "min": min(vals), "max": max(vals)}
    return {"benchmarks": list(S), "mean_L": {k: sum(v) / n for k, v in L.items()},
            "delta": {t: sum(diff[t].values()) / n for t in diff}, "per_benchmark_diff": diff,
            "safe_of_n": {f"{mode}/{r}": sum(per[h][mode][f"safe_{r}"] for h in S) for mode in MODES for r in RULES},
            "slack": slack, "per_benchmark": per}


def recompute_point(cells):
    arrs = {(b, mode): draw_arrays(b, cells[(b, mode, "bayeswc")]["c"]) for b in BOTH for mode in MODES}
    out = {}
    for v in VERSIONS:
        sc = {key: sorted_cell(a, v) for key, a in arrs.items()}
        out[v] = {"folds": {name: fold_point(arrs, sc, S) for name, S in sets()},
                  "cells": {f"{b}/{mode}": {"draws": sc[(b, mode)]["M"], "u": sc[(b, mode)]["u"], "m": sc[(b, mode)]["m"],
                                            "median_rho": sc[(b, mode)]["med"]} for b in BOTH for mode in MODES}}
    return out


# small-sample tests (C)

def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b), continued fraction (modified Lentz)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x > (a + 1) / (a + b + 2):
        return 1.0 - betainc(b, a, 1 - x)
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    f = d
    for m in range(1, 1000):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                    -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            f *= c * d
        if abs(c * d - 1.0) < 1e-16:
            break
    return math.exp(lbt) * f / a


def t_two_sided(t, df):
    return betainc(df / 2, 0.5, df / (df + t * t))


def t_crit(df, alpha=0.05):
    lo, hi = 0.0, 100.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_two_sided(mid, df) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def avg_ranks(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    rk = [0.0] * len(x)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            rk[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def small_sample(vals):
    n = len(vals)
    mean = sum(vals) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1))
    t = mean / (sd / math.sqrt(n))
    tc = t_crit(n - 1)
    nz = [v for v in vals if v != 0]
    rk = avg_ranks([abs(v) for v in nz])
    wplus = sum(r for r, v in zip(rk, nz) if v > 0)
    dist = [sum(r for r, sgn in zip(rk, signs) if sgn) for signs in product((0, 1), repeat=len(nz))]
    N = len(dist)
    pw = min(1.0, 2 * min(sum(w <= wplus + 1e-12 for w in dist), sum(w >= wplus - 1e-12 for w in dist)) / N)
    pos, neg = sum(v > 0 for v in nz), sum(v < 0 for v in nz)
    nn = pos + neg
    tail = sum(math.comb(nn, i) for i in range(min(pos, neg) + 1)) / 2 ** nn
    return {"values": list(vals),
            "t": {"n": n, "mean": mean, "sd": sd, "t": t, "df": n - 1, "p_two_sided": t_two_sided(t, n - 1),
                  "interval95": [mean - tc * sd / math.sqrt(n), mean + tc * sd / math.sqrt(n)], "t_crit": tc},
            "wilcoxon": {"n_nonzero": len(nz), "W_plus": wplus, "p_two_sided_exact": pw},
            "sign": {"positive": pos, "negative": neg, "p_two_sided_exact": min(1.0, 2 * tail)}}


# bootstrap (D)

def boot_cells(arrs, v, L, R, rng):
    res = {}
    for key, a in arrs.items():
        M = a["rho"].size
        idx, _ = va5.block_index(rng, M, L, R)
        okey = (a["rho"] if v == "n1000" else a["lead"])[idx]
        sidx = np.take_along_axis(idx, np.argsort(okey, axis=1, kind="stable"), axis=1)
        s = a["sound"][v][sidx]
        r = a["rho"][sidx]
        k = M - s.sum(axis=1)
        has = k < M
        m = np.where(has, np.min(np.where(s, r, np.inf), axis=1), np.nan)
        med = r[:, va5.rank_of(Fraction(1, 2), M)]
        res[key] = {"r": r, "M": M, "k": k, "u": k / M, "m": m, "med": med, "has": has}
    return res


def boot_config(cells, v, L, R, seed, chunk):
    rng = np.random.default_rng(seed)
    arrs = {(b, mode): draw_arrays(b, cells[(b, mode, "bayeswc")]["c"]) for b in BOTH for mode in MODES}
    allsets = list(sets())
    acc = {name: {"diff": {t: np.full((R, len(S)), np.nan) for t in ("Q", "K", "KK")},
                  "L": {f"{mode}/{r}": np.full((R, len(S)), np.nan) for mode in MODES for r in RULES},
                  "slack": {f"{mode}/{r}": np.zeros((R, len(S))) for mode in MODES for r in RULES},
                  "safe": {f"{mode}/{r}": np.zeros(R, int) for mode in MODES for r in RULES},
                  "nosound": np.zeros(R, int)} for name, S in allsets}
    picks = {name: rng.integers(0, len(S), size=(R, len(S))) for name, S in allsets}
    for c0 in range(0, R, chunk):
        Rc = min(chunk, R - c0)
        rows = np.arange(Rc)
        bc = boot_cells(arrs, v, L, Rc, rng)
        for name, S in allsets:
            A = acc[name]
            for j, h in enumerate(S):
                Lh = {}
                for mode in MODES:
                    x, a = bc[(h, mode)], arrs[(h, mode)]
                    train = [bc[(o, mode)] for o in S if o != h]
                    arg = np.argmax(np.stack([o["u"] for o in train]), axis=0)
                    kn = np.stack([o["k"] for o in train])[arg, rows]
                    kd = np.array([o["M"] for o in train])[arg]
                    iq = np.minimum(-(-kn * x["M"] // kd), x["M"] - 1)
                    sQ = x["r"][rows, iq]
                    sK = np.max(np.stack([1.0 / o["med"] for o in train]), axis=0) * x["med"]
                    for r, s in (("Q", sQ), ("K", sK)):
                        Lh[(mode, r)] = np.abs(np.log(s / x["m"]))     # nan where no sound draw
                        A["L"][f"{mode}/{r}"][c0:c0 + Rc, j] = Lh[(mode, r)]
                        A["slack"][f"{mode}/{r}"][c0:c0 + Rc, j] = np.log(s)
                        A["safe"][f"{mode}/{r}"][c0:c0 + Rc] += (s * a["T"] >= a["T"] - a["tol"])
                    A["nosound"][c0:c0 + Rc] += ~x["has"]
                A["diff"]["Q"][c0:c0 + Rc, j] = Lh[("hybrid", "Q")] - Lh[("data_driven", "Q")]
                A["diff"]["K"][c0:c0 + Rc, j] = Lh[("hybrid", "Q")] - Lh[("data_driven", "K")]
                A["diff"]["KK"][c0:c0 + Rc, j] = Lh[("hybrid", "K")] - Lh[("data_driven", "K")]
    out = {}
    for name, S in allsets:
        A = acc[name]
        o = {"replicates": R, "_arrays": {}}
        for t in ("Q", "K", "KK"):
            inner = A["diff"][t].mean(axis=1)
            full = np.take_along_axis(A["diff"][t], picks[name], axis=1).mean(axis=1)
            o[f"delta_{t}"] = {"inner_draws_only": summ(inner), "full_benchmarks_resampled": summ(full)}
            o["_arrays"][f"delta_{t}/inner_draws_only"] = inner[~np.isnan(inner)]
            o["_arrays"][f"delta_{t}/full_benchmarks_resampled"] = full[~np.isnan(full)]
        o["mean_L"], o["mean_slack"] = {}, {}
        for k in A["L"]:
            x = A["L"][k].mean(axis=1)
            o["mean_L"][k] = summ(x)
            o["_arrays"][f"mean_L/{k}"] = x[~np.isnan(x)]
            y = A["slack"][k].mean(axis=1)
            o["mean_slack"][k] = summ(y)
            o["_arrays"][f"mean_slack/{k}"] = y
        o["safe_histogram"] = {k: hist(A["safe"][k]) for k in A["safe"]}
        o["no_sound_cells_histogram"] = hist(A["nosound"])
        if name == "all":
            o["per_benchmark"] = {t: {h: summ(A["diff"][t][:, j]) for j, h in enumerate(S)} for t in ("Q", "K", "KK")}
            for t in ("Q", "K", "KK"):
                for j, h in enumerate(S):
                    x = A["diff"][t][:, j]
                    o["_arrays"][f"per_benchmark/{t}/{h}"] = x[~np.isnan(x)]
        out[name] = o
    return out


def summ(x):
    d = x[~np.isnan(x)]
    return {"defined": int(d.size), "undefined": int(x.size - d.size),
            "interval95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))] if d.size else None,
            "replicates_below_0": int(np.sum(d < 0)), "replicates_above_0": int(np.sum(d > 0))}


def hist(v):
    u, c = np.unique(v, return_counts=True)
    return {str(int(a)): int(b) for a, b in zip(u, c)}


def seq_digest(cells):
    h = hashlib.sha256()
    for b in BOTH:
        for mode in MODES:
            c = np.ascontiguousarray(cells[(b, mode, "bayeswc")]["c"], dtype=float)
            h.update(f"{b}/{mode}/{c.shape}".encode())
            h.update(c.tobytes())
    return h.hexdigest()


# checks

def lookup(e, path):
    parts = path.split("/")
    if parts[0] in ("mean_L", "mean_slack"):
        return (e.get(parts[0]) or {}).get("/".join(parts[1:]))
    if parts[0] == "per_benchmark":
        return ((e.get("per_benchmark") or {}).get(parts[1]) or {}).get(parts[2])
    return (e.get(parts[0]) or {}).get(parts[1])


def share_ok(ca, Ra, cb, Rb):
    sa, sb = ca / max(Ra, 1), cb / max(Rb, 1)
    s_ = min(max((sa + sb) / 2, 1.0 / min(Ra, Rb)), 0.5)
    return abs(sa - sb) <= TOL["share_sd"] * math.sqrt(s_ * (1 - s_) * (1 / max(Ra, 1) + 1 / max(Rb, 1))) + 2.0 / min(Ra, Rb)


def run_checks(prod, mine, boot, extra):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("input digest of the 153 released files equals the producer's",
        (prod.get("input_files"), prod.get("input_sha256")) == extra["digest"], f"{extra['digest'][0]} files, {extra['digest'][1][:16]}")
    add("analysed draw sequences equal a fresh read of the released files, in stored order (14 BayesWC cells)",
        mine["seq_digest"] == extra["seq_digest"], mine["seq_digest"][:16])
    add("5 seals intact (PROTOCOL, AMENDMENT-2, -3, -5, -6)", not extra["seal_problems"], "; ".join(extra["seal_problems"])[:300])
    add("every stored BayesWC bound at n = 1000 is positive (14 cells)", extra["positive"], "")
    add("replicate counts, blocks, seeds and benchmark list as sealed (100,000 main, 20,000 sensitivity; blocks 50, 25, 100; seeds from 2026121301)",
        prod.get("main_reps") == 100000 and prod.get("sens_reps") == 20000 and prod.get("blocks") == [50, 25, 100]
        and prod.get("seed_base") == 2026121300 and prod.get("benchmarks") == BOTH and prod.get("method") == "bayeswc", "")

    pl, ml = dict(va2.leaves(prod.get("point", {}))), dict(va2.leaves(mine["point"]))
    keys_ok = set(pl) == set(ml)
    bad = [k for k in ml if k in pl and not close(pl[k], ml[k])]
    add("point values: every leaf of both versions (8 evaluation sets, 14 cells) recomputed exactly",
        keys_ok and not bad, f"{len(ml)} leaves, {len(bad)} differ, key sets equal {keys_ok}; first {bad[:3]}")

    a5 = extra["a5"]["point"]
    ref, allf = a5["bayeswc/n1000"], mine["point"]["n1000"]["folds"]["all"]
    bad = []
    for b in BOTH:
        for mode in MODES:
            r, x = ref["per_benchmark"][b][mode], allf["per_benchmark"][b][mode]
            for k5, k6 in (("m", "m"), ("q", "q"), ("s_Q", "s_Q"), ("s_K", "s_K"), ("R_Q", "R_Q"), ("R_K", "R_K"), ("kfac", "kfac"),
                           ("sound_Q", "safe_Q"), ("sound_K", "safe_K")):
                if not close(r[k5], x[k6], 1e-12):
                    bad.append(f"{b}/{mode}/{k6}")
    s = ref["summary"]
    for a_, b_ in ((s["delta_Q"], allf["delta"]["Q"]), (s["delta_K"], allf["delta"]["K"]),
                   (s["mean_LQ_hybrid"], allf["mean_L"]["hybrid/Q"]), (s["mean_LQ_data_driven"], allf["mean_L"]["data_driven/Q"]),
                   (s["mean_LK_data_driven"], allf["mean_L"]["data_driven/K"])):
        if not close(a_, b_, 1e-12):
            bad.append("summary")
    add("n = 1000, all 7: recomputed values equal the AMENDMENT-5 record (m, q, both rules, R, soundness, Delta_Q, Delta_K, mean L)",
        not bad and prod.get("check_against_amendment5", {}).get("differences") == 0, f"{len(bad)} differ {bad[:4]}; Delta_Q {allf['delta']['Q']:.6f}")

    lm = prod.get("lead_m_change", {})
    bad = [k for k in mine["point"]["lead"]["cells"]
           if not (close(lm.get(k, {}).get("amendment5_m_rank_k"), a5["bayeswc/lead"]["per_benchmark"][k.split("/")[0]][k.split("/")[1]]["m"])
                   and close(lm.get(k, {}).get("amendment6_m_min_sound"), mine["point"]["lead"]["cells"][k]["m"]))]
    changed = sum(not close(lm[k]["amendment5_m_rank_k"], lm[k]["amendment6_m_min_sound"]) for k in lm) if not bad else -1
    add("leading-coefficient m: AMENDMENT-5 value and the smallest rho among coefficient-sound draws, 14 cells",
        not bad and len(lm) == 14, f"{changed} of 14 cells change m; {bad[:3]}")

    sst = prod.get("small_sample_tests", {})
    bad = []
    for v, ts in (("n1000", ("Q", "K", "KK")), ("lead", ("Q",))):
        diffs = mine["point"][v]["folds"]["all"]["per_benchmark_diff"]
        for t in ts:
            mt = small_sample([diffs[t][b] for b in BOTH])
            pt_, mt_ = dict(va2.leaves(sst.get(f"{v}/delta_{t}", {}))), dict(va2.leaves(mt))
            if set(pt_) != set(mt_) or any(not close(pt_[k], mt_[k]) for k in mt_):
                bad.append(f"{v}/delta_{t}")
    add("small-sample tests (t with 6 df, exact Wilcoxon over 128 sign patterns, exact sign test) recomputed for 4 contrasts",
        not bad and len(sst) == 4, f"{bad}; n1000 dQ t p {small_sample([mine['point']['n1000']['folds']['all']['per_benchmark_diff']['Q'][b] for b in BOTH])['t']['p_two_sided']:.4f}")

    # influence table identities
    tab = prod.get("influence_table", [])
    pb = prod.get("bootstrap", {})
    bad = []
    names = [n for n, _ in sets()]
    if [r.get("set") for r in tab] != names:
        bad.append("set order")
    for row in tab:
        n_ = row.get("set")
        p, pl_ = mine["point"]["n1000"]["folds"].get(n_), mine["point"]["lead"]["folds"].get(n_)
        bm, bl = pb.get("n1000/50", {}).get(n_, {}), pb.get("lead/50", {}).get(n_, {})
        if p is None:
            bad.append(n_)
            continue
        want = {"benchmarks": len(p["benchmarks"]), "delta_Q": p["delta"]["Q"], "delta_K": p["delta"]["K"], "delta_KK": p["delta"]["KK"],
                "mean_L": p["mean_L"], "safe_of_n": p["safe_of_n"], "mean_slack": {k: v["mean"] for k, v in p["slack"].items()},
                "lead_delta_Q": pl_["delta"]["Q"],
                "delta_Q_inner95": bm.get("delta_Q", {}).get("inner_draws_only", {}).get("interval95"),
                "delta_Q_full95_sensitivity": bm.get("delta_Q", {}).get("full_benchmarks_resampled", {}).get("interval95"),
                "undefined_replicates": bm.get("delta_Q", {}).get("inner_draws_only", {}).get("undefined"),
                "delta_K_inner95": bm.get("delta_K", {}).get("inner_draws_only", {}).get("interval95"),
                "delta_KK_inner95": bm.get("delta_KK", {}).get("inner_draws_only", {}).get("interval95"),
                "lead_delta_Q_inner95": bl.get("delta_Q", {}).get("inner_draws_only", {}).get("interval95")}
        wl, rl = dict(va2.leaves(want)), dict(va2.leaves({k: row.get(k) for k in want}))
        if set(row) - set(want) - {"set"} or any(not close(wl[k], rl.get(k)) for k in wl):
            bad.append(n_)
    add("influence table: 8 rows in set order, every field equal to the recomputed point values and the producer's bootstrap entries",
        not bad and len(tab) == 8, f"{bad}")

    # bootstrap internal identities (exact, on the producer's record)
    bad = []
    for cname in ("n1000/50", "n1000/25", "n1000/100", "lead/50"):
        R = prod.get("main_reps") if cname == "n1000/50" else prod.get("sens_reps")
        for n_, S in sets():
            e = pb.get(cname, {}).get(n_, {})
            try:
                ns = e["no_sound_cells_histogram"]
                und = R - ns.get("0", 0)
                ok = e["replicates"] == R and sum(ns.values()) == R
                for t in ("Q", "K", "KK"):
                    i_, f_ = e[f"delta_{t}"]["inner_draws_only"], e[f"delta_{t}"]["full_benchmarks_resampled"]
                    ok &= i_["undefined"] == und and i_["defined"] + i_["undefined"] == R and f_["defined"] + f_["undefined"] == R
                    ok &= f_["undefined"] <= i_["undefined"]
                    ok &= i_["replicates_below_0"] + i_["replicates_above_0"] <= i_["defined"]
                for k in e["mean_L"]:
                    ok &= e["mean_L"][k]["undefined"] <= und and e["mean_slack"][k]["undefined"] == 0
                    ok &= sum(e["safe_histogram"][k].values()) == R and max(int(x) for x in e["safe_histogram"][k]) <= len(S)
                if not ok:
                    bad.append(f"{cname} {n_}")
            except (KeyError, TypeError, ValueError) as ex:
                bad.append(f"{cname} {n_} {type(ex).__name__}")
    add("bootstrap identities: delta undefined = replicates with a no-sound cell in the set; full undefined <= inner; counts sum to R; slack always defined",
        not bad, f"{bad[:4]}")

    # bootstrap against the independent stream
    for cname in ("n1000/50", "n1000/25", "n1000/100", "lead/50"):
        P, Mi = pb.get(cname, {}), boot[cname]
        fails, worst_f, n_iv = [], 0.0, 0
        for n_, S in sets():
            pe, me = P.get(n_, {}), Mi[n_]
            if pe.get("replicates") != me["replicates"]:
                fails.append(f"{n_} replicates")
                continue
            for path, arr in me["_arrays"].items():
                pi, mi = lookup(pe, path), lookup(me, path)
                if not pi:
                    fails.append(f"{n_} {path} missing")
                    continue
                Rp, Rm = pi["defined"] + pi["undefined"], mi["defined"] + mi["undefined"]
                if not share_ok(pi["undefined"], Rp, mi["undefined"], Rm):
                    fails.append(f"{n_} {path} undefined {pi['undefined']} of {Rp} vs {mi['undefined']} of {Rm}")
                for side in ("replicates_below_0", "replicates_above_0"):
                    if not share_ok(pi[side], max(pi["defined"], 1), mi[side], max(mi["defined"], 1)):
                        fails.append(f"{n_} {path} {side} {pi[side]} vs {mi[side]}")
                iv = pi.get("interval95")
                if iv is None or mi["interval95"] is None:
                    if (iv is None) != (mi["interval95"] is None):
                        fails.append(f"{n_} {path} interval presence")
                    continue
                n_iv += 1
                delta = TOL["endpoint_sd"] * math.sqrt(0.025 * 0.975 * (1 / max(pi["defined"], 1) + 1 / arr.size)) + 2.0 / arr.size
                for v_, target in zip(iv, (0.025, 0.975)):
                    lo, hi = float(np.mean(arr < v_)), float(np.mean(arr <= v_))
                    off = 0.0 if lo <= target <= hi else min(abs(lo - target), abs(hi - target))
                    worst_f = max(worst_f, off)
                    if off > delta:
                        fails.append(f"{n_} {path} endpoint {v_:.4f} at validator percentile {100 * lo:.2f} to {100 * hi:.2f}")
            for hk in ("safe_histogram",):
                for k in me[hk]:
                    ph, mh = pe.get(hk, {}).get(k, {}), me[hk][k]
                    for c in set(ph) | set(mh):
                        if not share_ok(ph.get(c, 0), pe["replicates"], mh.get(c, 0), me["replicates"]):
                            fails.append(f"{n_} {hk} {k}[{c}] {ph.get(c, 0)} vs {mh.get(c, 0)}")
            ph, mh = pe.get("no_sound_cells_histogram", {}), me["no_sound_cells_histogram"]
            for c in set(ph) | set(mh):
                if not share_ok(ph.get(c, 0), pe["replicates"], mh.get(c, 0), me["replicates"]):
                    fails.append(f"{n_} no_sound[{c}] {ph.get(c, 0)} vs {mh.get(c, 0)}")
        add(f"bootstrap {cname}: every interval, undefined share, sign share and histogram of the 8 sets within Monte Carlo tolerance",
            not fails, f"{n_iv} intervals; largest percentile offset {worst_f:.4f}; {fails[:4]}")
    return checks


# corruption tests

def corruption_tests(prod, mine, boot, extra, cells):
    tests = []

    def out(name, mutate):
        p = copy.deepcopy(prod)
        mutate(p)
        failed = [c["name"] for c in run_checks(p, mine, boot, extra) if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:3]})

    def raw(name, mutate):
        cc = {k: {**v, "c": v["c"].copy()} for k, v in cells.items()}
        mutate(cc)
        try:
            m2 = {"point": recompute_point(cc), "seq_digest": seq_digest(cc)}
            failed = [c["name"] for c in run_checks(prod, m2, boot, extra) if not c["ok"]]
        except AssertionError as e:
            failed = [f"assertion: {e}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:3]})

    F = lambda p, v="n1000", s="drop:Concat": p["point"][v]["folds"][s]  # noqa: E731
    out("reorder: QuickSort and QuickSelect records swapped in the drop-Concat fold",
        lambda p: F(p)["per_benchmark"].update(QuickSort=F(p)["per_benchmark"]["QuickSelect"], QuickSelect=F(p)["per_benchmark"]["QuickSort"]))
    out("reorder: influence table rows reversed", lambda p: p["influence_table"].reverse())
    out("reorder: small-sample values list reversed (n1000 delta_Q)", lambda p: p["small_sample_tests"]["n1000/delta_Q"]["values"].reverse())
    out("score change: drop-QuickSelect Delta_Q + 0.01", lambda p: F(p, s="drop:QuickSelect")["delta"].__setitem__("Q", F(p, s="drop:QuickSelect")["delta"]["Q"] + 0.01))
    out("score change: drop-Concat draws-only interval upper end moved to 0.05",
        lambda p: p["bootstrap"]["n1000/50"]["drop:Concat"]["delta_Q"]["inner_draws_only"].__setitem__(
            "interval95", [p["bootstrap"]["n1000/50"]["drop:Concat"]["delta_Q"]["inner_draws_only"]["interval95"][0], 0.05]))
    out("score change: t-test p of n1000 delta_Q set to 0.03", lambda p: p["small_sample_tests"]["n1000/delta_Q"]["t"].__setitem__("p_two_sided", 0.03))
    out("score change: lead m of Concat hybrid restored to the AMENDMENT-5 rank-k value",
        lambda p: p["point"]["lead"]["cells"]["Concat/hybrid"].__setitem__("m", p["lead_m_change"]["Concat/hybrid"]["amendment5_m_rank_k"]))
    out("score change: undefined replicates of the full set halved",
        lambda p: p["bootstrap"]["n1000/50"]["all"]["delta_Q"]["inner_draws_only"].update(
            undefined=p["bootstrap"]["n1000/50"]["all"]["delta_Q"]["inner_draws_only"]["undefined"] // 2))
    out("membership change: ZAlgorithm dropped from the drop-MapAppend fold", lambda p: F(p, s="drop:MapAppend")["per_benchmark"].pop("ZAlgorithm"))
    out("membership change: QuickSelect added to the drop-QuickSelect benchmark list",
        lambda p: F(p, s="drop:QuickSelect")["benchmarks"].append("QuickSelect"))
    out("membership change: 500 replicates moved between no-sound histogram bins (lead/50, all)",
        lambda p: p["bootstrap"]["lead/50"]["all"]["no_sound_cells_histogram"].update(
            {"0": p["bootstrap"]["lead/50"]["all"]["no_sound_cells_histogram"]["0"] + 500,
             "1": p["bootstrap"]["lead/50"]["all"]["no_sound_cells_histogram"]["1"] - 500}))
    out("label flip: hybrid and data-driven swapped for QuickSort in the full set",
        lambda p: F(p, s="all")["per_benchmark"]["QuickSort"].update(hybrid=F(p, s="all")["per_benchmark"]["QuickSort"]["data_driven"],
                                                                      data_driven=F(p, s="all")["per_benchmark"]["QuickSort"]["hybrid"]))
    out("label flip: data-driven QuickSelect safe_Q set to true in the drop-Concat fold",
        lambda p: F(p)["per_benchmark"]["QuickSelect"]["data_driven"].__setitem__("safe_Q", True))
    out("label flip: n1000 and lead versions swapped", lambda p: p["point"].update(n1000=p["point"]["lead"], lead=p["point"]["n1000"]))
    out("label flip: Q and KK contrasts swapped in the drop-QuickSelect bootstrap entry",
        lambda p: p["bootstrap"]["n1000/50"]["drop:QuickSelect"].update(delta_Q=p["bootstrap"]["n1000/50"]["drop:QuickSelect"]["delta_KK"],
                                                                         delta_KK=p["bootstrap"]["n1000/50"]["drop:QuickSelect"]["delta_Q"]))
    out("hash change: producer's input digest altered", lambda p: p.__setitem__("input_sha256", "0" + p["input_sha256"][1:]))

    def reverse(cc):
        k = ("QuickSort", "hybrid", "bayeswc")
        cc[k]["c"] = cc[k]["c"][:, ::-1].copy()
    raw("raw reorder: QuickSort hybrid BayesWC draws reversed", reverse)

    def scale(cc):
        k = ("Concat", "data_driven", "bayeswc")
        a = draw_arrays("Concat", cc[k]["c"])
        j = int(np.argmin(np.where(a["sound"]["n1000"], a["rho"], np.inf)))
        cc[k]["c"][:, j] *= 0.5
    raw("raw score change: the Concat data-driven BayesWC draw that sets m halved", scale)

    def drop(cc):
        k = ("QuickSelect", "data_driven", "bayeswc")
        cc[k]["c"] = cc[k]["c"][:, 1:].copy()
    raw("raw membership change: first QuickSelect data-driven BayesWC draw removed", drop)

    def flip(cc):
        a, b = ("MedianOfMedians", "hybrid", "bayeswc"), ("MedianOfMedians", "data_driven", "bayeswc")
        cc[a], cc[b] = cc[b], cc[a]
    raw("raw label flip: MedianOfMedians BayesWC hybrid and data-driven cells swapped", flip)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--main-reps", type=int, default=100000)
    ap.add_argument("--sens-reps", type=int, default=20000)
    ap.add_argument("--chunk", type=int, default=2000)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; a validation record is never overwritten")
    t0 = time.time()
    prod_p = os.path.join(PKG, "results", "amendment-6", a.run, "amendment6.json")
    a5_p = os.path.join(PKG, "results", "amendment-5", "main", "amendment5.json")
    prod = json.load(open(prod_p))
    cells, hashes = vh.load_cells(a.root)
    fresh, _ = vh.load_cells(a.root)
    positive = all(np.all(vh.predicted(b, cells[(b, mode, "bayeswc")]["c"].astype(float), 1000) > 0) for b in BOTH for mode in MODES)
    extra = {"digest": va2.input_digest(a.root), "seal_problems": [p for s in SEALS for p in integrity.check_seal(PKG, s)],
             "positive": positive, "a5": json.load(open(a5_p)), "seq_digest": seq_digest(fresh)}
    mine = {"point": recompute_point(cells), "seq_digest": seq_digest(cells)}
    t1 = time.time()
    seed, boot = SEED0, {}
    for name, v, L, R in (("n1000/50", "n1000", 50, a.main_reps), ("n1000/25", "n1000", 25, a.sens_reps),
                          ("n1000/100", "n1000", 100, a.sens_reps), ("lead/50", "lead", 50, a.sens_reps)):
        seed += 1
        boot[name] = boot_config(cells, v, L, R, seed, a.chunk)
        print(name, "done", round(time.time() - t0, 1), flush=True)
    t2 = time.time()
    checks = run_checks(prod, mine, boot, extra)
    tests = corruption_tests(prod, mine, boot, extra, cells)
    pa = mine["point"]["n1000"]["folds"]
    infl = []
    for n_, S in sets():
        b = boot["n1000/50"][n_]
        infl.append({"set": n_, "delta_Q": pa[n_]["delta"]["Q"], "delta_Q_inner95": b["delta_Q"]["inner_draws_only"]["interval95"],
                     "delta_Q_full95_sensitivity": b["delta_Q"]["full_benchmarks_resampled"]["interval95"],
                     "undefined_inner": b["delta_Q"]["inner_draws_only"]["undefined"],
                     "delta_K": pa[n_]["delta"]["K"], "delta_KK": pa[n_]["delta"]["KK"], "safe_of_n": pa[n_]["safe_of_n"],
                     "lead_delta_Q": mine["point"]["lead"]["folds"][n_]["delta"]["Q"],
                     "lead_delta_Q_inner95": boot["lead/50"][n_]["delta_Q"]["inner_draws_only"]["interval95"]})
    rec = {"validator": "validate/validate_amendment6.py", "amendment": "AMENDMENT-6.md",
           "inputs": {os.path.relpath(prod_p, PKG): vh.sha(prod_p), os.path.relpath(a5_p, PKG): vh.sha(a5_p)},
           "raw_inputs": {"root": os.path.relpath(a.root, PKG), "files": len(hashes), "input_digest": extra["digest"][1]},
           "imports": ["validate/validate_hybrid.py", "validate/validate_amendment2.py", "validate/validate_amendment5.py",
                       "toolkit prt.integrity (seal check)"],
           "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
           "checks": checks, "corruption_tests": tests, "tolerances": TOL,
           "validator_stream": {"seeds": f"{SEED0 + 1} to {seed}", "replicates": {k: v["all"]["replicates"] for k, v in boot.items()},
                                "bootstrap": {k: {n_: {kk: vv for kk, vv in e.items() if kk != "_arrays"} for n_, e in v.items()} for k, v in boot.items()}},
           "recomputed": {"primary_endpoint_all7_delta_Q": pa["all"]["delta"]["Q"], "influence_table": infl,
                          "small_sample_n1000_delta_Q": small_sample([pa["all"]["per_benchmark_diff"]["Q"][b] for b in BOTH])},
           "seconds": {"point": round(t1 - t0, 1), "bootstrap": round(t2 - t1, 1), "total": round(time.time() - t0, 1)}}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": rec["passed"], "checks_ok": sum(c["ok"] for c in checks), "checks": len(checks),
                      "rejected": sum(t["rejected"] for t in tests), "tests": len(tests)}))
    for c in checks:
        print(("ok  " if c["ok"] else "FAIL"), c["name"], "|", c["detail"][:240])
    for t in tests:
        print(("rej " if t["rejected"] else "MISS"), t["name"], "|", t["failed_checks"][:2])


if __name__ == "__main__":
    main()
