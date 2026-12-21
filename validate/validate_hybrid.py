"""Independent validator for the Hybrid AARA re-scoring study.

Written from PROTOCOL.md, the paper's metric definitions (Table 1 soundness by
leading coefficient, Appendix C gap at n = 10, 100, 1000) and the released
posterior samples only. Nothing from src/ or scripts/ is imported.

Usage: python validate/validate_hybrid.py <benchmark_suite> <run_name> <out.json>
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# key order of the typing context, index of the leading coefficient, its true value
SPEC = {
    "MapAppend": (["([], [])", "([::(*)], [])", "([], [::(*)])"], 1, 1.0),
    "Concat": (["[]", "[::([])]", "[::([::(*)])]", "[::([]); ::([])]"], 2, 1.0),
    "InsertionSort2": (["[]", "[::(*)]"], 1, 1.0),
    "QuickSort": (["[]", "[::(*)]", "[::(*); ::(*)]"], 2, 1.0),
    "QuickSelect": (["(*, [])", "(*, [::(*)])", "(*, [::(*); ::(*)])"], 2, 1.0),
    "MedianOfMedians": (["(*, [])", "(*, [::(*)])"], 1, 10.0),
    "ZAlgorithm": (["[]", "[::(*)]"], 1, 2.0),
    "BubbleSort": (["[]", "[::(*)]", "[::(*); ::(*)]"], 2, 2.0),
    "Round": (["[]", "[::(*)]"], 1, 1.0),
    "EvenSplitOddTail": (["[]", "[::(*)]"], 1, 2.0),
}
BOTH = ["MapAppend", "Concat", "InsertionSort2", "QuickSort", "QuickSelect", "MedianOfMedians", "ZAlgorithm"]
DD_ONLY = ["BubbleSort", "Round", "EvenSplitOddTail"]
METHODS = ["opt", "bayeswc", "bayespc"]
BLOCKS = {"bayeswc": 50, "bayespc": 25}


def predicted(bench, c, n):
    """Input potential on the paper's size path (Appendix C), c has one row per coefficient."""
    n = np.asarray(n, dtype=float)
    if bench == "MapAppend":
        return c[0] + c[1] * n + c[2] * n
    if bench == "Concat":
        return c[0] + c[1] * n + c[2] * 5 * n + c[3] / 2 * n * (n - 1)
    if bench in ("QuickSort", "QuickSelect", "BubbleSort"):
        return c[0] + c[1] * n + c[2] / 2 * n * (n - 1)
    return c[0] + c[1] * n


def truth(bench, n):
    n = np.asarray(n, dtype=float)
    return {"MapAppend": n, "Concat": 5 * n, "InsertionSort2": n, "QuickSort": n * (n - 1) / 2,
            "QuickSelect": n * (n - 1) / 2, "MedianOfMedians": 10 * n, "ZAlgorithm": 2 * n}[bench]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def load_cells(root):
    cells, hashes = {}, {}
    benches = BOTH + DD_ONLY
    for b in benches:
        keys = SPEC[b][0]
        for mode in (["data_driven", "hybrid"] if b in BOTH else ["data_driven"]):
            for m in METHODS:
                d = os.path.join(root, b, "bin", mode, m)
                for fn in ("inference_result.json", "input_data.json", "config.json"):
                    hashes[os.path.relpath(os.path.join(d, fn), root)] = sha(os.path.join(d, fn))
                with open(os.path.join(d, "inference_result.json")) as f:
                    tc = json.load(f)["typing_context"]
                coef = np.array([np.atleast_1d(np.asarray(tc[k], dtype=float)) for k in keys])
                with open(os.path.join(d, "input_data.json")) as f:
                    data = json.load(f)["input_data"]
                cells[(b, mode, m)] = {"c": coef, "train_max": train_max(b, data)}
    return cells, hashes


def train_max(bench, data):
    if bench == "MapAppend":
        return max(len(x[0]) for x in data)
    if bench in ("QuickSelect", "MedianOfMedians"):
        return max(len(x[1]) for x in data)
    return max(len(x) for x in data)


# Quantile rule, PROTOCOL.md Methods 1 to 4.

def order(bench, c, by):
    key = c[SPEC[bench][1]] if by == "lead" else predicted(bench, c, 1000)
    return np.argsort(key, kind="stable")


