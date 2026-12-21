"""AMENDMENT-2 analyses on the released Hybrid AARA posterior samples of bounds.

Exploratory, sealed before the run (results/freeze-amendment-2.json). Every quantity
is defined in AMENDMENT-2.md; this module only implements those definitions. It reads
the same released draws as the sealed extension and changes none of its outputs.
"""
import math
import re

import numpy as np

import extension as ex
import hybrid_rescore as hr
import qrule

EVAL_N = 1000
COST_MULTIPLES = [1.25, 2.0, 4.0, 10.0, 100.0, 1000.0]
CURVE_MULTIPLES = [float(x) for x in np.logspace(0, 5, 41)]
SAME_Q = [0.50, 0.90, 0.95]
BLOCKS = {"bayeswc": [25, 50, 100], "bayespc": [10, 25, 50]}
MAIN_BLOCK = {"bayeswc": 50, "bayespc": 25}
TABLES = {2: "MapAppend", 3: "BubbleSort", 4: "Concat", 5: "EvenSplitOddTail", 6: "InsertionSort2",
          7: "MedianOfMedians", 8: "QuickSelect", 9: "QuickSort", 10: "Round", 11: "ZAlgorithm"}


def log_ratio(bench, coeffs):
    """log(predicted / true) at n = 1000 for every draw."""
    return np.log1p(hr.relative_gap(bench, coeffs, EVAL_N))


def lead(bench, coeffs):
    return coeffs[:, hr.SPECS[bench]["lead"]]


