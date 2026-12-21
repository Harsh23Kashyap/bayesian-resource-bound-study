"""Second implementation of AMENDMENT-2 analyses A to F, for the validation stage.

Written from AMENDMENT-2.md, PROTOCOL.md, the paper's definitions (soundness by the leading
coefficient, Table 1; relative gap (predicted - true) / true on the Appendix C size paths) and the
released posterior samples. Nothing from src/ or scripts/ is imported. Cell loading, the size-path
formulas and the sealed rule come from validate/validate_hybrid.py (the earlier validator).
Point values are compared exactly (relative 1e-9); bootstrap intervals use an independent RNG
stream and are compared within stated Monte Carlo tolerances.

Usage: python validate/validate_amendment2.py <benchmark_suite> <run_name> <out.json> [--reps N]
"""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "../../toolkit")
import validate_hybrid as vh  # noqa: E402
from prt import integrity  # noqa: E402

BOTH = vh.BOTH
MODES = ("data_driven", "hybrid")
METHODS = ("bayeswc", "bayespc")
BLOCKS = {"bayeswc": (25, 50, 100), "bayespc": (10, 25, 50)}
CS = (1.25, 2.0, 4.0, 10.0, 100.0, 1000.0)
SAME_Q = (0.5, 0.9, 0.95)
TOL_FRAC = 0.03     # bootstrap endpoint of a fraction
TOL_LOG_CELL = 0.15  # bootstrap endpoint of a per-benchmark log quantity
TOL_LOG_MEAN = 0.35  # bootstrap endpoint of a mean over benchmarks (7 units, coarse percentiles)
TOL_SHARE = 0.015   # share of replicates with an outcome
SEED0 = 2026121090


def close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


# cells

class Cell:
    def __init__(self, b, c):
        self.b = b
        self.lead = c[vh.SPEC[b][1]].astype(float)
        self.true = vh.SPEC[b][2]
        self.r = np.log(vh.predicted(b, c, 1000) / vh.truth(b, 1000))
        self.c = c

    @property
    def M(self):
        return self.lead.size


def prep(cells):
    return {k: Cell(k[0], v["c"]) for k, v in cells.items() if k[2] in METHODS and k[0] in BOTH}


def u_lead(lead, true):
    s = lead >= true
    return None if not s.any() else float(np.mean(~s))


def pick(lead, r, true, q):
    o = np.argsort(lead, kind="stable")
    k = min(int(math.ceil(q * o.size)), o.size - 1)
    return float(r[o[k]]), bool(lead[o[k]] >= true), k


def stats(lead, r, true):
    s = lead >= true
    out = {"sound_fraction": float(np.mean(s)),
           "F": {str(c): float(np.mean(s & (r <= math.log(c)))) for c in CS},
           "median_log_ratio_sound": float(np.median(r[s])) if s.any() else None}
    return out


def diff(h, d):
    return {"sound_fraction": h["sound_fraction"] - d["sound_fraction"],
            "F": {k: h["F"][k] - d["F"][k] for k in h["F"]},
            "median_log_ratio_sound": None if h["median_log_ratio_sound"] is None or d["median_log_ratio_sound"] is None
            else h["median_log_ratio_sound"] - d["median_log_ratio_sound"]}


def flat(s):
    out = {"sound_fraction": s["sound_fraction"], "median_log_ratio_sound": s["median_log_ratio_sound"]}
    out.update({f"F/{k}": v for k, v in s["F"].items()})
    return out


def blocks_of(M, L):
    return [np.arange(s, min(s + L, M)) for s in range(0, M, L)]


def resample(rng, blk):
    return np.concatenate([blk[i] for i in rng.integers(0, len(blk), len(blk))])


def pct(x):
    x = [v for v in x if v is not None]
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))] if x else None


# A

def acf(x, k):
    x = np.asarray(x, float) - np.mean(x)
    den = float(np.dot(x, x))
    return None if den == 0 else float(np.dot(x[:-k], x[k:]) / den)


def ess_geyer(x):
    x = np.asarray(x, float)
    n = x.size
    xc = x - x.mean()
    v = float(np.dot(xc, xc)) / n
    if v == 0:
        return None
    f = np.fft.rfft(xc, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n] / n / v
    pairs = []
    t = 0
    while 2 * t + 1 < n:
        p = ac[2 * t] + ac[2 * t + 1]
        if p <= 0:
            break
        pairs.append(p)
        t += 1
    for i in range(1, len(pairs)):
        pairs[i] = min(pairs[i], pairs[i - 1])
    tau = -1.0 + 2.0 * sum(pairs)
    return float(n / tau)


def part_a(P, sealed):
    out = {"identity": {}, "cost_u": {}, "mixing": {}}
    for mode in MODES:
        for m in METHODS:
            arm = f"{mode}/{m}"
            us = {b: u_lead(P[(b, mode, m)].lead, P[(b, mode, m)].true) for b in BOTH}
            for rank in (0, 1):
                src = sealed["arms"][arm] if rank == 0 else sealed["secondary"]["level_rank_1"]["arms"][arm]
                rec = {}
                for h in BOTH:
                    train = [us[b] for b in BOTH if b != h]
                    if any(x is None for x in train):
                        rec[h] = {"u": us[h], "q": None, "predicted": "fallback", "actual": "fallback"}
                        continue
                    q = sorted(train, reverse=True)[rank]
                    cell = P[(h, mode, m)]
                    k = min(int(math.ceil(q * cell.M)), cell.M - 1)
                    nuns = int(np.sum(cell.lead < cell.true))
                    _, snd, _ = pick(cell.lead, cell.r, cell.true, q)
                    rec[h] = {"u": us[h], "q": q, "rank": k, "unsound_draws": nuns, "draws": cell.M,
                              "predicted": "sound" if k >= nuns else "unsound", "actual": "sound" if snd else "unsound"}
                out["identity"][f"{arm}/level_rank_{rank}"] = {
                    "per_benchmark": rec,
                    "identity_holds": all(r["predicted"] == r["actual"] for r in rec.values()),
                    "agrees_with_sealed": all(rec[b]["predicted"] == src[b]["outcome"] for b in BOTH),
                    "unsound": sum(r["predicted"] == "unsound" for r in rec.values())}
            cu = {}
            for b in BOTH:
                cell = P[(b, mode, m)]
                o = np.argsort(cell.r, kind="stable")
                s = cell.lead[o] >= cell.true
                if not s[-1]:
                    u = None
                else:
                    bad = np.nonzero(~s)[0]
                    u = 0.0 if bad.size == 0 else float((bad[-1] + 1) / s.size)
                cu[b] = {"u_cost": u, "highest_cost_draw_sound": bool(s[-1]), "sound_draws": int(s.sum()), "draws": int(s.size)}
            out["cost_u"][arm] = cu
            for b in BOTH:
                cell = P[(b, mode, m)]
                ind = (cell.lead >= cell.true).astype(float)
                out["mixing"][f"{b}/{mode}/{m}"] = {"draws": cell.M, "lag1_autocorr_lead": acf(cell.lead, 1),
                                                    "lag25_autocorr_lead": acf(cell.lead, 25), "lag50_autocorr_lead": acf(cell.lead, 50),
                                                    "ess_lead": ess_geyer(cell.lead), "ess_sound_indicator": ess_geyer(ind)}
    return out


