"""Second implementation of AMENDMENT-5 (within-cell regret R = log(s / m) of two bound rules), for the validation stage.

Written from AMENDMENT-5.md, PROTOCOL.md (Methods 1 to 5) and the paper's definitions (bound and true cost on
the Appendix C size paths, Table 1 soundness by the leading coefficient) and the released posterior samples.
Nothing from src/ or scripts/ is imported. Cell loading and size-path formulas come from validate/validate_hybrid.py;
the input digest, leaf walker and Geyer ESS come from validate/validate_amendment2.py (both validator files).

Point values, counts, rules, operating curves, ESS, block counts and the Holm adjustment are recomputed exactly.
Bootstrap intervals and p values come from an independent RNG stream (seeds 2026121290 upward) and are compared
within the Monte Carlo tolerances stated in TOL below, fixed before the comparison was run.

Usage: python validate/validate_amendment5.py <benchmark_suite> <run_name> <out.json> [--main-reps N --sens-reps N]
"""
import argparse
import copy
import json
import math
import os
import sys
import time
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import validate_hybrid as vh  # noqa: E402
import validate_amendment2 as va2  # noqa: E402
from prt import integrity  # noqa: E402

BOTH = vh.BOTH
MODES = ("hybrid", "data_driven")
METHODS = ("bayeswc", "bayespc")
DEFS = ("n1000", "lead")
QS = (0.5, 0.9, 0.95, 0.99)
CURVE_Q = [round(i / 100, 2) for i in range(1, 100)]
SEED0 = 2026121290
SEALS = ("results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json",
         "results/freeze-amendment-5.json")
TOL_REL = 1e-9
# Monte Carlo tolerances (independent stream). Interval endpoints are on the log-ratio scale.
TOL = {"endpoint_sd": 4.0,         # interval endpoints: the producer's endpoint must sit at the validator's own 2.5th or
                                   # 97.5th percentile within 4 combined standard errors (probability units) plus 2 / R
       "p_sd": 4.0,               # p values: within 4 combined standard errors plus 2 / R
       "share_sd": 4.0,           # histogram shares: within 4 combined standard errors plus 2 / R
       "ess_rel": 1e-6}


def close(a, b, tol=TOL_REL):
    if a is None or b is None or isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


# cell quantities (AMENDMENT-5 Cell quantities)

def draw_arrays(b, c):
    T = float(vh.truth(b, 1000))
    B = vh.predicted(b, c.astype(float), 1000)
    rho = B / T
    sound_n = B >= T - 1e-9 * max(1.0, T)
    lead = c[vh.SPEC[b][1]].astype(float)
    sound_l = lead >= vh.SPEC[b][2]
    return {"rho": rho, "T": T, "lead": lead, "n1000": (rho, sound_n), "lead_def": (lead, sound_l)}