def interval(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v else None


# A. Order-statistic identity of the leave-one-benchmark-out rule.

def identity_check(data, mode, method, level_rank=0):
    """Outcome of each held-out benchmark predicted from the 7 critical quantiles alone.

    With q_j the (level_rank + 1)-th largest u among the other 6, the held-out draw at
    rank ceil(q_j M_j) is sound exactly when ceil(q_j M_j) >= K_j, the number of
    unsound draws of j. At level_rank 0 only a benchmark whose u exceeds every other u
    can fail; at level_rank 1 only the two largest can."""
    us, ks, ms = {}, {}, {}
    for b in hr.BOTH_MODES:
        x = data[(b, mode, method)]
        sound = hr.sound_mask(b, x)
        ks[b], ms[b] = int(np.sum(~sound)), len(sound)
        us[b] = qrule.critical_quantile(sound)
    out = {}
    for j in hr.BOTH_MODES:
        q = qrule.choose_q([us[b] for b in hr.BOTH_MODES if b != j], level_rank)
        if q == qrule.FALLBACK:
            out[j] = {"u": us[j], "q": None, "predicted": "fallback"}
            continue
        others = sorted((us[b] for b in hr.BOTH_MODES if b != j and us[b] is not None), reverse=True)
        rank = qrule.rank_at(q, ms[j])
        out[j] = {"u": us[j], "q": q, "rank": rank, "unsound_draws": ks[j], "draws": ms[j],
                  "predicted": "sound" if rank >= ks[j] else "unsound",
                  "u_exceeds_all_others": us[j] is not None and all(us[j] > o for o in others),
                  "u_rank_among_7": 1 + sum(1 for b in hr.BOTH_MODES if us[b] is not None and us[j] is not None
                                            and us[b] > us[j]) if us[j] is not None else None}
    return out


def cost_order_u(data, mode, method):
    """u under ordering by predicted cost at n = 1000 (extension._crit_any), per benchmark."""
    out = {}
    for b in hr.BOTH_MODES:
        x = data[(b, mode, method)]
        s = x[np.argsort(ex.order_key(b, x, "gap"), kind="stable")]
        sound = hr.sound_mask(b, s)
        out[b] = {"u_cost": ex._crit_any(b, s), "highest_cost_draw_sound": bool(sound[-1]),
                  "sound_draws": int(sound.sum()), "draws": len(s),
                  "unsound_draws_above_lowest_sound_rank": int(np.sum(~sound[int(np.argmax(sound)):])) if sound.any() else None}
    return out


# Mixing diagnostics.

def autocorr(x):
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    var = float(np.dot(x, x))
    if var == 0:
        return None
    f = np.fft.rfft(x, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n] / var
    return ac


def ess(x):
    """Geyer initial monotone sequence estimate of the effective sample size, or None if constant."""
    ac = autocorr(x)
    if ac is None:
        return None
    n = len(ac)
    pairs = []
    for k in range(0, n - 1, 2):
        g = ac[k] + ac[k + 1]
        if g <= 0:
            break
        pairs.append(min(g, pairs[-1]) if pairs else g)
    tau = -1.0 + 2.0 * sum(pairs)
    return float(n / tau) if tau > 0 else float(n)


def mixing(bench, x):
    a = lead(bench, x)
    s = hr.sound_mask(bench, x).astype(float)
    ac = autocorr(a)
    return {"draws": len(a), "lag1_autocorr_lead": None if ac is None else float(ac[1]),
            "lag25_autocorr_lead": None if ac is None else float(ac[25]),
            "lag50_autocorr_lead": None if ac is None or len(ac) <= 50 else float(ac[50]),
            "ess_lead": ess(a), "ess_sound_indicator": ess(s)}


# B. Per-benchmark soundness against predicted cost.

def cell_stats(bench, x):
    """Sound-draw fraction, F(c) for each cost multiple c, and the median log ratio among sound draws."""
    sound = hr.sound_mask(bench, x)
    r = log_ratio(bench, x)
    f = {str(c): float(np.mean(sound & (r <= math.log(c)))) for c in COST_MULTIPLES}
    med = float(np.median(r[sound])) if sound.any() else None
    return {"sound_fraction": float(np.mean(sound)), "F": f, "median_log_ratio_sound": med}


def curve(bench, x):
    sound = hr.sound_mask(bench, x)
    r = log_ratio(bench, x)
    return [float(np.mean(sound & (r <= math.log(c)))) for c in CURVE_MULTIPLES]


def diff_stats(sh, sd):
    out = {"sound_fraction": sh["sound_fraction"] - sd["sound_fraction"],
           "F": {c: sh["F"][c] - sd["F"][c] for c in sh["F"]}}
    a, b = sh["median_log_ratio_sound"], sd["median_log_ratio_sound"]
    out["median_log_ratio_sound"] = None if a is None or b is None else a - b
    return out


def per_benchmark_boot(data, bench, method, block, reps, seed):
    """Block bootstrap of both mode cells of one benchmark, resampled independently."""
    rng = np.random.default_rng(seed)
    xh, xd = data[(bench, "hybrid", method)], data[(bench, "data_driven", method)]
    keys = ["sound_fraction"] + [f"F/{c}" for c in COST_MULTIPLES] + ["median_log_ratio_sound"]
    rows = {"hybrid": {k: [] for k in keys}, "data_driven": {k: [] for k in keys}, "diff": {k: [] for k in keys}}
    undefined_median = {"hybrid": 0, "data_driven": 0}
    for _ in range(reps):
        sh = cell_stats(bench, xh[qrule.block_resample(len(xh), block, rng)])
        sd = cell_stats(bench, xd[qrule.block_resample(len(xd), block, rng)])
        dd = diff_stats(sh, sd)
        for name, s in (("hybrid", sh), ("data_driven", sd), ("diff", dd)):
            rows[name]["sound_fraction"].append(s["sound_fraction"])
            for c in COST_MULTIPLES:
                rows[name][f"F/{c}"].append(s["F"][str(c)])
            rows[name]["median_log_ratio_sound"].append(s["median_log_ratio_sound"])
        for name, s in (("hybrid", sh), ("data_driven", sd)):
            if s["median_log_ratio_sound"] is None:
                undefined_median[name] += 1
    out = {name: {k: interval(v) for k, v in d.items()} for name, d in rows.items()}
    out["replicates"] = reps
    out["replicates_with_no_sound_draw"] = undefined_median
    return out


# C. Rule-based slack with fixed estimands.

def rule_records(data, method, by_rank=0):
    """Sealed rule (extension.lobo) on the given data, both modes."""
    return {mode: ex.lobo(data, mode, method, level_rank=by_rank) for mode in hr.MODES}


def bound_at(bench, x, q):
    s = qrule.sort_by_lead(x, hr.SPECS[bench]["lead"])
    row = s[qrule.rank_at(q, len(s))]
    return float(log_ratio(bench, row[None, :])[0]), bool(hr.sound_mask(bench, row[None, :])[0])


def sorted_cell(bench, x):
    """Log ratios at n = 1000 and soundness flags, in leading-coefficient order."""
    s = qrule.sort_by_lead(x, hr.SPECS[bench]["lead"])
    return log_ratio(bench, s), hr.sound_mask(bench, s)


def fixed_q_boot(data, method, qs, subset, block, reps, seed):
    """D_j at fixed q per (benchmark, mode) for all 7 benchmarks and for a fixed subset.

    qs[(bench, mode)] is the sealed rule's q. Draws are resampled in blocks, then benchmarks
    are resampled (separately for the 7 and for the subset). No replicate can lose a pair."""
    rng = np.random.default_rng(seed)
    per = {b: [] for b in hr.BOTH_MODES}
    acc = {"all7": {"inner": [], "full": []}, "subset": {"inner": [], "full": []}}
    unsound = {"all7": 0, "subset": 0}
    for _ in range(reps):
        d, bad = {}, {}
        for b in hr.BOTH_MODES:
            lr, ok = {}, True
            for mode in hr.MODES:
                x = data[(b, mode, method)]
                r, snd = sorted_cell(b, x[qrule.block_resample(len(x), block, rng)])
                k = qrule.rank_at(qs[(b, mode)], len(r))
                lr[mode] = float(r[k])
                ok = ok and bool(snd[k])
            d[b], bad[b] = lr["hybrid"] - lr["data_driven"], not ok
            per[b].append(d[b])
        for name, bs in (("all7", hr.BOTH_MODES), ("subset", subset)):
            v = np.array([d[b] for b in bs])
            acc[name]["inner"].append(float(v.mean()))
            acc[name]["full"].append(float(rng.choice(v, size=len(v), replace=True).mean()))
            unsound[name] += any(bad[b] for b in bs)
    out = {"block": block, "replicates": reps, "per_benchmark_interval95_inner": {b: interval(v) for b, v in per.items()}}
    for name, bs in (("all7", hr.BOTH_MODES), ("subset", subset)):
        full = interval(acc[name]["full"])
        out[name] = {"benchmarks": list(bs), "interval95_full": full, "interval95_inner": interval(acc[name]["inner"]),
                     "ratio_interval95_full": [float(np.exp(v)) for v in full],
                     "replicates_with_an_unsound_report": unsound[name]}
    return out


def refit_boot(data, method, block, reps, seed, both_sound_set):
    """Rule refitted in every replicate. Outcomes are their own endpoint (denominator 7 per arm);
    slack uses the fixed convention that a fallback acts on the largest draw of the cell (q = 1)."""
    rng = np.random.default_rng(seed)
    outcome = {mode: {b: {"sound": 0, "unsound": 0, "fallback": 0} for b in hr.BOTH_MODES} for mode in hr.MODES}
    count_hist = {mode: {} for mode in hr.MODES}
    full7, inner7, full5, inner5 = [], [], [], []
    for _ in range(reps):
        res = {k: v[qrule.block_resample(len(v), block, rng)] for k, v in data.items()
               if k[2] == method and k[0] in hr.BOTH_MODES}
        recs = {mode: ex.lobo(res, mode, method) for mode in hr.MODES}
        lr = {mode: {} for mode in hr.MODES}
        for mode in hr.MODES:
            for b, r in recs[mode].items():
                outcome[mode][b][r["outcome"]] += 1
                lr[mode][b] = r["log_ratio"] if r["outcome"] != "fallback" else bound_at(b, res[(b, mode, method)], 1.0)[0]
            c = tuple(sum(r["outcome"] == o for r in recs[mode].values()) for o in ("sound", "unsound", "fallback"))
            count_hist[mode][str(c)] = count_hist[mode].get(str(c), 0) + 1
        d7 = np.array([lr["hybrid"][b] - lr["data_driven"][b] for b in hr.BOTH_MODES])
        d5 = np.array([lr["hybrid"][b] - lr["data_driven"][b] for b in both_sound_set])
        inner7.append(float(d7.mean()))
        full7.append(float(rng.choice(d7, size=len(d7), replace=True).mean()))
        inner5.append(float(d5.mean()))
        full5.append(float(rng.choice(d5, size=len(d5), replace=True).mean()))
    return {"block": block, "replicates": reps,
            "outcome_counts_per_benchmark": outcome,
            "arm_count_histogram_sound_unsound_fallback": count_hist,
            "slack_all7": {"interval95_full": interval(full7), "interval95_inner": interval(inner7)},
            "slack_both_sound_set": {"benchmarks": list(both_sound_set), "interval95_full": interval(full5),
                                     "interval95_inner": interval(inner5)}}


# D. Same-quantile comparison.

def same_q_point(data, method, q):
    per = {}
    for b in hr.BOTH_MODES:
        rh, okh = bound_at(b, data[(b, "hybrid", method)], q)
        rd, okd = bound_at(b, data[(b, "data_driven", method)], q)
        per[b] = {"log_ratio_hybrid": rh, "log_ratio_data_driven": rd, "D": rh - rd,
                  "sound_hybrid": okh, "sound_data_driven": okd}
    return per


def same_q_boot(data, method, qlist, block, reps, seed, subsets):
    """One block resample per cell and replicate, read at every q in qlist; subsets[q] is fixed in advance."""
    rng = np.random.default_rng(seed)
    acc = {q: {"full7": [], "inner7": [], "fulls": [], "inners": [], "sound": {"hybrid": [], "data_driven": []}} for q in qlist}
    for _ in range(reps):
        cells = {}
        for b in hr.BOTH_MODES:
            for mode in hr.MODES:
                x = data[(b, mode, method)]
                cells[(b, mode)] = sorted_cell(b, x[qrule.block_resample(len(x), block, rng)])
        for q in qlist:
            d, sc = {}, {"hybrid": 0, "data_driven": 0}
            for b in hr.BOTH_MODES:
                lr = {}
                for mode in hr.MODES:
                    r, snd = cells[(b, mode)]
                    k = qrule.rank_at(q, len(r))
                    lr[mode] = float(r[k])
                    sc[mode] += bool(snd[k])
                d[b] = lr["hybrid"] - lr["data_driven"]
            a = acc[q]
            for mode in hr.MODES:
                a["sound"][mode].append(sc[mode])
            v7 = np.array([d[b] for b in hr.BOTH_MODES])
            a["inner7"].append(float(v7.mean()))
            a["full7"].append(float(rng.choice(v7, size=7, replace=True).mean()))
            if subsets[q]:
                vs = np.array([d[b] for b in subsets[q]])
                a["inners"].append(float(vs.mean()))
                a["fulls"].append(float(rng.choice(vs, size=len(vs), replace=True).mean()))
    out = {}
    for q in qlist:
        a = acc[q]
        full7 = interval(a["full7"])
        o = {"block": block, "replicates": reps,
             "all7": {"interval95_full": full7, "interval95_inner": interval(a["inner7"]),
                      "ratio_interval95_full": [float(np.exp(v)) for v in full7]},
             "sound_count_of_7_mean": {m: float(np.mean(v)) for m, v in a["sound"].items()}}
        if subsets[q]:
            fs = interval(a["fulls"])
            o["both_sound_subset"] = {"benchmarks": list(subsets[q]), "interval95_full": fs,
                                      "interval95_inner": interval(a["inners"]),
                                      "ratio_interval95_full": [float(np.exp(v)) for v in fs]}
        out[str(q)] = o
    return out


# F. Appendix Tables 2 to 11.

ROW = re.compile(r"\b(Opt|BayesWC|BayesPC)\b\s+(.*)$")


def parse_tables(text):
    """Printed gap percentiles: {table: {"benchmark", "rows": [[method, size, [6 values or None]]]}}."""
    lines = text.splitlines()
    out = {}
    for t, bench in TABLES.items():
        start = next(i for i, ln in enumerate(lines) if re.search(rf"Table {t}\. Estimation gaps", ln))
        rows = []
        for ln in lines[start + 1:]:
            m = ROW.search(ln)
            if not m:
                continue
            toks = m.group(2).split()
            vals = [None if tok == "∅" else float(tok.replace("\u2212", "-")) for tok in toks]
            rows.append([m.group(1).lower(), [10, 100, 1000][len(rows) // 3], vals])
            if len(rows) == 9:
                break
        out[t] = {"benchmark": bench, "rows": rows}
    return out


def audit_tables(data_all, printed, tol=0.005 + 1e-9):
    """Compare printed percentiles with the released draws; find which released benchmark each table matches."""
    released = {}
    for b in hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY:
        if hr.SPECS[b]["truth"] is None:
            continue
        for mode in hr.MODES:
            for m in hr.METHODS:
                if (b, mode, m) in data_all:
                    released[(b, mode, m)] = hr.gap_percentiles(b, data_all[(b, mode, m)])
    report = {}
    for t, tab in printed.items():
        def compare(bench):
            hits, total, worst = 0, 0, []
            for method, n, vals in tab["rows"]:
                for mi, mode in enumerate(hr.MODES):
                    pv = vals[3 * mi: 3 * mi + 3]
                    if any(v is None for v in pv) or (bench, mode, method) not in released:
                        continue
                    ours = released[(bench, mode, method)][n]
                    for p, o in zip(pv, ours):
                        total += 1
                        if abs(p - o) <= tol:
                            hits += 1
                        else:
                            worst.append({"method": method, "mode": mode, "n": n, "printed": p, "released": round(o, 4)})
            return hits, total, worst
        own = compare(tab["benchmark"]) if hr.SPECS[tab["benchmark"]]["truth"] is not None else None
        best = {}
        for b in hr.BOTH_MODES + hr.DATA_DRIVEN_ONLY:
            if hr.SPECS[b]["truth"] is None:
                continue
            h, n, _ = compare(b)
            if n:
                best[b] = [h, n]
        report[str(t)] = {"benchmark": tab["benchmark"],
                          "printed_numbers": sum(1 for _, _, v in tab["rows"] for x in v if x is not None),
                          "own_benchmark": None if own is None else {"matched": own[0], "of": own[1], "mismatches": own[2]},
                          "match_counts_against_each_released_benchmark": best}
    dup = []
    keys = sorted(printed)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            va = [x for _, _, v in printed[a]["rows"] for x in v]
            vb = [x for _, _, v in printed[b]["rows"] for x in v]
            same = sum(1 for x, y in zip(va, vb) if x is not None and x == y)
            if same:
                dup.append({"tables": [a, b], "identical_numbers": same, "of": sum(1 for x in va if x is not None)})
    return {"tables": report, "identical_number_pairs": dup}