# B

def part_b_point(P):
    out = {}
    grid = np.logspace(0, 5, 41)
    for m in METHODS:
        for b in BOTH:
            h, d = P[(b, "hybrid", m)], P[(b, "data_driven", m)]
            sh, sd = stats(h.lead, h.r, h.true), stats(d.lead, d.r, d.true)
            curve = {mode: [float(np.mean((P[(b, mode, m)].lead >= P[(b, mode, m)].true) & (P[(b, mode, m)].r <= math.log(c))))
                            for c in grid] for mode in MODES}
            out[f"{b}/{m}"] = {"hybrid": sh, "data_driven": sd, "diff": diff(sh, sd), "grid": grid.tolist(), "curve": curve}
    return out


def part_b_boot(P, reps, seed):
    out = {}
    for m in METHODS:
        for b in BOTH:
            h, d = P[(b, "hybrid", m)], P[(b, "data_driven", m)]
            out[f"{b}/{m}"] = {}
            for L in BLOCKS[m]:
                seed += 1
                rng = np.random.default_rng(seed)
                bh, bd = blocks_of(h.M, L), blocks_of(d.M, L)
                acc = {"hybrid": [], "data_driven": [], "diff": []}
                for _ in range(reps):
                    ih, idd = resample(rng, bh), resample(rng, bd)
                    sh, sd = stats(h.lead[ih], h.r[ih], h.true), stats(d.lead[idd], d.r[idd], d.true)
                    acc["hybrid"].append(flat(sh))
                    acc["data_driven"].append(flat(sd))
                    acc["diff"].append(flat(diff(sh, sd)))
                out[f"{b}/{m}"][str(L)] = {g: {k: pct([x[k] for x in v]) for k in v[0]} for g, v in acc.items()}
    return out, seed


# C and D

def mean_or_none(v):
    return float(np.mean(v)) if v else None


def outer(rng, vals):
    idx = rng.integers(0, len(vals), len(vals))
    return float(np.mean([vals[i] for i in idx]))


def part_c_fixed(P, rule, both, reps, seed):
    qs = {(b, mode): rule["arms"][f"{mode}/bayeswc"][b]["q"] for b in BOTH for mode in MODES}
    out = {}
    for L in BLOCKS["bayeswc"]:
        seed += 1
        rng = np.random.default_rng(seed)
        blk = {(b, mode): blocks_of(P[(b, mode, "bayeswc")].M, L) for b in BOTH for mode in MODES}
        acc = {"all7": {"inner": [], "full": [], "unsound": 0}, "subset": {"inner": [], "full": [], "unsound": 0}}
        per = {b: [] for b in BOTH}
        for _ in range(reps):
            dj, uns = {}, {}
            for b in BOTH:
                lr, ok = [], True
                for mode in MODES:
                    cell = P[(b, mode, "bayeswc")]
                    i = resample(rng, blk[(b, mode)])
                    r, s, _ = pick(cell.lead[i], cell.r[i], cell.true, qs[(b, mode)])
                    lr.append(r)
                    ok = ok and s
                dj[b] = lr[1] - lr[0]
                uns[b] = not ok
                per[b].append(dj[b])
            for name, bs in (("all7", BOTH), ("subset", both)):
                vals = [dj[b] for b in bs]
                acc[name]["inner"].append(float(np.mean(vals)))
                acc[name]["full"].append(outer(rng, vals))
                acc[name]["unsound"] += any(uns[b] for b in bs)
        out[str(L)] = {"per_benchmark_inner": {b: pct(v) for b, v in per.items()},
                       **{n: {"inner": pct(a["inner"]), "full": pct(a["full"]), "replicates_with_an_unsound_report": a["unsound"]}
                          for n, a in acc.items()}}
    return out, seed


def part_c_refit(P, both, reps, seed):
    out = {}
    for m in METHODS:
        for L in BLOCKS[m]:
            seed += 1
            rng = np.random.default_rng(seed)
            blk = {(b, mode): blocks_of(P[(b, mode, m)].M, L) for b in BOTH for mode in MODES}
            counts = {mode: {b: {"sound": 0, "unsound": 0, "fallback": 0} for b in BOTH} for mode in MODES}
            hist = {mode: {} for mode in MODES}
            sl = {"all7": {"inner": [], "full": []}, "both": {"inner": [], "full": []}}
            for _ in range(reps):
                rs = {}
                for b in BOTH:
                    for mode in MODES:
                        cell = P[(b, mode, m)]
                        i = resample(rng, blk[(b, mode)])
                        rs[(b, mode)] = (cell.lead[i], cell.r[i], cell.true)
                lr = {}
                for mode in MODES:
                    us = {b: u_lead(rs[(b, mode)][0], rs[(b, mode)][2]) for b in BOTH}
                    tally = [0, 0, 0]
                    for h in BOTH:
                        train = [us[b] for b in BOTH if b != h]
                        lead, r, true = rs[(h, mode)]
                        if any(x is None for x in train):
                            counts[mode][h]["fallback"] += 1
                            tally[2] += 1
                            lr[(h, mode)] = pick(lead, r, true, 1.0)[0]
                            continue
                        v, s, _ = pick(lead, r, true, max(train))
                        lr[(h, mode)] = v
                        counts[mode][h]["sound" if s else "unsound"] += 1
                        tally[0 if s else 1] += 1
                    key = f"({tally[0]}, {tally[1]}, {tally[2]})"
                    hist[mode][key] = hist[mode].get(key, 0) + 1
                dj = {b: lr[(b, "hybrid")] - lr[(b, "data_driven")] for b in BOTH}
                for name, bs in (("all7", BOTH), ("both", both)):
                    vals = [dj[b] for b in bs]
                    sl[name]["inner"].append(float(np.mean(vals)))
                    sl[name]["full"].append(outer(rng, vals))
            out[f"{m}/{L}"] = {"counts": counts, "hist": hist,
                               "slack_all7": {k: pct(v) for k, v in sl["all7"].items()},
                               "slack_both": {k: pct(v) for k, v in sl["both"].items()}}
    return out, seed