def critical(bench, c, by):
    """Smallest quantile from which every later draw in the order is sound; None if the top draw is unsound."""
    o = order(bench, c, by)
    unsound = c[SPEC[bench][1]][o] < SPEC[bench][2]
    if unsound[-1]:
        return None
    idx = np.nonzero(unsound)[0]
    return 0.0 if idx.size == 0 else (idx[-1] + 1) / unsound.size


def first_fail(bench, cvec, tmax):
    n = np.arange(1, 10_000_001, dtype=float)
    bad = np.nonzero(predicted(bench, cvec, n) < truth(bench, n))[0]
    return None if bad.size == 0 else float(n[bad[0]]) / tmax


def held_out(bench, c, q, by, tmax):
    o = order(bench, c, by)
    M = o.size
    r = min(int(math.ceil(q * M)), M - 1)
    cvec = c[:, o[r]]
    rec = {"q": q, "outcome": "sound" if cvec[SPEC[bench][1]] >= SPEC[bench][2] else "unsound",
           "log_ratio": float(np.log(predicted(bench, cvec, 1000) / truth(bench, 1000)))}
    if rec["outcome"] == "unsound":
        rec["failure_multiple"] = first_fail(bench, cvec, tmax)
    return rec


def run_rule(cells, rank=1, by="lead", extra_dd=False, drop=None):
    arms, counts = {}, {}
    for mode in ("data_driven", "hybrid"):
        for m in ("bayeswc", "bayespc"):
            arm = f"{mode}/{m}"
            pool = [b for b in BOTH if (b, mode, m) != drop]
            us = {b: critical(b, cells[(b, mode, m)]["c"], by) for b in pool}
            if extra_dd and mode == "data_driven":
                us.update({b: critical(b, cells[(b, mode, m)]["c"], by) for b in DD_ONLY})
            arms[arm] = {}
            for h in pool:
                train = [u for b, u in us.items() if b != h]
                if any(u is None for u in train):
                    arms[arm][h] = {"outcome": "fallback"}
                    continue
                q = sorted(train, reverse=True)[rank - 1]
                arms[arm][h] = held_out(h, cells[(h, mode, m)]["c"], q, by, cells[(h, mode, m)]["train_max"])
            counts[arm] = {k: sum(1 for r in arms[arm].values() if r["outcome"] == k) for k in ("sound", "unsound", "fallback")}
    d = {}
    for b in BOTH:
        a, h = arms["data_driven/bayeswc"].get(b), arms["hybrid/bayeswc"].get(b)
        if a and h and a["outcome"] != "fallback" and h["outcome"] != "fallback":
            d[b] = h["log_ratio"] - a["log_ratio"]
    pc_pairs = sum(1 for b in BOTH if arms["data_driven/bayespc"].get(b, {}).get("outcome", "fallback") != "fallback"
                   and arms["hybrid/bayespc"].get(b, {}).get("outcome", "fallback") != "fallback")
    return {"arms": arms, "counts": counts, "D": d, "mean": float(np.mean(list(d.values()))) if d else None,
            "bayespc_pairs": pc_pairs}


# Independent block bootstrap, PROTOCOL.md Methods 5.

def bootstrap(cells, seeds, reps, block):
    """Own RNG stream, so intervals are compared to the producer's within a Monte Carlo tolerance."""
    prep = {}
    for b in BOTH:
        for mode in ("data_driven", "hybrid"):
            c = cells[(b, mode, "bayeswc")]["c"]
            M = c.shape[1]
            prep[(b, mode)] = (c, [np.arange(s, min(s + block, M)) for s in range(0, M, block)])
    full, inner = [], []
    for seed in seeds:
        rng = np.random.default_rng(10_000 + seed)
        for _ in range(reps):
            cs = {}
            for k, (c, blocks) in prep.items():
                pick = rng.integers(0, len(blocks), len(blocks))
                cs[k] = c[:, np.concatenate([blocks[i] for i in pick])]
            u = {k: critical(k[0], v, "lead") for k, v in cs.items()}
            dj = {}
            for h in BOTH:
                lr = []
                for mode in ("data_driven", "hybrid"):
                    train = [u[(b, mode)] for b in BOTH if b != h]
                    if any(x is None for x in train):
                        break
                    c = cs[(h, mode)]
                    o = np.argsort(c[SPEC[h][1]], kind="stable")
                    r = min(int(math.ceil(max(train) * o.size)), o.size - 1)
                    lr.append(np.log(predicted(h, c[:, o[r]], 1000) / truth(h, 1000)))
                if len(lr) == 2:
                    dj[h] = lr[1] - lr[0]
            if not dj:
                continue
            inner.append(np.mean(list(dj.values())))
            pick = rng.integers(0, len(BOTH), len(BOTH))
            vals = [dj[BOTH[i]] for i in pick if BOTH[i] in dj]
            if vals:
                full.append(np.mean(vals))
    return {"full": [float(np.percentile(full, 2.5)), float(np.percentile(full, 97.5))],
            "inner": [float(np.percentile(inner, 2.5)), float(np.percentile(inner, 97.5))],
            "replicates": len(full)}