def rank_of(q, M):
    """Rank ceil(q M) capped at M - 1, in exact integer arithmetic (q is a Fraction)."""
    return min(-(-q.numerator * M // q.denominator), M - 1)


def report_sound(arr, rho_value):
    """A reported bound is judged by the primary definition, B(1000) at least T(1000), under either order."""
    return bool(rho_value * arr["T"] >= arr["T"] - 1e-9 * max(1.0, arr["T"]))


def sorted_cell(arr, d):
    key, sound = arr["n1000"] if d == "n1000" else arr["lead_def"]
    o = np.argsort(key, kind="stable")
    s, r, ld = sound[o], arr["rho"][o], arr["lead"][o]
    M = s.size
    k = int(np.sum(~s))
    assert not s[:k].any() and s[k:].all(), "sound draws do not form the top of the order"
    return {"s": s, "r": r, "lead": ld, "M": M, "k": k, "uf": Fraction(k, M), "u": k / M if k < M else 1.0,
            "m": float(r[k]) if k < M else 1.0, "med": float(r[rank_of(Fraction(1, 2), M)])}


def config_point(cells, method, d):
    arrs = {(b, mode): {**draw_arrays(b, cells[(b, mode, method)]["c"]), "bench": b} for b in BOTH for mode in MODES}
    sc = {key: sorted_cell(a, d) for key, a in arrs.items()}
    per = {}
    for b in BOTH:
        rec = {}
        for mode in MODES:
            x = sc[(b, mode)]
            others = [sc[(o, mode)] for o in BOTH if o != b]
            qf = max(o["uf"] for o in others)
            q = float(qf) if qf < 1 else 1.0
            iq = rank_of(qf, x["M"])
            sQ = float(x["r"][iq])
            kfac = max(1.0 / o["med"] for o in others)
            sK = kfac * x["med"]
            rec[mode] = {"draws": x["M"], "u": x["u"], "m": x["m"], "q": q, "s_Q": sQ, "R_Q": math.log(sQ / x["m"]),
                         "sound_Q": report_sound(arrs[(b, mode)], sQ), "kfac": kfac, "s_K": sK, "R_K": math.log(sK / x["m"]),
                         "sound_K": report_sound(arrs[(b, mode)], sK), "median_rho": x["med"],
                         "R_at_q": {str(qq): math.log(float(x["r"][rank_of(Fraction(str(qq)), x["M"])]) / x["m"]) for qq in QS},
                         "share_sound_within_4": float(np.mean(arrs[(b, mode)]["n1000"][1] & (arrs[(b, mode)]["rho"] <= 4.0)))}
        rec["dQ"] = abs(rec["hybrid"]["R_Q"]) - abs(rec["data_driven"]["R_Q"])
        rec["dK"] = abs(rec["hybrid"]["R_Q"]) - abs(rec["data_driven"]["R_K"])
        per[b] = rec
    n = len(BOTH)
    summ = {"delta_Q": sum(per[b]["dQ"] for b in BOTH) / n, "delta_K": sum(per[b]["dK"] for b in BOTH) / n,
            "mean_LQ_hybrid": sum(abs(per[b]["hybrid"]["R_Q"]) for b in BOTH) / n,
            "mean_LQ_data_driven": sum(abs(per[b]["data_driven"]["R_Q"]) for b in BOTH) / n,
            "mean_LK_data_driven": sum(abs(per[b]["data_driven"]["R_K"]) for b in BOTH) / n,
            "sound_of_7": {f"{mode}/{r}": sum(per[b][mode][f"sound_{r}"] for b in BOTH) for mode in MODES for r in ("Q", "K")}}
    curve = {}
    for mode in MODES:
        rows = []
        for j, qq in enumerate(CURVE_Q):
            vals, nsound = [], 0
            for b in BOTH:
                x = sc[(b, mode)]
                i = rank_of(Fraction(j + 1, 100), x["M"])
                vals.append(abs(math.log(float(x["r"][i]) / x["m"])))
                nsound += report_sound(arrs[(b, mode)], float(x["r"][i]))
            rows.append({"q": qq, "mean_abs_R": sum(vals) / n, "sound_of_7": nsound})
        curve[mode] = rows
    return {"summary": summ, "per_benchmark": per, "operating_curve": curve}


def ess_block(cells):
    out = {}
    for method in METHODS:
        for b in BOTH:
            for mode in MODES:
                a = draw_arrays(b, cells[(b, mode, method)]["c"])
                _, sn = a["n1000"]
                _, sl = a["lead_def"]
                f4n, f4l = sn & (a["rho"] <= 4.0), sl & (a["rho"] <= 4.0)
                out[f"{b}/{mode}/{method}"] = {
                    "draws": int(sn.size), "ess_sound_n1000": va2.ess_geyer(sn.astype(float)),
                    "ess_sound_lead": va2.ess_geyer(sl.astype(float)), "ess_F4_lead": va2.ess_geyer(f4l.astype(float)),
                    "ess_F4_n1000": va2.ess_geyer(f4n.astype(float)), "ess_log_rho_1000": va2.ess_geyer(np.log(a["rho"])),
                    "count_F4_lead": int(f4l.sum()), "count_F4_n1000": int(f4n.sum())}
    return out


def block_counts(cells):
    out = {}
    for mode in MODES:
        a = draw_arrays("QuickSort", cells[("QuickSort", mode, "bayeswc")]["c"])
        ind = a["lead_def"][1] & (a["rho"] <= 4.0)
        counts = [int(ind[i:i + 50].sum()) for i in range(0, ind.size, 50)]
        out[mode] = {"block": 50, "blocks": len(counts), "counts": counts, "nonempty_blocks": sum(c > 0 for c in counts),
                     "largest_block_count": max(counts), "total": int(ind.sum())}
    return out


def recompute_point(cells):
    point = {f"{m}/{d}": config_point(cells, m, d) for m in METHODS for d in DEFS}
    return {"point": point, "ess": ess_block(cells), "headline_cell_F4_block_counts": block_counts(cells)}


# bootstrap (BayesWC only; non-overlapping blocks of the stored sequence, last partial block kept, as many
# blocks drawn with replacement as the cell has)

def block_index(rng, M, L, R):
    """Block bootstrap as AMENDMENT-5 specifies (src/qrule.py block_resample, read, not imported): as many
    non-overlapping blocks as the cell has, drawn with replacement and concatenated in draw order (the last
    block may be short), trimmed to M, or, if shorter than M, completed by repeating its own start."""
    nb = -(-M // L)
    picks = rng.integers(0, nb, size=(R, nb))
    idx = (picks * L)[:, :, None] + np.arange(L)[None, None, :]
    valid = (idx < M).reshape(R, nb * L)
    idx = idx.reshape(R, nb * L)
    comp = np.take_along_axis(idx, np.argsort(~valid, axis=1, kind="stable"), axis=1)  # valid entries first, in order
    V = valid.sum(axis=1)
    j = np.arange(M)[None, :]
    pos = np.where(j < V[:, None], j, j - V[:, None])
    out = np.take_along_axis(comp, pos, axis=1)
    return out, np.ones_like(out, dtype=bool)


def boot_cells(arrs, d, L, R, rng):
    """Per cell and replicate: u, m, med, and a function to read the draw at a given rank."""
    res = {}
    for key, a in arrs.items():
        idx, valid = block_index(rng, a["rho"].size, L, R)
        idx = np.where(valid, idx, 0)
        okey = a["rho"] if d == "n1000" else a["lead"]
        snd = a["n1000"][1] if d == "n1000" else a["lead_def"][1]
        kk = np.where(valid, okey[idx], np.inf)
        o = np.argsort(kk, axis=1, kind="stable")
        sidx = np.take_along_axis(idx, o, axis=1)
        Mp = valid.sum(axis=1)
        s = snd[sidx]
        cols = np.arange(sidx.shape[1])[None, :]
        s = s & (cols < Mp[:, None])
        k = Mp - s.sum(axis=1)
        r = a["rho"][sidx]
        has = k < Mp
        u = np.where(has, k / Mp, 1.0)
        m = np.where(has, r[np.arange(R), np.minimum(k, sidx.shape[1] - 1)], 1.0)
        med_i = np.minimum((Mp + 1) // 2, Mp - 1)
        med = r[np.arange(R), med_i]
        res[key] = {"r": r, "Mp": Mp, "k": k, "u": u, "m": m, "med": med, "has": has,
                    "T": a["T"], "bench": a["bench"]}
    return res


def boot_config(cells, d, L, R, seed, chunk):
    rng = np.random.default_rng(seed)
    arrs = {(b, mode): {**draw_arrays(b, cells[(b, mode, "bayeswc")]["c"]), "bench": b} for b in BOTH for mode in MODES}
    n = len(BOTH)
    dQ, dK = np.zeros((R, n)), np.zeros((R, n))
    unsound = {"Q_h": np.zeros(R, int), "Q_d": np.zeros(R, int), "K_d": np.zeros(R, int)}
    nosound = np.zeros(R, int)
    full_pick = rng.integers(0, n, size=(R, n))
    for c0 in range(0, R, chunk):
        Rc = min(chunk, R - c0)
        bc = boot_cells(arrs, d, L, Rc, rng)
        rows = np.arange(Rc)
        L_Q, L_K, sQ, sK = {}, {}, {}, {}
        for j, b in enumerate(BOTH):
            for mode in MODES:
                x = bc[(b, mode)]
                oth = [bc[(o, mode)] for o in BOTH if o != b]
                U = np.stack([o["u"] for o in oth])            # float only picks the largest fraction
                arg = np.argmax(U, axis=0)
                kn = np.stack([o["k"] for o in oth])[arg, rows]
                kd = np.stack([o["Mp"] for o in oth])[arg, rows]
                iq = np.minimum(-(-kn * x["Mp"] // kd), x["Mp"] - 1)   # exact ceil(q M)
                rq = x["r"][rows, iq]
                L_Q[(b, mode)] = np.abs(np.log(rq / x["m"]))
                tol = 1e-9 * max(1.0, x["T"])
                sQ[(b, mode)] = rq * x["T"] >= x["T"] - tol
                kfac = np.max(np.stack([1.0 / o["med"] for o in oth]), axis=0)
                L_K[(b, mode)] = np.abs(np.log(kfac * x["med"] / x["m"]))
                sK[(b, mode)] = kfac * x["med"] * x["T"] >= x["T"] - tol
            dQ[c0:c0 + Rc, j] = L_Q[(b, "hybrid")] - L_Q[(b, "data_driven")]
            dK[c0:c0 + Rc, j] = L_Q[(b, "hybrid")] - L_K[(b, "data_driven")]
        unsound["Q_h"][c0:c0 + Rc] = sum((~sQ[(b, "hybrid")]).astype(int) for b in BOTH)
        unsound["Q_d"][c0:c0 + Rc] = sum((~sQ[(b, "data_driven")]).astype(int) for b in BOTH)
        unsound["K_d"][c0:c0 + Rc] = sum((~sK[(b, "data_driven")]).astype(int) for b in BOTH)
        nosound[c0:c0 + Rc] = sum((~bc[key]["has"]).astype(int) for key in bc)
    inner_Q, inner_K = dQ.mean(axis=1), dK.mean(axis=1)
    full_Q = np.take_along_axis(dQ, full_pick, axis=1).mean(axis=1)
    full_K = np.take_along_axis(dK, full_pick, axis=1).mean(axis=1)

    def summ(x):
        return {"interval95": pct(x), "p": pval(x), "replicates_below_0": int(np.sum(x < 0)), "replicates_above_0": int(np.sum(x > 0))}

    def hist(v):
        u, c = np.unique(v, return_counts=True)
        return {str(int(a)): int(b) for a, b in zip(u, c)}

    arrays = {"inner_Q": inner_Q, "inner_K": inner_K, "full_Q": full_Q, "full_K": full_K}
    arrays.update({f"{b}|{t}": (dQ if t == "dQ" else dK)[:, j] for j, b in enumerate(BOTH) for t in ("dQ", "dK")})
    return {"_arrays": arrays, "replicates": R, "inner_Q": summ(inner_Q), "inner_K": summ(inner_K), "full_Q": summ(full_Q), "full_K": summ(full_K),
            "per_benchmark": {b: {"dQ": {"interval95": pct(dQ[:, j]), "p": pval(dQ[:, j])},
                                  "dK": {"interval95": pct(dK[:, j]), "p": pval(dK[:, j])}} for j, b in enumerate(BOTH)},
            "histogram_unsound_Q_h": hist(unsound["Q_h"]), "histogram_unsound_Q_d": hist(unsound["Q_d"]),
            "histogram_unsound_K_d": hist(unsound["K_d"]), "histogram_no_sound_cell": hist(nosound)}


def pct(x):
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def pval(x):
    R = x.size
    return min(1.0, 2 * min(1 + int(np.sum(x <= 0)), 1 + int(np.sum(x >= 0))) / (R + 1))


# Holm and the reading rule

def holm(raw, alpha=0.05):
    names = sorted(raw, key=lambda k: (raw[k], k))
    adj, run = {}, 0.0
    for i, k in enumerate(names):
        run = max(run, min(1.0, (len(names) - i) * raw[k]))
        adj[k] = run
    return adj, sorted(k for k in adj if adj[k] < alpha)


def reading(interval, p_adj):
    if interval[1] < 0 and p_adj < 0.05:
        return "supported"
    if interval[0] > 0 and p_adj < 0.05:
        return "missed"
    return "inconclusive"


# checks

def p_tol(p, R):
    s = min(max(p / 2, 1.0 / R), 0.5)
    return TOL["p_sd"] * 2 * math.sqrt(2 * s * (1 - s) / R) + 2.0 / R


def run_checks(prod, mine, boot, extra):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("input digest of the 153 released files equals the producer's",
        (prod.get("input_files"), prod.get("input_sha256")) == extra["digest"], f"{extra['digest'][0]} files, {extra['digest'][1][:16]}")
    add("4 seals intact (PROTOCOL, AMENDMENT-2, AMENDMENT-3, AMENDMENT-5)", not extra["seal_problems"], "; ".join(extra["seal_problems"])[:300])
    add("every stored bound at n = 1000 is positive (28 Bayesian cells)", extra["positive"], "")
    add("replicate counts and block lengths as sealed (200,000 main, 20,000 sensitivity; blocks 50, 25, 100)",
        prod.get("main_reps") == 200000 and prod.get("sens_reps") == 20000 and prod.get("blocks") == [50, 25, 100]
        and prod.get("benchmarks") == list(BOTH), "")

    # exact point values, leaf by leaf, same key set
    pl, ml = dict(va2.leaves(prod.get("point", {}))), dict(va2.leaves(mine["point"]))
    keys_ok = set(pl) == set(ml)
    bad = [k for k in ml if k in pl and not close(pl[k], ml[k])]
    add("point values: every leaf of the 4 configurations (BayesWC and BayesPC, n = 1000 and leading coefficient) recomputed exactly",
        keys_ok and not bad, f"{len(ml)} leaves, {len(bad)} differ, key sets equal {keys_ok}; first {bad[:3]}")
    s = mine["point"]["bayeswc/n1000"]["summary"]
    pr = prod.get("primary", {})
    add("primary point equals the recomputed BayesWC n = 1000 Delta_Q and control Delta_K",
        close(pr.get("point"), s["delta_Q"]) and close(pr.get("control", {}).get("point"), s["delta_K"]),
        f"Delta_Q {s['delta_Q']:.6f}, Delta_K {s['delta_K']:.6f}")
    el, mel = dict(va2.leaves(prod.get("ess", {}))), dict(va2.leaves(mine["ess"]))
    bad = [k for k in mel if not (k in el and (close(el[k], mel[k], TOL["ess_rel"]) if isinstance(mel[k], float) else el[k] == mel[k]))]
    add("ESS (Geyer initial monotone) and F(4) counts of all 28 Bayesian cells", set(el) == set(mel) and not bad,
        f"{len(mel)} leaves, {len(bad)} differ; first {bad[:3]}")
    add("QuickSort BayesWC F(4) per-block counts (blocks of 50, stored order)",
        prod.get("headline_cell_F4_block_counts") == mine["headline_cell_F4_block_counts"],
        f"hybrid {mine['headline_cell_F4_block_counts']['hybrid']['total']} in {mine['headline_cell_F4_block_counts']['hybrid']['nonempty_blocks']} blocks, "
        f"data-driven {mine['headline_cell_F4_block_counts']['data_driven']['total']} in {mine['headline_cell_F4_block_counts']['data_driven']['nonempty_blocks']}")
    a3 = extra["a3"]
    bad = []
    for b in BOTH:
        for mode in MODES:
            mine_s = mine["point"]["bayeswc/n1000"]["per_benchmark"][b][mode]["share_sound_within_4"]
            if not close(a3[f"{b}/bayeswc"]["point"]["n1000"][mode]["F/4.0"], mine_s):
                bad.append(f"{b}/{mode}")
    add("share sound and within 4 times equals AMENDMENT-3 B2 F at n = 1000, c = 4 (14 BayesWC cells)", not bad, f"{bad}")

    # bootstrap, independent stream
    pb = prod.get("bootstrap", {})
    for name in ("n1000/50", "n1000/25", "n1000/100", "lead/50"):
        P, Mi = pb.get(name, {}), boot[name]
        R = Mi["replicates"]
        Rp = P.get("replicates", 0) or 1
        delta = TOL["endpoint_sd"] * math.sqrt(0.025 * 0.975 * (1 / R + 1 / Rp)) + 2.0 / R
        worst_e, worst_p, worst_f, fails = 0.0, 0.0, 0.0, []

        def endpoint_ok(arr, iv_p, iv_m, label):
            nonlocal worst_e, worst_f
            if not iv_p or len(iv_p) != 2:
                fails.append(f"{label} interval missing")
                return
            worst_e = max(worst_e, max(abs(x - y) for x, y in zip(iv_p, iv_m)))
            for v, target in zip(iv_p, (0.025, 0.975)):
                lo, hi = float(np.mean(arr < v)), float(np.mean(arr <= v))
                gap = 0.0 if lo - delta <= target <= hi + delta else min(abs(lo - target), abs(hi - target))
                worst_f = max(worst_f, min(abs(lo - target), abs(hi - target)))
                if gap > 0:
                    fails.append(f"{label} endpoint {v:.4f} at validator percentile {100 * lo:.2f} to {100 * hi:.2f}")
        for key in ("inner_Q", "inner_K", "full_Q", "full_K"):
            pi, mi = P.get(key, {}), Mi[key]
            endpoint_ok(Mi["_arrays"][key], pi.get("interval95"), mi["interval95"], key)
            dp = abs(pi.get("p", math.inf) - mi["p"])
            worst_p = max(worst_p, dp)
            if dp > p_tol(mi["p"], R):
                fails.append(f"{key} p {pi.get('p')} vs {mi['p']}")
        for b in BOTH:
            for t in ("dQ", "dK"):
                pi, mi = P.get("per_benchmark", {}).get(b, {}).get(t, {}), Mi["per_benchmark"][b][t]
                endpoint_ok(Mi["_arrays"][f"{b}|{t}"], pi.get("interval95"), mi["interval95"], f"{b} {t}")
                dp = abs(pi.get("p", math.inf) - mi["p"])
                worst_p = max(worst_p, dp)
                if dp > p_tol(mi["p"], R):
                    fails.append(f"{b} {t} p {pi.get('p')} vs {mi['p']}")
        add(f"bootstrap {name}: 4 summary and 14 per-benchmark intervals and p values within Monte Carlo tolerance",
            P.get("replicates") == R and not fails,
            f"{R} replicates each; largest endpoint gap {worst_e:.4f} on the log scale, largest percentile offset {worst_f:.4f} "
            f"(tolerance {delta:.4f}), largest p gap {worst_p:.2e}; {fails[:4]}")
        hf = []
        for h in ("histogram_unsound_Q_h", "histogram_unsound_Q_d", "histogram_unsound_K_d", "histogram_no_sound_cell"):
            ph, mh = P.get(h, {}), Mi[h]
            Rp = max(1, sum(ph.values()))
            for k in set(ph) | set(mh):
                ca, cb = ph.get(k, 0), mh.get(k, 0)
                sa, sb = ca / Rp, cb / R
                s_ = min(max((sa + sb) / 2, 1.0 / R), 0.5)
                if abs(sa - sb) > TOL["share_sd"] * math.sqrt(s_ * (1 - s_) * (1 / Rp + 1 / R)) + 2.0 / min(R, Rp):
                    hf.append(f"{h}[{k}] {ca} of {Rp} vs {cb} of {R}")
        add(f"bootstrap {name}: unsound-report and no-sound-cell histograms within Monte Carlo tolerance", not hf,
            f"unsound per rule {mine_hist_text(Mi)}; {hf[:4]}")

    # Holm exactly from the producer's raw p values, then decisions from this stream's p values
    H = prod.get("holm", {})
    raw = H.get("raw_p", {})
    adj, rej = holm(raw)
    exact = (H.get("tests") == 16 and len(raw) == 16 and all(close(adj[k], H.get("adjusted_p", {}).get(k)) for k in adj)
             and sorted(H.get("rejected", [])) == rej)
    b50 = pb.get("n1000/50", {})
    linked = (close(raw.get("full_Q"), b50.get("full_Q", {}).get("p")) and close(raw.get("full_K"), b50.get("full_K", {}).get("p"))
              and all(close(raw.get(f"{b}|{t}"), b50.get("per_benchmark", {}).get(b, {}).get(t, {}).get("p")) for b in BOTH for t in ("dQ", "dK")))
    floor_raw = 2.0 / (prod.get("main_reps", 0) + 1)
    at_floor = sorted(k for k in raw if close(raw[k], floor_raw))
    add("Holm over 16 tests recomputed exactly from the producer's raw p values; raw p values are the main bootstrap's",
        exact and linked and sorted(H.get("at_floor", [])) == at_floor and close(H.get("family_floor_adjusted"), 16 * floor_raw),
        f"{len(rej)} of 16 rejected, {len(at_floor)} at the floor {16 * floor_raw:.2e}; full_Q adjusted {adj.get('full_Q', float('nan')):.4f}")
    m50 = boot["n1000/50"]
    mraw = {"full_Q": m50["full_Q"]["p"], "full_K": m50["full_K"]["p"]}
    mraw.update({f"{b}|{t}": m50["per_benchmark"][b][t]["p"] for b in BOTH for t in ("dQ", "dK")})
    madj, mrej = holm(mraw)
    add("Holm decisions from this validator's independent p values equal the producer's", mrej == sorted(H.get("rejected", [])),
        f"validator {len(mrej)} of 16 rejected; full_Q adjusted {madj['full_Q']:.4f}, full_K {madj['full_K']:.4f}")

    # reading rule
    v = reading(b50.get("full_Q", {}).get("interval95", [0, 0]), adj.get("full_Q", 1.0))
    vk = reading(b50.get("full_K", {}).get("interval95", [0, 0]), adj.get("full_K", 1.0))
    mv = reading(m50["full_Q"]["interval95"], madj["full_Q"])
    mvk = reading(m50["full_K"]["interval95"], madj["full_K"])
    text_ok = (pr.get("verdict", "").startswith("sealed direction supported") if v == "supported" else False) and \
              (pr.get("control", {}).get("verdict", "").startswith("sealed direction supported") if vk == "supported" else False)
    add("sealed reading rule gives the producer's verdicts, from the producer's numbers and from this stream's",
        v == mv == "supported" and vk == mvk == "supported" and text_ok
        and pr.get("interval95_full") == b50.get("full_Q", {}).get("interval95") and pr.get("interval95_inner") == b50.get("inner_Q", {}).get("interval95")
        and close(pr.get("holm_adjusted_p"), adj.get("full_Q")) and pr.get("at_floor") is False,
        f"primary {v} / {mv}; control {vk} / {mvk}; validator full interval {fmt(m50['full_Q']['interval95'])}, inner {fmt(m50['inner_Q']['interval95'])}")
    return checks


def fmt(iv):
    return f"{iv[0]:.4f} to {iv[1]:.4f}"


def mine_hist_text(Mi):
    return ", ".join(f"{k[len('histogram_unsound_'):]} {Mi[k]}" for k in ("histogram_unsound_Q_h", "histogram_unsound_Q_d", "histogram_unsound_K_d"))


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
            m2 = recompute_point(cc)
            failed = [c["name"] for c in run_checks(prod, m2, boot, extra) if not c["ok"]]
        except AssertionError as e:
            failed = [f"assertion: {e}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:3]})

    pw = "point"
    out("reorder: QuickSort and QuickSelect BayesWC n = 1000 records swapped",
        lambda p: p[pw]["bayeswc/n1000"]["per_benchmark"].update(QuickSort=p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSelect"],
                                                                 QuickSelect=p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"]))
    out("reorder: operating curve rows reversed (hybrid BayesWC n = 1000)",
        lambda p: p[pw]["bayeswc/n1000"]["operating_curve"]["hybrid"].reverse())
    out("score change: QuickSort hybrid R_Q + 0.01", lambda p: p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"]["hybrid"].__setitem__(
        "R_Q", p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"]["hybrid"]["R_Q"] + 0.01))
    out("score change: primary point - 0.1", lambda p: p["primary"].__setitem__("point", p["primary"]["point"] - 0.1))
    out("score change: full_Q interval upper end moved above 0",
        lambda p: p["bootstrap"]["n1000/50"]["full_Q"].__setitem__("interval95", [p["bootstrap"]["n1000/50"]["full_Q"]["interval95"][0], 0.05]))
    out("score change: Concat BayesPC log rho ESS doubled", lambda p: p["ess"]["Concat/hybrid/bayespc"].__setitem__(
        "ess_log_rho_1000", 2 * p["ess"]["Concat/hybrid/bayespc"]["ess_log_rho_1000"]))
    out("score change: Holm-adjusted p of full_Q set to 0.01", lambda p: p["holm"]["adjusted_p"].__setitem__("full_Q", 0.01))
    out("membership change: ZAlgorithm dropped from BayesWC n = 1000", lambda p: p[pw]["bayeswc/n1000"]["per_benchmark"].pop("ZAlgorithm"))
    out("membership change: QuickSelect|dQ added to the Holm rejections", lambda p: p["holm"]["rejected"].append("QuickSelect|dQ"))
    out("membership change: one F(4) draw moved between headline blocks",
        lambda p: (p["headline_cell_F4_block_counts"]["hybrid"]["counts"].__setitem__(0, 0),
                   p["headline_cell_F4_block_counts"]["hybrid"]["counts"].__setitem__(1, 1)))
    out("label flip: hybrid and data-driven swapped in QuickSort BayesWC n = 1000",
        lambda p: p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"].update(
            hybrid=p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"]["data_driven"],
            data_driven=p[pw]["bayeswc/n1000"]["per_benchmark"]["QuickSort"]["hybrid"]))
    out("label flip: MedianOfMedians hybrid sound_Q set to true", lambda p: p[pw]["bayeswc/n1000"]["per_benchmark"]["MedianOfMedians"]["hybrid"].__setitem__("sound_Q", True))
    out("label flip: primary verdict replaced by inconclusive", lambda p: p["primary"].__setitem__("verdict", "inconclusive"))
    out("label flip: n1000 and lead configurations swapped (BayesWC)",
        lambda p: p[pw].update({"bayeswc/n1000": p[pw]["bayeswc/lead"], "bayeswc/lead": p[pw]["bayeswc/n1000"]}))
    out("hash change: producer's input digest altered", lambda p: p.__setitem__("input_sha256", "0" + p["input_sha256"][1:]))

    def reverse(cc):
        k = ("QuickSort", "hybrid", "bayeswc")
        cc[k]["c"] = cc[k]["c"][:, ::-1].copy()
    raw("raw reorder: QuickSort hybrid BayesWC draws reversed", reverse)

    def scale(cc):
        cc[("Concat", "data_driven", "bayeswc")]["c"][:, 5] *= 3.0
    raw("raw score change: one Concat data-driven BayesWC draw scaled by 3", scale)

    def drop(cc):
        k = ("MapAppend", "hybrid", "bayeswc")
        cc[k]["c"] = cc[k]["c"][:, 1:].copy()
    raw("raw membership change: first MapAppend hybrid BayesWC draw removed", drop)

    def flip(cc):
        a, b = ("QuickSelect", "hybrid", "bayeswc"), ("QuickSelect", "data_driven", "bayeswc")
        cc[a], cc[b] = cc[b], cc[a]
    raw("raw label flip: QuickSelect BayesWC hybrid and data-driven cells swapped", flip)

    def bpc(cc):
        k = ("ZAlgorithm", "data_driven", "bayespc")
        cc[k]["c"][:, 0] *= 0.5
    raw("raw score change: one ZAlgorithm data-driven BayesPC draw halved", bpc)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--main-reps", type=int, default=200000)
    ap.add_argument("--sens-reps", type=int, default=20000)
    ap.add_argument("--chunk", type=int, default=2000)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; a validation record is never overwritten")
    t0 = time.time()
    prod_p = os.path.join(PKG, "results", "amendment-5", a.run, "amendment5.json")
    a3_p = os.path.join(PKG, "results", "amendment-3", "main", "amendment3.json")
    prod = json.load(open(prod_p))
    cells, hashes = vh.load_cells(a.root)
    positive = all(np.all(vh.predicted(b, cells[(b, mode, m)]["c"].astype(float), 1000) > 0) for b in BOTH for mode in MODES for m in METHODS)
    extra = {"digest": va2.input_digest(a.root), "seal_problems": [p for s in SEALS for p in integrity.check_seal(PKG, s)],
             "positive": positive, "a3": json.load(open(a3_p))["cells"]}
    mine = recompute_point(cells)
    t1 = time.time()
    seed = SEED0
    boot = {}
    for name, d, L, R in (("n1000/50", "n1000", 50, a.main_reps), ("n1000/25", "n1000", 25, a.sens_reps),
                          ("n1000/100", "n1000", 100, a.sens_reps), ("lead/50", "lead", 50, a.sens_reps)):
        seed += 1
        boot[name] = boot_config(cells, d, L, R, seed, a.chunk)
        print(name, "done", round(time.time() - t0, 1), flush=True)
    t2 = time.time()
    checks = run_checks(prod, mine, boot, extra)
    tests = corruption_tests(prod, mine, boot, extra, cells)
    m50 = boot["n1000/50"]
    rec = {"validator": "validate/validate_amendment5.py",
           "amendment": "AMENDMENT-5.md",
           "inputs": {os.path.relpath(prod_p, PKG): vh.sha(prod_p), os.path.relpath(a3_p, PKG): vh.sha(a3_p)},
           "raw_inputs": {"root": os.path.relpath(a.root, PKG), "files": len(hashes), "input_digest": extra["digest"][1]},
           "imports": ["validate/validate_hybrid.py", "validate/validate_amendment2.py", "toolkit prt.integrity (seal check)"],
           "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
           "checks": checks, "corruption_tests": tests,
           "tolerances": TOL,
           "validator_stream": {"seeds": f"{SEED0 + 1} to {seed}", "replicates": {k: v["replicates"] for k, v in boot.items()},
                                "bootstrap": {k: {kk: vv for kk, vv in v.items() if kk != "_arrays"} for k, v in boot.items()}},
           "recomputed": {"primary_endpoint": mine["point"]["bayeswc/n1000"]["summary"]["delta_Q"],
                          "primary_interval95_full": m50["full_Q"]["interval95"], "primary_interval95_inner": m50["inner_Q"]["interval95"],
                          "primary_p_raw": m50["full_Q"]["p"],
                          "control_endpoint": mine["point"]["bayeswc/n1000"]["summary"]["delta_K"],
                          "control_interval95_full": m50["full_K"]["interval95"], "control_p_raw": m50["full_K"]["p"],
                          "lead_sensitivity_interval95_full": boot["lead/50"]["full_Q"]["interval95"],
                          "sound_of_7": mine["point"]["bayeswc/n1000"]["summary"]["sound_of_7"],
                          "headline_F4_block_counts": {k: {kk: v[kk] for kk in ("total", "nonempty_blocks", "largest_block_count")}
                                                       for k, v in mine["headline_cell_F4_block_counts"].items()}},
           "seconds": {"point": round(t1 - t0, 1), "bootstrap": round(t2 - t1, 1), "total": round(time.time() - t0, 1)}}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": rec["passed"], "checks_ok": sum(c["ok"] for c in checks), "checks": len(checks),
                      "rejected": sum(t["rejected"] for t in tests), "tests": len(tests)}))
    for c in checks:
        print(("ok  " if c["ok"] else "FAIL"), c["name"], "|", c["detail"][:220])
    for t in tests:
        print(("rej " if t["rejected"] else "MISS"), t["name"])


if __name__ == "__main__":
    main()