def part_d_point(P):
    out = {}
    for m in METHODS:
        for q in SAME_Q:
            pt = {}
            for b in BOTH:
                h, d = P[(b, "hybrid", m)], P[(b, "data_driven", m)]
                rh, shh, _ = pick(h.lead, h.r, h.true, q)
                rd, sdd, _ = pick(d.lead, d.r, d.true, q)
                pt[b] = {"log_ratio_hybrid": rh, "log_ratio_data_driven": rd, "D": rh - rd, "sound_hybrid": shh, "sound_data_driven": sdd}
            sub = [b for b in BOTH if pt[b]["sound_hybrid"] and pt[b]["sound_data_driven"]]
            mean7 = float(np.mean([pt[b]["D"] for b in BOTH]))
            out[f"{m}/{q}"] = {"point": pt, "mean_D_all7": mean7, "ratio_all7": math.exp(mean7), "both_sound_subset": sub,
                               "mean_D_both_sound": mean_or_none([pt[b]["D"] for b in sub])}
    return out


def part_d_boot(P, dpt, reps, seed):
    out = {}
    for m in METHODS:
        for L in BLOCKS[m]:
            seed += 1
            rng = np.random.default_rng(seed)
            blk = {(b, mode): blocks_of(P[(b, mode, m)].M, L) for b in BOTH for mode in MODES}
            acc = {q: {"all7": {"inner": [], "full": []}, "sub": {"inner": [], "full": []}, "sound": {"hybrid": 0, "data_driven": 0}}
                   for q in SAME_Q}
            for _ in range(reps):
                rs = {}
                for b in BOTH:
                    for mode in MODES:
                        cell = P[(b, mode, m)]
                        i = resample(rng, blk[(b, mode)])
                        rs[(b, mode)] = (cell.lead[i], cell.r[i], cell.true)
                for q in SAME_Q:
                    dj = {}
                    for b in BOTH:
                        rh, sh, _ = pick(*rs[(b, "hybrid")], q)
                        rd, sd, _ = pick(*rs[(b, "data_driven")], q)
                        dj[b] = rh - rd
                        acc[q]["sound"]["hybrid"] += sh
                        acc[q]["sound"]["data_driven"] += sd
                    sub = dpt[f"{m}/{q}"]["both_sound_subset"]
                    for name, bs in (("all7", BOTH), ("sub", sub)):
                        if not bs:
                            continue
                        vals = [dj[b] for b in bs]
                        acc[q][name]["inner"].append(float(np.mean(vals)))
                        acc[q][name]["full"].append(outer(rng, vals))
            for q in SAME_Q:
                a = acc[q]
                out[f"{m}/{q}/{L}"] = {"all7": {k: pct(v) for k, v in a["all7"].items()},
                                       "sub": {k: pct(v) for k, v in a["sub"].items()},
                                       "sound_count_of_7_mean": {k: v / reps for k, v in a["sound"].items()}}
    return out, seed


# E

def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}/{i}")
    else:
        yield path, x


def validator_replay(cells):
    """The earlier validator's bootstrap (validate_hybrid.bootstrap), same RNG calls, with counters added."""
    prepd = {}
    for b in BOTH:
        for mode in MODES:
            c = cells[(b, mode, "bayeswc")]["c"]
            prepd[(b, mode)] = (c, blocks_of(c.shape[1], 50))
    full, hist, dropped, single_kept = [], {}, 0, 0
    for seed in (1, 2, 3, 4):
        rng = np.random.default_rng(10_000 + seed)
        for _ in range(1000):
            cs = {k: c[:, np.concatenate([blk[i] for i in rng.integers(0, len(blk), len(blk))])] for k, (c, blk) in prepd.items()}
            u = {k: vh.critical(k[0], v, "lead") for k, v in cs.items()}
            dj = {}
            for h in BOTH:
                lr = []
                for mode in MODES:
                    train = [u[(b, mode)] for b in BOTH if b != h]
                    if any(x is None for x in train):
                        break
                    c = cs[(h, mode)]
                    o = np.argsort(c[vh.SPEC[h][1]], kind="stable")
                    r = min(int(math.ceil(max(train) * o.size)), o.size - 1)
                    lr.append(float(np.log(vh.predicted(h, c[:, o[r]], 1000) / vh.truth(h, 1000))))
                if len(lr) == 2:
                    dj[h] = lr[1] - lr[0]
            hist[str(len(dj))] = hist.get(str(len(dj)), 0) + 1
            if not dj:
                continue
            idx = rng.integers(0, len(BOTH), len(BOTH))
            vals = [dj[BOTH[i]] for i in idx if BOTH[i] in dj]
            if vals:
                full.append(float(np.mean(vals)))
                single_kept += len(dj) == 1
            else:
                dropped += 1
    return {"kept": len(full), "dropped": dropped, "pairs_hist": hist, "single_kept": single_kept,
            "interval": [float(np.percentile(full, 2.5)), float(np.percentile(full, 97.5))]}


# F

TABLE_BENCH = {2: "MapAppend", 3: "BubbleSort", 4: "Concat", 5: "EvenSplitOddTail", 6: "InsertionSort2",
               7: "MedianOfMedians", 8: "QuickSelect", 9: "QuickSort", 10: "Round", 11: "ZAlgorithm"}
NUM = r"-?\d+(?:\.\d+)?"
# Table 5 (EvenOddTail) has no closed-form worst case; Round's true worst-case cost is not written in the paper,
# so Table 10 is not recomputed independently (the producer's encoding is not imported).
UNCHECKED_TABLES = (5, 10)


def parse_tables(text):
    lines = text.splitlines()
    out = {}
    for t in TABLE_BENCH:
        start = next(i for i, ln in enumerate(lines) if re.search(rf"Table {t}\. Estimation gaps", ln))
        rows = []
        for ln in lines[start + 1:start + 40]:
            m = re.match(rf"^\s*(?:\([^)]*\)\s+|\d+\s+)?(Opt|BayesWC|BayesPC)\s+((?:(?:{NUM}|\u2205)\s*)+)$", ln)
            if m:
                rows.append((m.group(1).lower(), [None if x == "\u2205" else float(x) for x in m.group(2).split()]))
            if len(rows) == 9:
                break
        sizes = [10] * 3 + [100] * 3 + [1000] * 3
        out[t] = [(meth, n, nums) for (meth, nums), n in zip(rows, sizes)]
    return out


def truth_all(b, n):
    """vh.truth for the 7 benchmarks; BubbleSort and Round use the earlier validator's true leading
    coefficient on the same basis (2 x n(n-1)/2 and 1 x n). Only checked by whether Tables 3 and 10 match."""
    n = np.asarray(n, dtype=float)
    if b == "BubbleSort":
        return n * (n - 1)
    if b == "Round":
        return n
    return vh.truth(b, n)