# Reproduction of Table 1 and Table 9.

def table1(cells):
    out = {}
    for (b, mode, m), v in cells.items():
        lead = v["c"][SPEC[b][1]]
        out[(b, mode, m)] = (100.0 * float(np.mean(lead >= SPEC[b][2])), lead.size)
    return out


def gaps(cells, b, mode, m, n):
    c = cells[(b, mode, m)]["c"]
    g = (predicted(b, c, n) - truth(b, n)) / truth(b, n)
    return [float(x) for x in np.percentile(g, [5, 50, 95])]


# Checks against the producer outputs.

def close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def check_all(ext, rep, reported, mine, t1, cells, boot, mc_tol):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    # reproduction
    t1rows = {(r["benchmark"], r["mode"], r["method"]): r for r in rep["table1"]}
    add("table1 has 51 cells", len(t1rows) == 51 == len(t1), f"{len(t1rows)} in output, {len(t1)} recomputed")
    bad, matched = [], 0
    printed = {(r["benchmark"], r["mode"], r["method"]): r["percent_sound"] for r in reported["table1"]}
    for k, (pct, M) in t1.items():
        r = t1rows.get(k)
        p = printed[k]
        dec = 0 if float(p).is_integer() else 1
        ok_print = round(pct, dec) == round(float(p), dec)
        matched += ok_print
        if r is None or not close(r["ours"], pct) or r["draws"] != M or r["match"] != ok_print or r["percent_sound"] != p:
            bad.append("/".join(k))
    add("table1 recomputed fractions, draw counts and match flags equal the output", not bad, f"mismatched: {bad}")
    add("table1 cells matching the printed values", matched == 51 and rep["summary"]["table1"] == f"{matched} of 51",
        f"{matched} of 51 recomputed; output says {rep['summary']['table1']}")
    bad, matched = [], 0
    t9 = {(r["benchmark"], r["size"], r["mode"], r["method"]): r for r in rep["table9"]}
    for r in reported["table9"]:
        k = (r["benchmark"], r["size"], r["mode"], r["method"])
        g = gaps(cells, r["benchmark"], r["mode"], r["method"], r["size"])
        ok_print = all(abs(a - b) <= 0.005 + 1e-9 for a, b in zip(g, r["p5_p50_p95"]))
        matched += ok_print
        o = t9.get(k)
        if o is None or not all(close(a, b) for a, b in zip(o["ours"], g)) or o["match"] != ok_print:
            bad.append(str(k))
    add("table9 recomputed percentiles and match flags equal the output", not bad and len(t9) == 18, f"mismatched: {bad}")
    add("table9 cells matching the printed values", matched == 18 and rep["summary"]["table9"] == f"{matched} of 18",
        f"{matched} of 18 recomputed; output says {rep['summary']['table9']}")

    # extension point estimates
    main = mine["main"]
    for arm, recs in ext["arms"].items():
        mr = main["arms"][arm]
        diff = []
        if set(recs) != set(mr):
            diff.append(f"benchmark set {sorted(recs)} vs {sorted(mr)}")
        for b in mr:
            o, e = recs.get(b, {}), mr[b]
            if o.get("outcome") != e["outcome"]:
                diff.append(f"{b} outcome {o.get('outcome')} vs {e['outcome']}")
                continue
            if e["outcome"] == "fallback":
                # a fallback reports nothing: q and log ratio must be absent or null
                if any(o.get(f) is not None for f in ("q", "log_ratio", "failure_multiple")):
                    diff.append(f"{b} fallback carries a value")
                continue
            for f in ("q", "log_ratio", "failure_multiple"):
                if (f in o) != (f in e) or (f in e and not close(o[f], e[f])):
                    diff.append(f"{b} {f} {o.get(f)} vs {e.get(f)}")
        add(f"arm {arm}: q, outcome, log ratio and failure multiple per held-out benchmark", not diff, "; ".join(diff))
    add("outcome counts per arm", ext["counts"] == main["counts"], json.dumps(main["counts"]))
    for arm, c in ext["counts"].items():
        add(f"counts of {arm} sum to 7", sum(c.values()) == 7, json.dumps(c))
    p = ext["primary"]
    dd = p["per_benchmark_log_ratio_diff"]
    add("primary per-benchmark D equals recomputed", set(dd) == set(main["D"]) and all(close(dd[b], main["D"][b]) for b in main["D"]),
        json.dumps({b: round(v, 6) for b, v in main["D"].items()}))
    arms = ext["arms"]
    add("identity D = hybrid log ratio minus data-driven log ratio",
        all(close(dd[b], arms["hybrid/bayeswc"][b]["log_ratio"] - arms["data_driven/bayeswc"][b]["log_ratio"]) for b in dd))
    add("primary mean equals recomputed", close(p["mean_log_ratio_diff"], main["mean"]), f"{main['mean']:.6f}")
    add("identity mean = average of per-benchmark D", close(p["mean_log_ratio_diff"], float(np.mean(list(dd.values())))))
    add("pairs equals number of D values", p["pairs"] == len(dd) == len(main["D"]), f"{len(main['D'])}")
    add("identity ratio = exp(mean)", close(p["ratio"], math.exp(p["mean_log_ratio_diff"])))
    add("identity ratio interval = exp(log interval)",
        all(close(a, math.exp(b)) for a, b in zip(p["ratio_interval95_full"], p["interval95_full"])))
    seeds = p["per_seed"]
    add("10 seeds of 2000 kept replicates", sorted(int(s) for s in seeds) == ext["seeds"] == list(range(1, 11))
        and ext["reps"] == 2000 and all(v["kept"] == 2000 for v in seeds.values()))
    lo = [v["full"][0] for v in seeds.values()]
    hi = [v["full"][1] for v in seeds.values()]
    add("pooled full interval lies within the per-seed endpoint ranges",
        min(lo) - 1e-12 <= p["interval95_full"][0] <= max(lo) + 1e-12 and min(hi) - 1e-12 <= p["interval95_full"][1] <= max(hi) + 1e-12)
    add("full and inner intervals contain the point estimate",
        p["interval95_full"][0] <= p["mean_log_ratio_diff"] <= p["interval95_full"][1]
        and p["interval95_inner"][0] <= p["mean_log_ratio_diff"] <= p["interval95_inner"][1])
    add("blocks match the protocol (50 and 25)", ext["blocks"] == BLOCKS)
    for name, iv in (("full", p["interval95_full"]), ("inner", p["interval95_inner"])):
        gap = max(abs(a - b) for a, b in zip(iv, boot[name]))
        add(f"{name} interval agrees with an independent block bootstrap (tolerance {mc_tol} log units)", gap <= mc_tol,
            f"producer {[round(x, 3) for x in iv]}, independent {[round(x, 3) for x in boot[name]]}, largest gap {gap:.3f}, {boot['replicates']} replicates")
    lower, upper = p["interval95_full"]
    decision = ("hybrid looser" if lower > 0.223 else "hybrid tighter" if upper < -0.223
                else "tie" if lower >= -0.223 and upper <= 0.223 else "inconclusive")
    add("sealed decision rule gives inconclusive", decision == "inconclusive" and len(dd) >= 4, decision)

    # secondary analyses
    for key, mk in (("level_rank_1", "rank2"), ("dd_train_with_dd_only", "extra_dd"),
                    ("order_by_gap_n1000", "by_cost"), ("drop_mom_hybrid_bayespc", "drop")):
        s, e = ext["secondary"][key], mine[mk]
        ok = s["counts"] == e["counts"] and close(s["primary_mean_log_ratio_diff"], e["mean"]) and s["bayespc_pairs"] == e["bayespc_pairs"]
        diffs = []
        for arm, recs in s["arms"].items():
            for b, o in recs.items():
                ee = e["arms"][arm].get(b)
                if ee is None or o.get("outcome") != ee["outcome"] or ("q" in ee and not close(o.get("q"), ee["q"])) \
                        or ("log_ratio" in ee and not close(o.get("log_ratio"), ee["log_ratio"])):
                    diffs.append(f"{arm}/{b}")
            if set(recs) != set(e["arms"][arm]):
                diffs.append(f"{arm} benchmark set")
        add(f"secondary {key}: counts, records and primary mean recomputed", ok and not diffs,
            f"counts {json.dumps(e['counts'])}, mean {e['mean']}, differing records {diffs}")
    add("primary without QuickSort", True, f"{np.mean([v for b, v in dd.items() if b != 'QuickSort']):.4f} (reported for reference)")
    add("input digest identical in reproduction and extension outputs", ext["input_sha256"] == rep["input_sha256"]
        and ext["input_files"] == rep["input_files"] == 153)
    return checks