def released(cells, b, n):
    res = []
    modes = MODES if b in BOTH else ("data_driven",)
    for meth in ("opt", "bayeswc", "bayespc"):
        for mode in modes:
            c = cells[(b, mode, meth)]["c"]
            g = (vh.predicted(b, c, n) - vh.truth(b, n)) / vh.truth(b, n)
            res.append(np.percentile(g, [5, 50, 95]).tolist())
    return res


def audit_tables(cells, printed):
    closed = [b for b in BOTH + ["BubbleSort", "Round"]]
    tol = 0.005 + 1e-9
    vals = {}
    for t, rows in printed.items():
        vals[t] = [x for _, _, nums in rows for x in nums if x is not None]
    out = {}
    for t, rows in printed.items():
        counts = {}
        for b in closed:
            hit, tot = 0, 0
            for meth, n, nums in rows:
                modes = MODES if b in BOTH else ("data_driven",)
                rel = []
                for mode in modes:
                    c = cells[(b, mode, meth)]["c"]
                    g = (vh.predicted(b, c, n) - truth_all(b, n)) / truth_all(b, n)
                    rel += np.percentile(g, [5, 50, 95]).tolist()
                k = min(len(rel), len(nums))
                pairs = [(a, x) for a, x in zip(nums[:k], rel[:k]) if a is not None]
                hit += sum(abs(a - x) <= tol for a, x in pairs)
                tot += len(pairs)
            counts[b] = [hit, tot]
        out[t] = {"benchmark": TABLE_BENCH[t], "printed_numbers": len(vals[t]),
                  "own": counts.get(TABLE_BENCH[t]), "against": counts}
    shared = {}
    ts = sorted(printed)
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            k = min(len(vals[a]), len(vals[b]))
            shared[f"{a}-{b}"] = sum(x == y for x, y in zip(vals[a][:k], vals[b][:k]))  # position by position
    return out, shared


def input_digest(root):
    h = hashlib.sha256()
    count = 0
    keys = sorted((b, mode, m) for b in BOTH + vh.DD_ONLY for mode in (MODES if b in BOTH else ("data_driven",))
                  for m in ("opt", "bayeswc", "bayespc"))
    for b, mode, m in keys:
        for name in ("config.json", "inference_result.json", "input_data.json"):
            with open(os.path.join(root, b, "bin", mode, m, name), "rb") as f:
                h.update(f"{b}/{mode}/{m}/{name}".encode())
                h.update(hashlib.sha256(f.read()).digest())
            count += 1
    return count, h.hexdigest()


# recomputation and checks

def point_part(cells, sealed):
    P = prep(cells)
    both_rule = vh.run_rule(cells)
    both = [b for b in BOTH if both_rule["arms"]["hybrid/bayeswc"][b]["outcome"] == "sound"
            and both_rule["arms"]["data_driven/bayeswc"][b]["outcome"] == "sound"]
    return {"P": P, "A": part_a(P, sealed), "B": part_b_point(P), "rule": both_rule, "both": both,
            "rule_rank2": vh.run_rule(cells, rank=2), "rule_cost": vh.run_rule(cells, by="cost"), "D": part_d_point(P)}


def within(a, b, tol):
    if a is None or b is None:
        return a is None and b is None
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def excl0(iv):
    return iv is not None and (iv[0] > 0 or iv[1] < 0)