def corrupt_tests(ext, rep, reported, mine, t1, cells, boot, mc_tol):
    import copy

    def rejected(e, r):
        return not all(c["ok"] for c in check_all(e, r, reported, mine, t1, cells, boot, mc_tol))

    if rejected(ext, rep):
        # a rejection only means something when the uncorrupted outputs pass
        return [{"name": "uncorrupted outputs pass first", "rejected": False}]
    tests = []
    e = copy.deepcopy(ext)
    d = e["primary"]["per_benchmark_log_ratio_diff"]
    d["MapAppend"], d["QuickSelect"] = d["QuickSelect"], d["MapAppend"]
    tests.append(("reorder: swap two benchmarks' D values (mean unchanged)", e, rep))
    e = copy.deepcopy(ext)
    e["primary"]["mean_log_ratio_diff"] += 0.01
    tests.append(("score change: primary mean +0.01", e, rep))
    e = copy.deepcopy(ext)
    e["arms"]["hybrid/bayeswc"]["Concat"]["log_ratio"] += 1e-6
    tests.append(("score change: one held-out log ratio +1e-6", e, rep))
    e = copy.deepcopy(ext)
    del e["primary"]["per_benchmark_log_ratio_diff"]["ZAlgorithm"]
    tests.append(("membership change: drop ZAlgorithm from the primary", e, rep))
    e = copy.deepcopy(ext)
    e["arms"]["data_driven/bayeswc"]["Round"] = e["arms"]["data_driven/bayeswc"]["MapAppend"]
    tests.append(("membership change: add a data-driven-only benchmark to an arm", e, rep))
    e = copy.deepcopy(ext)
    e["arms"]["hybrid/bayeswc"]["MedianOfMedians"]["outcome"] = "sound"
    tests.append(("label flip: unsound to sound (MedianOfMedians hybrid BayesWC)", e, rep))
    e = copy.deepcopy(ext)
    e["counts"]["hybrid/bayespc"] = {"sound": 7, "unsound": 0, "fallback": 0}
    tests.append(("label flip: counts of hybrid BayesPC", e, rep))
    e = copy.deepcopy(ext)
    e["primary"]["interval95_full"] = [0.3, 4.36]
    e["primary"]["ratio_interval95_full"] = [math.exp(0.3), math.exp(4.36)]
    tests.append(("score change: lower interval end moved above the target", e, rep))
    r = copy.deepcopy(rep)
    r["table1"][9]["ours"] += 0.5
    tests.append(("score change: one Table 1 fraction +0.5 points", ext, r))
    r = copy.deepcopy(rep)
    r["table1"][3]["match"] = not r["table1"][3]["match"]
    tests.append(("label flip: one Table 1 match flag", ext, r))
    r = copy.deepcopy(rep)
    r["table1"] = r["table1"][1:]
    tests.append(("membership change: drop one Table 1 cell", ext, r))
    r = copy.deepcopy(rep)
    r["table9"][4]["ours"], r["table9"][5]["ours"] = r["table9"][5]["ours"], r["table9"][4]["ours"]
    tests.append(("reorder: swap two Table 9 rows' percentiles", ext, r))
    return [{"name": n, "rejected": rejected(e, r)} for n, e, r in tests]