def check_all(prod, mine, boot, extra):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})

    # hashes, seals, inputs
    add("input digest of the 153 released files equals the producer's", extra["digest"] == (prod["input_files"], prod["input_sha256"]),
        f"{extra['digest'][0]} files, {extra['digest'][1][:16]}")
    add("sealed extension.json hash equals the producer's record", extra["sealed_sha"] == prod["sealed_extension_sha256"], extra["sealed_sha"][:16])
    add("both seals intact (PROTOCOL and AMENDMENT-2)", not extra["seal_problems"], extra["seal_problems"])
    add("10,000 replicates and seed base as in AMENDMENT-2", prod["reps"] == 10000 and prod["seed_base"] == 2026121000,
        f"{prod['reps']}, {prod['seed_base']}")

    # primary from my rule
    r = mine["rule"]
    add("sealed primary recomputed from the released draws (mean D over 7, -0.501)",
        close(r["mean"], extra["sealed"]["primary"]["mean_log_ratio_diff"], 1e-9) and abs(r["mean"] + 0.501) < 5e-4, f"{r['mean']:.6f}")

    # A identity
    bad, n_rec, n_identity = [], 0, 0
    for key, rec in mine["A"]["identity"].items():
        pr = prod["A_identity"][key]
        rank = int(key[-1])
        for b in BOTH:
            m, p = rec["per_benchmark"][b], pr["per_benchmark"][b]
            n_rec += 1
            for f in ("u", "q", "rank", "unsound_draws", "draws"):
                if f in p or f in m:
                    if not close(m.get(f), p.get(f)):
                        bad.append(f"{key}/{b}/{f}: {m.get(f)} vs {p.get(f)}")
            if m["predicted"] != p["predicted"]:
                bad.append(f"{key}/{b}/predicted: {m['predicted']} vs {p['predicted']}")
            n_identity += m["predicted"] == m["actual"]
        if rec["unsound"] != pr["unsound"] or pr["unsound"] > rank + 1 or pr["max_unsound_by_construction"] != rank + 1:
            bad.append(f"{key}: unsound {rec['unsound']} vs {pr['unsound']}")
        if pr["agrees_with_sealed_outcomes"] is not True or not rec["agrees_with_sealed"]:
            bad.append(f"{key}: sealed agreement")
        if rank == 0 and rec["unsound"] == 1:
            us = {b: rec["per_benchmark"][b]["u"] for b in BOTH}
            top = max(us, key=lambda k: us[k])
            uns = [b for b in BOTH if rec["per_benchmark"][b]["predicted"] == "unsound"]
            if uns != [top] or sorted(us.values())[-2] >= us[top]:
                bad.append(f"{key}: unsound benchmark is not the unique largest u")
    add("A: 56 held-out records (4 arms x 2 level ranks x 7) recomputed; predicted outcome from the 7 u values equals the selected draw's soundness and the sealed outcome; at most rank+1 unsound, and it is the unique largest u",
        not bad and n_rec == 56 and n_identity == 56, f"records {n_rec}, identity holds {n_identity}; " + "; ".join(bad[:6]))
    bad = []
    for arm, rec in mine["A"]["cost_u"].items():
        for b in BOTH:
            m, p = rec[b], prod["A_cost_order_u"][arm][b]
            for f in ("u_cost", "highest_cost_draw_sound", "sound_draws", "draws"):
                if not (close(m[f], p[f]) if isinstance(m[f], float) or m[f] is None else m[f] == p[f]):
                    bad.append(f"{arm}/{b}/{f}: {m[f]} vs {p[f]}")
    add("A: cost-order u (C14 definition) recomputed for 28 cells", not bad, "; ".join(bad[:6]))
    pairs = mine["rule_cost"]["D"]
    add("A: cost-order rule leaves one BayesWC pair, Concat, D -7.93",
        set(pairs) == set(prod["A_cost_order_single_pair"]) and all(close(pairs[b], prod["A_cost_order_single_pair"][b]) for b in pairs),
        {b: round(v, 4) for b, v in pairs.items()})
    worst_ac, worst_ess, nulls = 0.0, 0.0, []
    for k, m in mine["A"]["mixing"].items():
        p = prod["mixing"][k]
        for f in ("lag1_autocorr_lead", "lag25_autocorr_lead", "lag50_autocorr_lead"):
            worst_ac = max(worst_ac, float("inf") if m[f] is None or p[f] is None else abs(m[f] - p[f]))
        for f in ("ess_lead", "ess_sound_indicator"):
            if (m[f] is None) != (p[f] is None):
                nulls.append(f"{k}/{f}")
            elif m[f] is not None:
                worst_ess = max(worst_ess, abs(m[f] - p[f]) / p[f])
    add("A: mixing of 28 cells (lag 1, 25, 50 autocorrelation within 1e-9; Geyer ESS within 5 percent)",
        worst_ac < 1e-9 and worst_ess < 0.05 and not nulls, f"largest autocorrelation gap {worst_ac:.2e}, largest relative ESS gap {worst_ess:.4f}, null mismatches {nulls}")
    pc = [v["lag1_autocorr_lead"] for k, v in mine["A"]["mixing"].items() if k.endswith("bayespc")]
    add("A: BayesPC lag-1 autocorrelation range -0.35 to 0.95 as stated", round(min(pc), 2) == -0.35 and round(max(pc), 2) == 0.95,
        f"{min(pc):.3f} to {max(pc):.3f}")

    # B point
    bad = []
    for key, m in mine["B"].items():
        p = prod["B_per_benchmark"][key]
        for g in ("hybrid", "data_driven", "diff"):
            a, b = flat(m[g]), flat(p["point"][g])
            for f in a:
                if not close(a[f], b[f]):
                    bad.append(f"{key}/{g}/{f}: {a[f]} vs {b[f]}")
        if not all(close(x, y) for x, y in zip(m["grid"], p["curve"]["cost_multiples"])) or len(p["curve"]["cost_multiples"]) != 41:
            bad.append(f"{key}: grid")
        for mode in MODES:
            if not all(close(x, y) for x, y in zip(m["curve"][mode], p["curve"][mode])):
                bad.append(f"{key}: curve {mode}")
    add("B: 14 benchmark-method point records (S, F at 6 multiples, median log slack of sound draws, differences, 41-point curves) recomputed exactly",
        not bad and len(mine["B"]) == 14, "; ".join(bad[:6]))
    wc_s = [mine["B"][f"{b}/bayeswc"]["diff"]["sound_fraction"] for b in BOTH]
    pc_s = [mine["B"][f"{b}/bayespc"]["diff"]["sound_fraction"] for b in BOTH]
    add("B: hybrid sound-draw fraction higher on 7 of 7 benchmarks in both methods; BayesWC differences 0.29 to 0.98",
        all(x > 0 for x in wc_s + pc_s) and round(min(wc_s), 2) == 0.29 and round(max(wc_s), 2) == 0.98, f"BayesWC {min(wc_s):.3f} to {max(wc_s):.3f}, BayesPC {min(pc_s):.3f} to {max(pc_s):.3f}")

    # C1 and D point
    pb = prod["C_both_sound"]
    dd = mine["rule"]["D"]
    md = float(np.mean([dd[b] for b in mine["both"]]))
    add("C1: both-sound set (5 pairs) and its mean D -1.11, ratio 0.33, from my rule",
        mine["both"] == pb["benchmarks"] and close(md, pb["mean_D"]) and close(math.exp(md), pb["ratio"]), f"{mine['both']}, {md:.4f}, {math.exp(md):.4f}")
    bad = []
    for key, m in mine["D"].items():
        p = prod["D_same_quantile"][key]
        for b in BOTH:
            for f, v in m["point"][b].items():
                if not (close(v, p["point"][b][f]) if isinstance(v, float) else v == p["point"][b][f]):
                    bad.append(f"{key}/{b}/{f}")
        for f in ("mean_D_all7", "ratio_all7", "mean_D_both_sound"):
            if not close(m[f], p[f]):
                bad.append(f"{key}/{f}: {m[f]} vs {p[f]}")
        if m["both_sound_subset"] != p["both_sound_subset"]:
            bad.append(f"{key}/subset")
    add("D: same-quantile point records (2 methods x 3 quantiles x 7 benchmarks) recomputed exactly", not bad, "; ".join(bad[:6]))

    # E
    e = prod["E_reconcile"]
    add("E: extension.json leaf fields 588, 587 without /seconds, in main, rerun and rerun2",
        extra["leaves"] == e["extension_leaf_fields"] and all(v == {"all": 588, "excluding_/seconds": 587} for v in extra["leaves"].values()), extra["leaves"])
    rp, vr = extra["replay"], e["validator_bootstrap_replay"]
    add("E: replay of the earlier validator's bootstrap gives 3,931 of 4,000 kept, 69 dropped, 173 single-pair (104 kept), upper end 4.254",
        rp["kept"] == vr["kept"] == 3931 and rp["dropped"] == vr["dropped_because_outer_draw_hit_no_reporting_benchmark"] == 69
        and rp["pairs_hist"] == vr["pairs_per_replicate"] and rp["single_kept"] == vr["single_pair_replicates_kept"]
        and within(rp["interval"], vr["interval95_full"], 1e-9) and round(rp["interval"][1], 3) == 4.254, rp)
    q = e["protocol_question_section"]
    add("E: sealed Question section has 80 words and PROTOCOL.md hash is the sealed one",
        extra["question_words"] == q["words"] == 80 and q["PROTOCOL.md_sha256"] == extra["protocol_sha"] == extra["protocol_sealed_sha"], extra["question_words"])
    add("E: protocol seal time 2026-12-09T01:17:03+0530", e["protocol_seal"] == extra["seal_time"] == "2026-12-09T01:17:03+0530", extra["seal_time"])

    # F
    pf = prod["F_tables"]
    printed = extra["printed"]
    same_parse = all(json.loads(json.dumps([[m, n, v] for m, n, v in printed[t]])) == pf["printed"][str(t)]["rows"] for t in printed)
    add("F: own parser reads the same 10 tables x 9 rows from the paper text", same_parse and len(printed) == 10, len(printed))
    audit, shared = extra["audit"], extra["shared"]
    bad = []
    for t, a in audit.items():
        if t in UNCHECKED_TABLES:
            continue
        p = pf["audit"]["tables"][str(t)]
        if a["own"] is not None and (p["own_benchmark"] is None or [p["own_benchmark"]["matched"], p["own_benchmark"]["of"]] != a["own"]):
            bad.append(f"T{t} own {a['own']} vs {p['own_benchmark']}")
        if {k: list(v) for k, v in p["match_counts_against_each_released_benchmark"].items()} != a["against"]:
            bad.append(f"T{t} against")
    ok_tables = [t for t, a in audit.items() if t not in UNCHECKED_TABLES and a["own"] and a["own"][0] == a["own"][1]]
    n_ok = sum(audit[t]["own"][0] for t in ok_tables)
    p_ok = [int(t) for t, v in pf["audit"]["tables"].items() if v["own_benchmark"] and v["own_benchmark"]["matched"] == v["own_benchmark"]["of"]]
    add("F: printed gap percentiles vs released draws; 7 independently checkable tables (2, 3, 4, 6, 8, 9, 11) match on 351 of 351 numbers; "
        "Table 7 matches 0 of 54 for MedianOfMedians and 54 of 54 for QuickSelect; producer's 8 matching tables include Table 10 (Round), whose true cost is not recomputed here",
        not bad and sorted(ok_tables) == [2, 3, 4, 6, 8, 9, 11] and n_ok == 351 and audit[7]["own"] == [0, 54]
        and audit[7]["against"]["QuickSelect"] == [54, 54] and sorted(p_ok) == [2, 3, 4, 6, 8, 9, 10, 11],
        f"tables matched {sorted(ok_tables)}, numbers {n_ok}; producer {sorted(p_ok)}; " + "; ".join(bad[:4]))
    same_shape = {k: v for k, v in shared.items() if v > 0 and len(extra["printed"][int(k.split("-")[0])]) and
                  sum(x is not None for r in extra["printed"][int(k.split("-")[0])] for x in r[2]) ==
                  sum(x is not None for r in extra["printed"][int(k.split("-")[1])] for x in r[2])}
    prod_pairs = {f"{d['tables'][0]}-{d['tables'][1]}": d["identical_numbers"] for d in pf["audit"]["identical_number_pairs"]}
    add("F: Table 7 repeats Table 8 (54 of 54 identical); the only other overlaps between same-size tables are 2 and 6 (9 numbers, the Opt rows) and 2 and 11 (1)",
        shared["7-8"] == 54 and same_shape == prod_pairs == {"2-6": 9, "2-11": 1, "7-8": 54}, {"mine": same_shape, "producer": prod_pairs})

    if boot is None:
        return checks

    # bootstrap checks (independent RNG stream)
    nb, worst, concl_bad, n_concl = 0, {}, [], 0
    for key, byL in boot["B"].items():
        for L, mb in byL.items():
            pb_ = prod["B_per_benchmark"][key]["bootstrap"][L]
            for g in ("hybrid", "data_driven", "diff"):
                for f, iv in mb[g].items():
                    piv = pb_[g][f]
                    tol = TOL_LOG_CELL if f.startswith("median") else TOL_FRAC
                    if iv is None or piv is None:
                        if (iv is None) != (piv is None):
                            nb += 1
                        continue
                    gap = max(abs(a - b) for a, b in zip(iv, piv))
                    worst[f] = max(worst.get(f, 0), gap)
                    nb += gap > tol
                    if g == "diff":
                        n_concl += 1
                        if excl0(iv) != excl0(piv) and min(abs(x) for x in piv) > tol:
                            concl_bad.append(f"{key}/{L}/{f}")
    add(f"B: per-benchmark block-bootstrap intervals agree with an independent stream (fractions {TOL_FRAC}, median log slack {TOL_LOG_CELL})",
        nb == 0, f"endpoints outside tolerance {nb}; largest gaps {({k: round(v, 3) for k, v in worst.items()})}")
    add("B: interval conclusions (difference excludes 0) agree, except where the producer's endpoint is within tolerance of 0",
        not concl_bad, f"{n_concl} difference intervals; disagreements {concl_bad[:6]}")
    changes = 0
    for key in prod["B_per_benchmark"]:
        bt = prod["B_per_benchmark"][key]["bootstrap"]
        for f in bt[next(iter(bt))]["diff"]:
            changes += len({excl0(bt[L]["diff"][f]) for L in bt}) > 1
    add("B: 0 of 112 producer interval conclusions change with block length", changes == 0, f"{changes} change")

    nb, notes = 0, []
    for L, mb in boot["C2"].items():
        p = prod["C_both_sound"]["fixed_q"][L]
        for b in BOTH:
            if not within(mb["per_benchmark_inner"][b], p["per_benchmark_interval95_inner"][b], TOL_LOG_CELL):
                nb += 1
                notes.append(f"{L}/{b}")
        for mn, pn in (("all7", "all7"), ("subset", "subset")):
            if not within(mb[mn]["inner"], p[pn]["interval95_inner"], TOL_LOG_CELL) or not within(mb[mn]["full"], p[pn]["interval95_full"], TOL_LOG_MEAN):
                nb += 1
                notes.append(f"{L}/{mn}: {[round(x, 3) for x in mb[mn]['full']]} vs {[round(x, 3) for x in p[pn]['interval95_full']]}")
            if abs(mb[mn]["replicates_with_an_unsound_report"] - p[pn]["replicates_with_an_unsound_report"] * extra["reps"] / prod["reps"]) > TOL_SHARE * extra["reps"]:
                nb += 1
                notes.append(f"{L}/{mn} unsound replicates")
    add("C2: fixed-q intervals (per benchmark, 5-set and 7-set, inner and full) agree with an independent stream", nb == 0, "; ".join(notes[:6]))
    sub_full = {L: boot["C2"][L]["subset"]["full"] for L in boot["C2"]}
    add("C2: 5-set full interval includes 0 at every block length (inconclusive) in the independent stream",
        all(not excl0(v) for v in sub_full.values()), {L: [round(x, 3) for x in v] for L, v in sub_full.items()})

    nb, notes = 0, []
    for key, mb in boot["C3"].items():
        p = prod["C_refit"][key]
        R = extra["reps"]
        for mode in MODES:
            for b in BOTH:
                for o in ("sound", "unsound", "fallback"):
                    if abs(mb["counts"][mode][b][o] / R - p["outcome_counts_per_benchmark"][mode][b][o] / p["replicates"]) > TOL_SHARE:
                        nb += 1
                        notes.append(f"{key}/{mode}/{b}/{o}")
            ks = set(mb["hist"][mode]) | set(p["arm_count_histogram_sound_unsound_fallback"][mode])
            for k in ks:
                if abs(mb["hist"][mode].get(k, 0) / R - p["arm_count_histogram_sound_unsound_fallback"][mode].get(k, 0) / p["replicates"]) > TOL_SHARE:
                    nb += 1
                    notes.append(f"{key}/{mode}/hist {k}: {mb['hist'][mode].get(k, 0)}/{R}")
        for mn, pn in (("slack_all7", "slack_all7"), ("slack_both", "slack_both_sound_set")):
            if not within(mb[mn]["inner"], p[pn]["interval95_inner"], TOL_LOG_CELL) or not within(mb[mn]["full"], p[pn]["interval95_full"], TOL_LOG_MEAN):
                nb += 1
                notes.append(f"{key}/{mn}")
    add(f"C3: refit soundness and fallback shares (tolerance {TOL_SHARE}), count histograms and slack intervals agree with an independent stream",
        nb == 0, "; ".join(notes[:6]))
    pcdd = all(boot["C3"][f"bayespc/{L}"]["hist"]["data_driven"] == {"(0, 0, 7)": extra["reps"]} for L in BLOCKS["bayespc"])
    add("C3: data-driven BayesPC falls back on 7 of 7 in every replicate", pcdd, "")

    nb, notes = 0, []
    for key, mb in boot["D"].items():
        m, q, L = key.split("/")
        p = prod["D_same_quantile"][f"{m}/{q}"]["bootstrap"][L]
        if not within(mb["all7"]["inner"], p["all7"]["interval95_inner"], TOL_LOG_CELL) or not within(mb["all7"]["full"], p["all7"]["interval95_full"], TOL_LOG_MEAN):
            nb += 1
            notes.append(f"{key}/all7")
        if p.get("both_sound_subset") and mb["sub"]["full"] is not None:
            if not within(mb["sub"]["inner"], p["both_sound_subset"]["interval95_inner"], TOL_LOG_CELL) or not within(mb["sub"]["full"], p["both_sound_subset"]["interval95_full"], TOL_LOG_MEAN):
                nb += 1
                notes.append(f"{key}/subset")
        for mode in MODES:
            if abs(mb["sound_count_of_7_mean"][mode] - p["sound_count_of_7_mean"][mode]) > 0.05:
                nb += 1
                notes.append(f"{key}/sound count {mode}")
    add("D: same-quantile intervals and mean sound counts agree with an independent stream", nb == 0, "; ".join(notes[:6]))
    inner_ex = all(excl0(boot["D"][f"bayeswc/{q}/50"]["all7"]["inner"]) for q in SAME_Q)
    add("D: BayesWC inner intervals over 7 exclude 0 at q 0.50, 0.90, 0.95 (blocks 50)", inner_ex,
        {q: [round(x, 3) for x in boot["D"][f"bayeswc/{q}/50"]["all7"]["inner"]] for q in SAME_Q})
    return checks


def corruption_tests(prod, mine, boot, extra, cells, sealed):
    tests = []

    def run(name, mutate):
        p = copy.deepcopy(prod)
        mutate(p)
        fails = [c["name"] for c in check_all(p, mine, boot, extra) if not c["ok"]]
        tests.append({"name": name, "rejected": bool(fails), "failed_checks": len(fails)})

    def swap_b(p):
        a, b = p["B_per_benchmark"]["QuickSort/bayeswc"], p["B_per_benchmark"]["QuickSelect/bayeswc"]
        p["B_per_benchmark"]["QuickSort/bayeswc"], p["B_per_benchmark"]["QuickSelect/bayeswc"] = b, a
    run("reorder: swap the QuickSort and QuickSelect BayesWC per-benchmark records", swap_b)

    def reorder_d(p):
        pt = p["D_same_quantile"]["bayeswc/0.9"]["point"]
        pt["MapAppend"], pt["Concat"] = pt["Concat"], pt["MapAppend"]
    run("reorder: swap two benchmarks in the same-quantile point records", reorder_d)
    run("score change: both-sound mean D shifted by 0.01", lambda p: p["C_both_sound"].__setitem__("mean_D", p["C_both_sound"]["mean_D"] + 0.01))
    run("score change: one F(4) value in B changed by 0.001",
        lambda p: p["B_per_benchmark"]["ZAlgorithm/bayeswc"]["point"]["hybrid"]["F"].__setitem__("4.0", p["B_per_benchmark"]["ZAlgorithm/bayeswc"]["point"]["hybrid"]["F"]["4.0"] + 0.001))
    run("score change: refit 5-set full interval upper end moved from about 0.05 to -0.05",
        lambda p: p["C_refit"]["bayeswc/50"]["slack_both_sound_set"].__setitem__("interval95_full", [-3.95, -0.05 - TOL_LOG_MEAN]))
    run("membership change: ZAlgorithm replaced by MedianOfMedians in the both-sound set",
        lambda p: p["C_both_sound"].__setitem__("benchmarks", ["MapAppend", "Concat", "InsertionSort2", "QuickSort", "MedianOfMedians"]))
    run("membership change: QuickSelect added to the q 0.90 both-sound subset",
        lambda p: p["D_same_quantile"]["bayeswc/0.9"]["both_sound_subset"].append("QuickSelect"))
    run("label flip: hybrid BayesWC QuickSort predicted sound -> unsound in the identity record",
        lambda p: p["A_identity"]["hybrid/bayeswc/level_rank_0"]["per_benchmark"]["QuickSort"].__setitem__("predicted", "unsound"))
    run("label flip: data-driven sound flag at q 0.50 for QuickSort",
        lambda p: p["D_same_quantile"]["bayeswc/0.5"]["point"]["QuickSort"].__setitem__("sound_data_driven", True))
    run("label flip: Table 7 own-benchmark match 0 -> 54",
        lambda p: p["F_tables"]["audit"]["tables"]["7"]["own_benchmark"].__setitem__("matched", 54))
    run("count change: validator replay kept 3931 -> 4000",
        lambda p: p["E_reconcile"]["validator_bootstrap_replay"].__setitem__("kept", 4000))
    run("count change: refit data-driven BayesWC fallback share doubled",
        lambda p: p["C_refit"]["bayeswc/50"]["arm_count_histogram_sound_unsound_fallback"]["data_driven"].update({"(6, 1, 0)": 9140, "(0, 1, 6)": 860}))
    run("hash change: producer's input digest altered", lambda p: p.__setitem__("input_sha256", "0" + p["input_sha256"][1:]))
    run("hash change: sealed extension hash altered", lambda p: p.__setitem__("sealed_extension_sha256", "f" + p["sealed_extension_sha256"][1:]))

    # raw-data corruptions: recompute the point part on corrupted draws, compare with the producer
    def raw(name, fn):
        c2 = copy.deepcopy(cells)
        fn(c2)
        m2 = point_part(c2, sealed)
        fails = [c["name"] for c in check_all(prod, m2, None, extra) if not c["ok"]]
        tests.append({"name": name, "rejected": bool(fails), "failed_checks": len(fails)})

    def rev(c2):
        k = ("QuickSort", "hybrid", "bayespc")
        M = c2[k]["c"].shape[1]
        c2[k]["c"] = c2[k]["c"][:, np.concatenate([np.arange(1, M, 2), np.arange(0, M, 2)])]
    raw("raw reorder: interleave the draw sequence of hybrid BayesPC QuickSort (sorted statistics unchanged)", rev)

    def drop_sound(c2):
        k = ("QuickSelect", "data_driven", "bayeswc")
        lead_i = vh.SPEC["QuickSelect"][1]
        j = int(np.nonzero(c2[k]["c"][lead_i] >= 1.0)[0][0])
        c2[k]["c"] = c2[k]["c"].copy()
        c2[k]["c"][lead_i, j] = 0.999
    raw("raw label flip: one of the 3 sound data-driven BayesWC QuickSelect draws made unsound", drop_sound)

    def scale(c2):
        k = ("Concat", "hybrid", "bayeswc")
        c2[k]["c"] = c2[k]["c"] * 1.0001
    raw("raw score change: hybrid BayesWC Concat coefficients scaled by 1.0001", scale)

    def member(c2):
        k = ("ZAlgorithm", "data_driven", "bayeswc")
        c2[k]["c"] = c2[k]["c"][:, :-50]
    raw("raw membership change: last 50 draws of data-driven BayesWC ZAlgorithm removed", member)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("out")
    ap.add_argument("--reps", type=int, default=4000)
    a = ap.parse_args()
    t0 = time.time()
    prod_p = os.path.join(PKG, "results", "amendment-2", a.run_name, "amendment2.json")
    sealed_p = os.path.join(PKG, "results", "extension", "main", "extension.json")
    paper_p = os.path.join(PKG, "private", "paper", "paper.txt")
    prod = json.load(open(prod_p))
    sealed = json.load(open(sealed_p))
    cells, hashes = vh.load_cells(a.root)
    text = open(paper_p).read()
    proto = open(os.path.join(PKG, "PROTOCOL.md")).read()
    qsec = re.search(r"^## Question\n(.*?)^## ", proto, flags=re.S | re.M).group(1)
    freeze = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    printed = parse_tables(text)
    audit, shared = audit_tables(cells, printed)
    extra = {"digest": input_digest(a.root), "sealed_sha": vh.sha(sealed_p), "sealed": sealed,
             "seal_problems": integrity.check_seal(PKG) + integrity.check_seal(PKG, "results/freeze-amendment-2.json"),
             "leaves": {run: {"all": len(list(leaves(json.load(open(os.path.join(PKG, "results", "extension", run, "extension.json")))))),
                              "excluding_/seconds": len([p for p, _ in leaves(json.load(open(os.path.join(PKG, "results", "extension", run, "extension.json")))) if p != "/seconds"])}
                        for run in ("main", "rerun", "rerun2")},
             "replay": validator_replay(cells), "question_words": len(qsec.split()),
             "protocol_sha": vh.sha(os.path.join(PKG, "PROTOCOL.md")), "protocol_sealed_sha": freeze["files"].get("PROTOCOL.md"),
             "seal_time": freeze.get("sealed_at"), "printed": printed, "audit": audit, "shared": shared, "reps": a.reps}
    mine = point_part(cells, sealed)
    print("point part", round(time.time() - t0, 1), "s", flush=True)
    seed = SEED0
    boot = {}
    boot["B"], seed = part_b_boot(mine["P"], a.reps, seed)
    print("B", round(time.time() - t0, 1), flush=True)
    boot["C2"], seed = part_c_fixed(mine["P"], mine["rule"], mine["both"], a.reps, seed)
    print("C2", round(time.time() - t0, 1), flush=True)
    boot["C3"], seed = part_c_refit(mine["P"], mine["both"], a.reps, seed)
    print("C3", round(time.time() - t0, 1), flush=True)
    boot["D"], seed = part_d_boot(mine["P"], mine["D"], a.reps, seed)
    print("D", round(time.time() - t0, 1), flush=True)
    checks = check_all(prod, mine, boot, extra)
    tests = corruption_tests(prod, mine, boot, extra, cells, sealed)
    rec = {"validator": "validate/validate_amendment2.py",
           "label": "separately implemented local validation of AMENDMENT-2 (exploratory, released-output replay)",
           "run": a.run_name,
           "inputs": {os.path.relpath(p, PKG): vh.sha(p) for p in (prod_p, sealed_p, paper_p, os.path.join(PKG, "AMENDMENT-2.md"))},
           "raw_inputs": {"root": os.path.relpath(a.root, PKG), "files": len(hashes), "input_digest": extra["digest"][1]},
           "definitions": "AMENDMENT-2.md A to F; soundness by the leading coefficient; r = log(B/T) at n = 1000 on the paper's size paths; "
                          f"gap (B - T)/T at n = 10, 100, 1000; independent bootstrap stream, seeds {SEED0 + 1} upward, {a.reps} replicates per configuration, "
                          "non-overlapping blocks with the last partial block kept",
           "tolerances": {"point values": "relative 1e-9", "fraction endpoints": TOL_FRAC, "per-benchmark log endpoints": TOL_LOG_CELL,
                          "mean-over-benchmarks endpoints": TOL_LOG_MEAN, "replicate shares": TOL_SHARE, "ESS": "5 percent relative"},
           "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
           "checks": checks, "corruption_tests": tests,
           "recomputed": {"primary_endpoint": mine["rule"]["mean"], "geometric_mean_ratio": math.exp(mine["rule"]["mean"]),
                          "both_sound": {"benchmarks": mine["both"], "mean_D": float(np.mean([mine["rule"]["D"][b] for b in mine["both"]]))},
                          "identity_unsound_counts": {k: v["unsound"] for k, v in mine["A"]["identity"].items()},
                          "cost_order_pairs": mine["rule_cost"]["D"],
                          "fixed_q_5set_full": {L: boot["C2"][L]["subset"]["full"] for L in boot["C2"]},
                          "refit_hist_bayeswc_50": boot["C3"]["bayeswc/50"]["hist"],
                          "same_q_bayeswc_ratio_all7": {q: mine["D"][f"bayeswc/{q}"]["ratio_all7"] for q in SAME_Q},
                          "same_q_bayeswc_50_full": {q: boot["D"][f"bayeswc/{q}/50"]["all7"]["full"] for q in SAME_Q},
                          "validator_replay": extra["replay"],
                          "tables_own_match": {t: v["own"] for t, v in audit.items()}, "tables_7_8_identical": shared["7-8"]},
           "seconds": round(time.time() - t0, 1)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1, default=float)
    print("passed", rec["passed"])
    for c in checks:
        print("ok  " if c["ok"] else "FAIL", c["name"], "|", c["detail"][:300])
    for t in tests:
        print("rejected" if t["rejected"] else "NOT REJECTED", t["name"])


if __name__ == "__main__":
    main()