def raw_corruption_tests(cells, ext_main_mean):
    """Corrupt the released draws themselves and confirm the recomputed primary moves."""
    import copy
    out = []
    c2 = copy.deepcopy(cells)
    k = ("QuickSelect", "data_driven", "bayeswc")
    lead = c2[k]["c"][2]
    flip = np.nonzero(lead >= 1.0)[0][:1]
    c2[k]["c"][2, flip] = 0.5
    r = run_rule(c2)
    out.append({"name": "raw label flip: one sound QuickSelect data-driven draw made unsound",
                "rejected": r["mean"] is None or not close(r["mean"], ext_main_mean)})
    c2 = copy.deepcopy(cells)
    k = ("MapAppend", "hybrid", "bayeswc")
    c2[k]["c"] = c2[k]["c"][:, ::-1].copy()
    r = run_rule(c2)
    out.append({"name": "raw reorder: reverse draw order of one cell (point estimate must be order-free)",
                "rejected": False, "expected_invariant": True, "invariant_held": close(r["mean"], ext_main_mean)})
    return out


def main():
    root, run, out = sys.argv[1], sys.argv[2], sys.argv[3]
    ext_p = os.path.join(PKG, "results", "extension", run, "extension.json")
    rep_p = os.path.join(PKG, "results", "reproduction", run, "reproduction.json")
    rv_p = os.path.join(PKG, "src", "reported_values.json")
    with open(ext_p) as f:
        ext = json.load(f)
    with open(rep_p) as f:
        rep = json.load(f)
    with open(rv_p) as f:
        reported = json.load(f)
    cells, hashes = load_cells(root)
    t1 = table1(cells)
    mine = {"main": run_rule(cells), "rank2": run_rule(cells, rank=2), "extra_dd": run_rule(cells, extra_dd=True),
            "by_cost": run_rule(cells, by="cost"), "drop": run_rule(cells, drop=("MedianOfMedians", "hybrid", "bayespc"))}
    boot = bootstrap(cells, seeds=[1, 2, 3, 4], reps=1000, block=BLOCKS["bayeswc"])
    mc_tol = 0.35
    checks = check_all(ext, rep, reported, mine, t1, cells, boot, mc_tol)
    checks.append({"name": "153 input files hashed (51 cells x 3 files)", "ok": len(hashes) == 153, "detail": str(len(hashes))})
    ct = corrupt_tests(ext, rep, reported, mine, t1, cells, boot, mc_tol)
    raw = raw_corruption_tests(cells, mine["main"]["mean"])
    ct.append(raw[0])
    inv = raw[1]
    checks.append({"name": "point estimate invariant to draw order within a cell", "ok": inv["invariant_held"], "detail": inv["name"]})
    rec = {
        "validator": "validate/validate_hybrid.py",
        "label": "separately implemented local validation",
        "run": run,
        "inputs": {os.path.relpath(p, PKG): sha(p) for p in (ext_p, rep_p, rv_p)},
        "raw_inputs": {"root": os.path.relpath(root, PKG), "files": len(hashes),
                       "sha256_of_sorted_file_hashes": hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(hashes.items())).encode()).hexdigest()},
        "definitions": "soundness: leading coefficient at least the true one (Table 1); gap (predicted - true) / true on the Appendix C size paths; "
                       "rule per PROTOCOL.md Methods 1 to 4; bootstrap with an independent RNG stream (seeds 10001 to 10004), 4 x 1000 replicates, blocks of 50",
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in ct),
        "checks": checks,
        "corruption_tests": ct,
        "recomputed": {
            "primary_endpoint": mine["main"]["mean"],
            "geometric_mean_ratio": math.exp(mine["main"]["mean"]),
            "per_benchmark_D": mine["main"]["D"],
            "counts": mine["main"]["counts"],
            "independent_bootstrap": boot,
            "table1_matching_printed": next(c["detail"] for c in checks if c["name"] == "table1 cells matching the printed values"),
            "table9_matching_printed": next(c["detail"] for c in checks if c["name"] == "table9 cells matching the printed values"),
        },
    }
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print("passed", rec["passed"])
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])
    for t in ct:
        if not t["rejected"]:
            print("NOT REJECTED", t["name"])
    print(json.dumps(rec["recomputed"], indent=1, default=str)[:1500])


if __name__ == "__main__":
    main()
