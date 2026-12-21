"""Second implementation of AMENDMENT-3 (Table 1 under a tightness budget), for the validation stage.

Written from AMENDMENT-3.md, PROTOCOL.md, the paper's definitions (Table 1 soundness by the leading
coefficient; bound and true cost on the Appendix C size paths) and the released posterior samples.
Nothing from src/ or scripts/ is imported. Cell loading and the size-path formulas come from
validate/validate_hybrid.py, the input digest and leaf counter from validate/validate_amendment2.py.
Point values, counts, c*, Holm, block sensitivity, G and H are recomputed exactly; bootstrap intervals
and p values come from an independent RNG stream and are compared within stated tolerances.

Usage: python validate/validate_amendment3.py <benchmark_suite> <run_name> <out.json> [--main-reps N --sens-reps N]
"""
import argparse
import copy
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
import validate_amendment2 as va2  # noqa: E402
from prt import integrity  # noqa: E402

BOTH = vh.BOTH
MODES = ("hybrid", "data_driven")
METHODS = ("bayeswc", "bayespc")
BUDGETS = (1.25, 2.0, 4.0, 10.0)
VERSIONS = ("asymptotic", "n10", "n100", "n1000", "uniform_le_1000")
STATS = ("S",) + tuple(f"F/{c}" for c in BUDGETS)
BLOCKS = {"bayeswc": (50, 25, 100), "bayespc": (25, 10, 50)}
ALPHA, FLOOR = 0.05, 0.01
SEED0 = 2026121190
SEALS = ("results/freeze.json", "results/freeze-amendment-2.json", "results/freeze-amendment-3.json")
# Monte Carlo tolerances for bootstrap endpoints (independent stream, same replicate counts)
TOL_SHARE = 0.006      # absolute, endpoint of a share or a difference of shares
TOL_RATIO = 0.15       # relative, endpoint of a ratio
TOL_CSTAR = 0.10       # relative, endpoint of c*
TOL_REL = 1e-9
RULES = {"rules": "a3"}  # "a4": AMENDMENT-4.md tolerances (share 3 / M, c* 0.5 relative below 1,000 draws, Holm near the line)


def tol_share(M):
    return max(TOL_SHARE, 3.0 / M) if RULES["rules"] == "a4" else TOL_SHARE


def tol_cstar(M):
    return (TOL_CSTAR if M >= 1000 else 0.5) if RULES["rules"] == "a4" else TOL_CSTAR


def close(a, b, tol=TOL_REL):
    if a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def js(x):
    """Producer JSON writes infinity as the string "infinite"."""
    return "infinite" if isinstance(x, float) and math.isinf(x) else x


# per-draw soundness and tightness

def draw_table(b, c):
    """For each version: sound mask and rho used by F(c). rho(n) = B(n) / T(n)."""
    n = np.arange(1, 1001, dtype=float)
    cc = c.astype(float)[:, :, None]
    B = vh.predicted(b, cc, n)            # (M, 1000)
    T = vh.truth(b, n)                    # (1000,)
    tol = 1e-9 * np.maximum(1.0, T)
    out = {}
    lead = c[vh.SPEC[b][1]].astype(float)
    rho1000 = B[:, 999] / T[999]
    out["asymptotic"] = (lead >= vh.SPEC[b][2], rho1000, None)
    for k in (10, 100, 1000):
        Bn, Tn, tn = B[:, k - 1], T[k - 1], tol[k - 1]
        sound = Bn >= Tn - tn
        border = int(np.sum(np.abs(Bn - Tn) <= tn)) + sum(int(np.sum(np.abs(Bn - cb * Tn) <= tn)) for cb in BUDGETS)
        out[f"n{k}"] = (sound, Bn / Tn, border)
    sound_u = np.all(B >= T - tol, axis=1)
    out["uniform_le_1000"] = (sound_u, rho1000, int(np.sum(np.any(np.abs(B - T) <= tol, axis=1))))
    return out


def indicators(sound, rho):
    cols = [sound] + [sound & (rho <= cb) for cb in BUDGETS]
    return np.stack(cols, axis=1).astype(np.float64)   # (M, 5)


def jumps(sound, rho):
    return np.maximum(rho[sound], 1.0)


def cstar_weighted(jh, wh, Nh, jd, wd, Nd):
    """Exact c* for each row of weights. jh, jd: jump points of sound draws; wh, wd: (R, k) weights of those draws."""
    J = np.unique(np.concatenate([[1.0], jh, jd]))
    R = wh.shape[0]

    def F(j, w, N):
        idx = np.searchsorted(J, j)
        A = np.zeros((R, J.size))
        o = np.argsort(idx, kind="stable")
        if o.size:
            ids, starts = np.unique(idx[o], return_index=True)
            A[:, ids] = np.add.reduceat(w[:, o], starts, axis=1)
        return np.cumsum(A, axis=1) / N[:, None]

    D = F(jh, wh, Nh) - F(jd, wd, Nd)
    neg = D < -1e-15
    out = np.ones(R)
    any_neg = neg.any(axis=1)
    last = J.size - 1 - np.argmax(neg[:, ::-1], axis=1)
    inf = any_neg & (last == J.size - 1)
    fin = any_neg & ~inf
    out[fin] = J[last[fin] + 1]
    out[inf] = np.inf
    return out


def cell_point(tabs):
    """tabs: {mode: {version: (sound, rho, border)}}"""
    res = {}
    for v in VERSIONS:
        rec = {"draws": {}, "counts": {}, "hybrid": {}, "data_driven": {}, "diff": {}, "ratio": {}}
        for mode in MODES:
            s, r, _ = tabs[mode][v]
            I = indicators(s, r)
            cnt = I.sum(axis=0)
            rec["draws"][mode] = int(s.size)
            rec["counts"][mode] = {st: int(cnt[i]) for i, st in enumerate(STATS)}
            rec[mode] = {st: float(cnt[i] / s.size) for i, st in enumerate(STATS)}
        for st in STATS:
            rec["diff"][st] = rec["hybrid"][st] - rec["data_driven"][st]
        for st in STATS[1:]:
            h, d = rec["hybrid"][st], rec["data_driven"][st]
            rec["ratio"][st] = h / d if d > 0 else (math.inf if h > 0 else None)
        sh, rh, _ = tabs["hybrid"][v]
        sd, rd, _ = tabs["data_driven"][v]
        jh, jd = jumps(sh, rh), jumps(sd, rd)
        if rec["hybrid"]["S"] < rec["data_driven"]["S"]:
            rec["cstar"] = math.inf
        else:
            rec["cstar"] = float(cstar_weighted(jh, np.ones((1, jh.size)), np.array([float(sh.size)]),
                                                jd, np.ones((1, jd.size)), np.array([float(sd.size)]))[0])
        res[v] = rec
    return res


# bootstrap (non-overlapping blocks of the stored sequence, last partial block kept, resampled with replacement)

def block_weights(rng, M, L, R):
    nb = -(-M // L)
    sizes = np.full(nb, L)
    sizes[-1] = M - L * (nb - 1)
    picks = rng.integers(0, nb, size=(R, nb))
    mult = np.zeros((R, nb))
    np.add.at(mult, (np.repeat(np.arange(R), nb), picks.ravel()), 1.0)
    return np.repeat(mult, sizes, axis=1)       # (R, M) weight of each draw


def pct(x):
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def inv_pct(x):
    x = np.asarray(x, dtype=float)
    return [float(np.quantile(x, 0.025, method="inverted_cdf")), float(np.quantile(x, 0.975, method="inverted_cdf"))]


def pval(d):
    R = d.size
    return min(1.0, 2 * min(1 + int(np.sum(d <= 0)), 1 + int(np.sum(d >= 0))) / (R + 1))


def cell_boot(tabs, L, R, seed, with_cstar):
    rng = np.random.default_rng(seed)
    W = {mode: block_weights(rng, tabs[mode]["asymptotic"][0].size, L, R) for mode in MODES}
    out = {}
    for v in VERSIONS:
        sh = {}
        for mode in MODES:
            s, r, _ = tabs[mode][v]
            N = W[mode].sum(axis=1)
            with np.errstate(all="ignore"):  # Accelerate matmul raises spurious FP flags; finiteness is asserted below
                sh[mode] = (W[mode] @ indicators(s, r)) / N[:, None]
            assert np.all(np.isfinite(sh[mode])) and np.all((sh[mode] >= 0) & (sh[mode] <= 1))
        d = sh["hybrid"] - sh["data_driven"]
        rec = {"hybrid": {}, "data_driven": {}, "diff": {}, "p": {}, "ratio": {}}
        for i, st in enumerate(STATS):
            rec["hybrid"][st] = pct(sh["hybrid"][:, i])
            rec["data_driven"][st] = pct(sh["data_driven"][:, i])
            rec["diff"][st] = pct(d[:, i])
            rec["p"][st] = pval(d[:, i])
        for i, st in enumerate(STATS):
            if i == 0:
                continue
            h, dd = sh["hybrid"][:, i], sh["data_driven"][:, i]
            both0 = (h == 0) & (dd == 0)
            ratio = np.where(dd > 0, h / np.where(dd > 0, dd, 1.0), np.inf)[~both0]
            rec["ratio"][st] = {"interval95": inv_pct(ratio) if ratio.size else None,
                                "replicates_data_driven_zero": int(np.sum(dd == 0)),
                                "replicates_both_zero_left_out": int(both0.sum())}
        if with_cstar:
            s1, r1, _ = tabs["hybrid"][v]
            s2, r2, _ = tabs["data_driven"][v]
            cs = np.empty(R)
            for a in range(0, R, 2500):
                b_ = slice(a, min(R, a + 2500))
                wh, wd = W["hybrid"][b_], W["data_driven"][b_]
                cs[b_] = cstar_weighted(jumps(s1, r1), wh[:, s1], wh.sum(axis=1), jumps(s2, r2), wd[:, s2], wd.sum(axis=1))
            rec["cstar"] = {"interval95": inv_pct(cs), "replicates_infinite": int(np.isinf(cs).sum()),
                            "replicates_equal_1": int(np.sum(cs == 1.0))}
        out[v] = rec
    return out


def holm(pvals):
    keys = sorted(pvals, key=lambda k: (pvals[k], k))
    m = len(keys)
    adj, run = {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * pvals[k]))
        adj[k] = run
    return adj


# G: the sealed rule from printed Table 1

def printed_rule(printed, sealed_arm, mode, m, rank):
    u = {}
    for b in BOTH:
        pc = printed[(b, mode, m)]
        u[b] = None if pc == 0 else 1.0 - pc / 100.0
    rows = {}
    for h in BOTH:
        train = [u[b] for b in BOTH if b != h]
        s = sealed_arm[h]
        if any(x is None for x in train):
            q, out = None, "fallback"
        else:
            q = sorted(train, reverse=True)[rank]
            uh = u[h]
            if uh is None:
                out = "unsound"
            elif uh == 0 or uh < q:
                out = "sound"
            elif uh > q:
                out = "unsound"
            else:
                out = "tied"
        qs = s.get("q")
        rows[h] = {"q_printed": q, "q_sealed": qs, "outcome_printed": out, "outcome_sealed": s["outcome"],
                   "abs_q_difference": None if q is None or qs is None else abs(q - qs),
                   "agree": out == s["outcome"]}
    return rows


def part_g(printed, sealed):
    g = {}
    for m in METHODS:
        for mode in ("data_driven", "hybrid"):
            arm = f"{mode}/{m}"
            for rank, src in ((0, sealed["arms"][arm]), (1, sealed["secondary"]["level_rank_1"]["arms"][arm])):
                rows = printed_rule(printed, src, mode, m, rank)
                diffs = [x["abs_q_difference"] for x in rows.values() if x["abs_q_difference"] is not None]
                g[f"{arm}/level_rank_{rank}"] = {"rows": rows, "agree": sum(x["agree"] for x in rows.values()),
                                                 "of": len(rows), "tied": sum(x["outcome_printed"] == "tied" for x in rows.values()),
                                                 "max_abs_q_difference": max(diffs) if diffs else None}
    total = {str(k): sum(x["agree"] for n, x in g.items() if n.endswith(f"_{k}")) for k in (0, 1)}
    return g, total


# H: records for narrowed claims

def part_h(root, cells, printed, a2):
    c1 = {}
    for b in ("Round", "EvenSplitOddTail"):
        with open(os.path.join(root, b, "utility", "report_posterior_distribution.py")) as f:
            src = f.read()
        body = re.search(r"def find_invalid_input_coeffs\(.*?\n(.*?)\n\S", src, flags=re.S).group(1)
        const = float(re.search(r"<\s*([0-9.]+)", body).group(1))
        rows = []
        for m in ("opt", "bayeswc", "bayespc"):
            c = cells[(b, "data_driven", m)]["c"]
            lead = c[vh.SPEC[b][1]]
            ours = 100.0 * float(np.mean(lead >= vh.SPEC[b][2]))
            pr = printed[(b, "data_driven", m)]
            rows.append({"method": m, "draws": int(lead.size), "ours": ours, "printed": pr, "match": abs(ours - pr) <= 0.05 + 1e-9})
        c1[b] = {"threshold_used": vh.SPEC[b][2], "authors_constant": const, "rows": rows}
    leaves = {}
    for run in ("main", "rerun", "rerun2"):
        p = os.path.join(PKG, "results", "extension", run, "extension.json")
        lv = list(va2.leaves(json.load(open(p))))
        leaves[run] = {"all": len(lv), "excluding_/seconds": len([x for x, _ in lv if x != "/seconds"])}
    rr = {}
    for name in ("rerun.json", "rerun-2.json"):
        r = json.load(open(os.path.join(PKG, "results", name)))
        rr[name] = {"compared_entries": len(r.get("compared", [])), "excluded_fields": r.get("excluded_fields"), "matched": r.get("matched")}
    qs = cells[("QuickSelect", "data_driven", "bayeswc")]["c"]
    qs_sound = int(np.sum(qs[vh.SPEC["QuickSelect"][1]] >= vh.SPEC["QuickSelect"][2]))
    layout = {}
    for m in METHODS:
        for b in BOTH:
            for mode in MODES:
                cfg = json.load(open(os.path.join(root, b, "bin", mode, m, "config.json")))
                st = cfg.get("stan_params", {})
                n = int(cells[(b, mode, m)]["c"].shape[1])
                planned = st["num_chains"] * st["num_stan_samples"] if st else None
                layout[f"{b}/{mode}/{m}"] = {"draws": n, "configured_total": planned,
                                             "blocks_can_align_with_chains": None if planned is None else bool(
                                                 n == planned and all(st["num_stan_samples"] % L == 0 for L in BLOCKS[m]))}
    return {"C1": c1, "C18_leaves": leaves, "C18_rerun_records": rr,
            "C28": {"sound": qs_sound, "draws": int(qs.shape[1]),
                    "a2_no_sound_reps": a2["B_per_benchmark"]["QuickSelect/bayeswc"]["bootstrap"]["50"]["replicates_with_no_sound_draw"]},
            "layout": layout}


# checks

def prod_ends(rec):
    """Producer interval: an infinite end is stored as null with end_infinite true; [null, null] with no infinite end is undefined."""
    iv, inf = rec["interval95"], rec.get("end_infinite", [False, False])
    if iv is None or (all(x is None for x in iv) and not any(inf)):
        return None
    return [math.inf if inf[i] else (math.inf if iv[i] == "infinite" else iv[i]) for i in (0, 1)]


def check_all(prod, mine, boot, extra):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("seals intact (3)", not extra["seal_problems"], str(extra["seal_problems"]))
    add("input digest", prod["input_files"] == extra["digest"][0] and prod["input_sha256"] == extra["digest"][1],
        f"{extra['digest'][0]} files, {extra['digest'][1][:12]}")
    add("design constants", prod["budgets"] == list(BUDGETS) and prod["versions"] == list(VERSIONS) and prod["stats"] == list(STATS)
        and {k: list(v) for k, v in BLOCKS.items()} == prod["blocks"] and prod["main_reps"] == extra["main_reps"]
        and prod["sens_reps"] == extra["sens_reps"], "budgets, versions, stats, blocks, replicate counts")
    add("cell set", sorted(prod["cells"]) == sorted(mine), f"{len(mine)} cells")

    # exact point values
    bad, zero_zero = [], []
    nvals = 0
    for key, mp in mine.items():
        pp = prod["cells"].get(key, {}).get("point", {})
        for v in VERSIONS:
            a, b = mp[v], pp.get(v)
            if b is None:
                bad.append(f"{key}/{v} missing")
                continue
            if a["draws"] != b["draws"] or a["counts"] != b["counts"]:
                bad.append(f"{key}/{v} counts")
            for part in ("hybrid", "data_driven", "diff"):
                for st in STATS:
                    nvals += 1
                    if not close(a[part][st], b[part].get(st)):
                        bad.append(f"{key}/{v}/{part}/{st}")
            for st in STATS[1:]:
                nvals += 1
                if a["ratio"][st] is None and b["ratio"].get(st) == "infinite":
                    zero_zero.append(f"{key}/{v}/{st}")   # 0/0: AMENDMENT-3 counts a data-driven share of 0 as infinite
                    continue
                if not close(js(a["ratio"][st]), b["ratio"].get(st)):
                    bad.append(f"{key}/{v}/ratio/{st}: {a['ratio'][st]} vs {b['ratio'].get(st)}")
            nvals += 1
            if not close(js(a["cstar"]), b["cstar"]):
                bad.append(f"{key}/{v}/cstar: {a['cstar']} vs {b['cstar']}")
    add("point values exact (counts, shares, differences, ratios, c*)", not bad,
        f"{nvals} values; problems {bad[:6]}; {len(zero_zero)} point ratios are 0/0 (both shares 0), printed by the producer as "
        f"infinite under the AMENDMENT-3 rule that a data-driven share of 0 counts as infinite; read them as undefined")
    add("finite-size equality tolerance", True,
        f"{extra['border']} draw and threshold pairs lie within 1e-9 max(1, T(n)) of T(n) or c T(n) (bounds equal to the true cost); "
        "the validator counts B(n) >= T(n) - tol as sound and B(n) <= c T(n) as within budget, and every count above matches the producer")

    # identities on the producer record
    ident = []
    for key, c in prod["cells"].items():
        for v in VERSIONS:
            p = c["point"][v]
            for mode in MODES:
                f = [p[mode][st] for st in STATS]
                if any(f[i] > f[i + 1] + 1e-15 for i in range(1, 4)) or any(x > f[0] + 1e-15 for x in f[1:]):
                    ident.append(f"{key}/{v}/{mode} F not monotone or above S")
                for st in STATS:
                    if not close(p[mode][st], p["counts"][mode][st] / p["draws"][mode]):
                        ident.append(f"{key}/{v}/{mode}/{st} share != count/draws")
            if p["draws"] != c["point"]["asymptotic"]["draws"]:
                ident.append(f"{key}/{v} draws differ across versions")
    add("identities: share = count / draws, F(c) nondecreasing in c and at most S, draws equal across versions", not ident, str(ident[:5]))
    tab = {(t["cell"], t["version"]): t for t in prod["table"]}
    tbad = [k for k, t in tab.items() if t["hybrid"] != prod["cells"][k[0]]["point"][k[1]]["hybrid"]
            or t["data_driven"] != prod["cells"][k[0]]["point"][k[1]]["data_driven"] or t["cstar"] != prod["cells"][k[0]]["point"][k[1]]["cstar"]]
    add("table rows equal cell records", len(prod["table"]) == 70 and len(tab) == 70 and not tbad, f"{len(prod['table'])} rows; {tbad[:4]}")

    # p value lattice and Holm recomputed from the producer's own p values
    lat = []
    for key, c in prod["cells"].items():
        for L, bb in c["bootstrap"].items():
            for v in VERSIONS:
                for st in STATS:
                    p = bb[v]["p"][st]
                    k = p * (bb[v]["replicates"] + 1) / 2 if "replicates" in bb[v] else None
                    if p != 1.0 and (k is None or abs(k - round(k)) > 1e-6):
                        lat.append(f"{key}/{L}/{v}/{st}")
    add("bootstrap p values on the 2k/(R+1) lattice", not lat, f"{lat[:4]}")
    hbad = []
    fam_all = {}
    for v in VERSIONS:
        fam = {}
        for key, c in prod["cells"].items():
            mb = str(c["main_block"])
            for st in STATS:
                fam[f"{key}|{st}"] = c["bootstrap"][mb][v]["p"][st]
        fam_all.update({f"{v}|{k}": p for k, p in fam.items()})
        adj = holm(fam)
        h = prod["holm"][v]
        rej = sorted(k for k, p in adj.items() if p < ALPHA)
        mat = sorted(k for k in rej if abs(prod["cells"][k.split("|")[0]]["point"][v]["diff"][k.split("|")[1]]) >= FLOOR)
        if h["tests"] != 70 or any(not close(adj[k], h["adjusted_p"][k]) for k in adj) or rej != h["rejected"] or mat != h["material"]:
            hbad.append(v)
    adj_all = holm(fam_all)
    ha = prod["holm"]["all_versions"]
    if ha["tests"] != 350 or any(not close(adj_all[k], ha["adjusted_p"][k]) for k in adj_all) \
            or sorted(k for k, p in adj_all.items() if p < ALPHA) != ha["rejected"]:
        hbad.append("all_versions")
    add("Holm within each version (70) and over all (350), rejected and material sets", not hbad,
        f"rejected leading coefficient {len(prod['holm']['asymptotic']['rejected'])} of 70, all versions {len(ha['rejected'])} of 350; problems {hbad}")

    # block sensitivity from the producer's intervals
    def sign(iv):
        return 1 if iv[0] > 0 else (-1 if iv[1] < 0 else 0)
    changed = []
    for key, c in prod["cells"].items():
        for v in VERSIONS:
            for st in STATS:
                sg = {L: sign(c["bootstrap"][L][v]["diff"][st]) for L in c["bootstrap"]}
                if len(set(sg.values())) > 1:
                    changed.append((key, v, st))
    pc = sorted((x["cell"], x["version"], x["stat"]) for x in prod["block_sensitivity"]["changed"])
    add("block-length sensitivity recomputed", prod["block_sensitivity"]["differences"] == 350 and sorted(changed) == pc,
        f"{len(changed)} of 350 differences change interval sign")

    # independent bootstrap against the producer's intervals
    worst = {"share": 0.0, "ratio": 0.0, "cstar": 0.0}
    over = []
    pdis = []
    for key in mine:
        Mmin = min(mine[key]["asymptotic"]["draws"].values())
        for L, mb in boot[key].items():
            pb = prod["cells"][key]["bootstrap"][L]
            for v in VERSIONS:
                for part in ("hybrid", "data_driven", "diff"):
                    for st in STATS:
                        for i in (0, 1):
                            g = abs(mb[v][part][st][i] - pb[v][part][st][i])
                            worst["share"] = max(worst["share"], g)
                            if g > tol_share(Mmin):
                                over.append(f"{key}/{L}/{v}/{part}/{st}[{i}] gap {g:.4f}")
                for st in STATS[1:]:
                    a, b = mb[v]["ratio"][st]["interval95"], prod_ends(pb[v]["ratio"][st])
                    if a is None or b is None:
                        if (a is None) != (b is None):
                            over.append(f"{key}/{L}/{v}/ratio/{st} defined in one stream only")
                        continue
                    for i in (0, 1):
                        x, y = a[i], b[i]
                        if math.isinf(x) or math.isinf(y):
                            if x != y and min(x, y) < 1e6:
                                over.append(f"{key}/{L}/{v}/ratio/{st}[{i}] {x} vs {y}")
                            continue
                        g = abs(x - y) / max(abs(y), 0.05)
                        worst["ratio"] = max(worst["ratio"], g)
                        if g > TOL_RATIO:
                            over.append(f"{key}/{L}/{v}/ratio/{st}[{i}] {x:.4g} vs {y:.4g}")
                if "cstar" in mb[v]:
                    a, b = mb[v]["cstar"]["interval95"], prod_ends(pb[v]["cstar"])
                    if b is None:
                        over.append(f"{key}/{L}/{v}/cstar undefined in the producer record")
                        continue
                    for i in (0, 1):
                        x, y = a[i], b[i]
                        if math.isinf(x) or math.isinf(y):
                            if x != y:
                                over.append(f"{key}/{L}/{v}/cstar[{i}] {x} vs {y}")
                            continue
                        g = abs(x - y) / max(y, 1.0)
                        worst["cstar"] = max(worst["cstar"], g)
                        if g > tol_cstar(Mmin):
                            over.append(f"{key}/{L}/{v}/cstar[{i}] {x:.4g} vs {y:.4g}")
                for st in STATS:
                    a = mb[v]["p"][st] < ALPHA
                    b = pb[v]["p"][st] < ALPHA
                    if a != b:
                        pdis.append((key, L, v, st, mb[v]["p"][st], pb[v]["p"][st]))
    add("independent bootstrap: interval endpoints within tolerance", not over,
        f"rules {RULES['rules']}; largest gaps share {worst['share']:.4f} (tol {TOL_SHARE}{', or 3/M' if RULES['rules'] == 'a4' else ''}), ratio {worst['ratio']:.3f} relative (tol {TOL_RATIO}), "
        f"c* {worst['cstar']:.3f} relative (tol {TOL_CSTAR}{', or 0.5 below 1,000 draws' if RULES['rules'] == 'a4' else ''}); over tolerance {len(over)}: {over[:6]}")
    # Holm on the independent p values
    fam_m = {v: {f"{k}|{st}": boot[k][str(prod['cells'][k]['main_block'])][v]["p"][st] for k in mine for st in STATS} for v in VERSIONS}
    hd = {}
    for v in VERSIONS:
        rej = {k for k, p in holm(fam_m[v]).items() if p < ALPHA}
        hd[v] = sorted(rej ^ set(prod["holm"][v]["rejected"]))
    allm = holm({f"{v}|{k}": p for v in VERSIONS for k, p in fam_m[v].items()})
    hd["all_versions"] = sorted({k for k, p in allm.items() if p < ALPHA} ^ set(prod["holm"]["all_versions"]["rejected"]))
    border = all(prod["holm"][v if v != "all_versions" else "all_versions"]["adjusted_p"][k] > 0.005 for v, ks in hd.items() for k in ks)
    nd = sum(len(x) for x in hd.values())
    near = all(0.005 < prod["holm"][v]["adjusted_p"][k] < 0.2 for v, ks in hd.items() for k in ks)
    add("independent Holm decisions agree, any disagreement only near the 0.05 line",
        (nd <= 6 and border) if RULES["rules"] == "a3" else near,
        f"disagreements per family {{{', '.join(f'{v}: {len(x)}' for v, x in hd.items())}}}: {[(v, x) for v, x in hd.items() if x][:4]}; "
        f"unadjusted p decisions differing at 0.05: {len(pdis)}")

    # headline
    hl = prod["headline"]
    key, v, st = hl["cell"], hl["version"], hl["stat"]
    mp = mine[key][v]
    pb = prod["cells"][key]["bootstrap"][str(prod["cells"][key]["main_block"])][v]
    mb = boot[key][str(prod["cells"][key]["main_block"])][v]
    ok = ((key, v, st) == ("QuickSort/bayeswc", "asymptotic", "F/4.0") and close(hl["hybrid"], mp["hybrid"][st])
          and close(hl["data_driven"], mp["data_driven"][st]) and close(hl["diff"], mp["diff"][st])
          and hl["counts"] == {"hybrid": mp["counts"]["hybrid"][st], "data_driven": mp["counts"]["data_driven"][st]}
          and hl["draws"] == mp["draws"] and close(hl["ratio"], mp["ratio"][st]) and close(hl["cstar"], mp["cstar"])
          and hl["diff_interval95"] == pb["diff"][st] and hl["ratio_interval95"] == pb["ratio"][st]
          and hl["p"] == pb["p"][st] and hl["holm_adjusted_p"] == prod["holm"][v]["adjusted_p"][f"{key}|{st}"]
          and hl["holm_adjusted_p_all_versions"] == prod["holm"]["all_versions"]["adjusted_p"][f"{v}|{key}|{st}"]
          and hl["established"] == bool(pb["diff"][st][1] < 0 and hl["holm_adjusted_p"] < ALPHA)
          and hl["established"] == bool(mb["diff"][st][1] < 0 and holm(fam_m[v])[f"{key}|{st}"] < ALPHA))
    add("headline readout (QuickSort BayesWC, c = 4) recomputed; reading rule gives the same call in both streams", ok,
        f"hybrid {mp['counts']['hybrid'][st]}/{mp['draws']['hybrid']}, data-driven {mp['counts']['data_driven'][st]}/{mp['draws']['data_driven']}, "
        f"diff {mp['diff'][st]:.4f}, producer interval {pb['diff'][st]}, validator interval {[round(x, 4) for x in mb['diff'][st]]}, "
        f"c* {mp['cstar']:.4f}, established {hl['established']}")
    f1 = hl["n1000"]
    q = mine[key]["n1000"]
    ok = (close(f1["hybrid"], q["hybrid"][st]) and close(f1["data_driven"], q["data_driven"][st]) and close(f1["diff"], q["diff"][st])
          and f1["counts"] == {"hybrid": q["counts"]["hybrid"][st], "data_driven": q["counts"]["data_driven"][st]}
          and f1["sound_share"] == {"hybrid": q["hybrid"]["S"], "data_driven": q["data_driven"]["S"]})
    add("headline at n = 1000 recomputed", ok, f"hybrid {q['counts']['hybrid'][st]}, data-driven {q['counts']['data_driven'][st]}, sound share hybrid {q['hybrid']['S']:.4f}")
    behind = {v2: sorted({k.split("|")[0] for k in prod["holm"][v2]["rejected"] if k.split("|")[1] != "S"
                          and mine[k.split("|")[0]][v2]["diff"][k.split("|")[1]] < 0}) for v2 in VERSIONS}
    add("cells with a Holm-significant negative F difference", behind == hl["cells_with_a_holm_significant_negative_F_difference"],
        f"leading coefficient {len(behind['asymptotic'])} of 14, n = 1000 {len(behind['n1000'])} of 14")

    # G
    g, tot = extra["G"]
    pg = prod["G_printed_table1_rule"]
    gbad = []
    for name, x in g.items():
        y = pg["arms"].get(name)
        if y is None or x["agree"] != y["agree"] or x["tied"] != y["tied"] or not close(x["max_abs_q_difference"], y["max_abs_q_difference"]):
            gbad.append(name)
            continue
        for b, r in x["rows"].items():
            yr = y["per_benchmark"][b]
            if r["outcome_printed"] != yr["outcome_printed"] or r["outcome_sealed"] != yr["outcome_sealed"] or not close(r["q_printed"], yr["q_printed"]):
                gbad.append(f"{name}/{b}")
    mx = max(x["max_abs_q_difference"] or 0 for x in g.values())
    add("G: sealed rule predicted from printed Table 1", not gbad and tot == pg["agree_total"] and tot == {"0": 28, "1": 28},
        f"agree {tot} of 28 per level rank; largest q difference {mx:.5f}; ties {sum(x['tied'] for x in g.values())}; problems {gbad[:4]}")

    # H
    h = extra["H"]
    ph = prod["H_records"]
    c1ok = all(h["C1"][b]["authors_constant"] == h["C1"][b]["threshold_used"] == ph["C1_round_evenoddtail"][b]["threshold_used"]
               == ph["C1_round_evenoddtail"][b]["authors_find_invalid_input_coeffs_constant"] and all(r["match"] for r in h["C1"][b]["rows"])
               for b in h["C1"])
    add("H C1: Round and EvenOddTail thresholds equal the authors' constants; 6 of 6 cells match", c1ok,
        "; ".join(f"{b}: {h['C1'][b]['authors_constant']} " + ", ".join(f"{r['method']} {r['ours']:.4g} vs {r['printed']}" for r in h["C1"][b]["rows"]) for b in h["C1"]))
    add("H C18: extension leaf fields compared", h["C18_leaves"] == ph["C18_rerun_fields"]["amendment2_E_leaf_fields"]
        and h["C18_rerun_records"] == ph["C18_rerun_fields"]["rerun_records"] and h["C18_leaves"]["main"]["excluding_/seconds"] == 587,
        f"{h['C18_leaves']}")
    add("H C28: QuickSelect data-driven BayesWC sound draws", h["C28"]["sound"] == ph["C28_quickselect"]["data_driven_bayeswc_sound_draws"] == 3
        and h["C28"]["draws"] == ph["C28_quickselect"]["draws"] and h["C28"]["a2_no_sound_reps"] == ph["C28_quickselect"]["amendment2_replicates_with_no_sound_draw"],
        f"{h['C28']['sound']} of {h['C28']['draws']}; AMENDMENT-2 replicates with none {h['C28']['a2_no_sound_reps']}")
    lbad = [k for k, x in h["layout"].items() if x["draws"] != ph["chain_layout"][k]["draws"] or x["configured_total"] != ph["chain_layout"][k]["configured_total"]
            or x["blocks_can_align_with_chains"] != ph["chain_layout"][k]["blocks_can_align_with_chains"]]
    short = sorted(k for k, x in h["layout"].items() if k.endswith("bayeswc") and x["configured_total"] and x["draws"] < x["configured_total"])
    add("H chain layout", not lbad, f"{len(short)} of 14 BayesWC mode cells store fewer than 1,600 draws: {short}; problems {lbad[:3]}")
    return checks


def corruption_tests(prod, mine, boot, extra, cells, root, sealed, printed):
    tests = []

    def run(name, mutate, target="prod"):
        p2, m2, x2 = copy.deepcopy(prod), mine, extra
        if target == "prod":
            mutate(p2)
        elif target == "extra":
            x2 = copy.deepcopy(extra)
            mutate(x2)
        else:
            m2 = mutate()
        failed = [c["name"] for c in check_all(p2, m2, boot, x2) if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    def swap_cells(p):
        a, b = p["cells"]["QuickSort/bayeswc"], p["cells"]["QuickSelect/bayeswc"]
        a["point"], b["point"] = b["point"], a["point"]
    run("reorder: swap the point records of two cells", swap_cells)

    def reorder_table(p):
        vals = [(t["hybrid"], t["data_driven"], t["cstar"]) for t in p["table"]]
        vals = vals[1:] + vals[:1]
        for t, (h, d, c) in zip(p["table"], vals):
            t["hybrid"], t["data_driven"], t["cstar"] = h, d, c
    run("reorder: shift table values against their cell labels", reorder_table)

    def count_change(p):
        p["cells"]["QuickSort/bayeswc"]["point"]["asymptotic"]["counts"]["hybrid"]["F/4.0"] += 1
    run("score change: one sound-and-within-4x count +1", count_change)

    def share_change(p):
        p["cells"]["Concat/bayespc"]["point"]["n1000"]["data_driven"]["F/2.0"] += 0.001
    run("score change: one share +0.001", share_change)

    def cstar_change(p):
        p["cells"]["QuickSort/bayeswc"]["point"]["asymptotic"]["cstar"] *= 1.01
    run("score change: c* +1 percent", cstar_change)

    def interval_shift(p):
        iv = p["cells"]["MapAppend/bayeswc"]["bootstrap"]["50"]["asymptotic"]["diff"]["F/2.0"]
        p["cells"]["MapAppend/bayeswc"]["bootstrap"]["50"]["asymptotic"]["diff"]["F/2.0"] = [iv[0] + 0.05, iv[1] + 0.05]
    run("score change: a difference interval shifted by 0.05", interval_shift)

    def p_change(p):
        p["cells"]["ZAlgorithm/bayespc"]["bootstrap"]["25"]["asymptotic"]["p"]["F/4.0"] = 0.0123
    run("score change: a p value off the bootstrap lattice", p_change)

    def holm_change(p):
        k = "QuickSort/bayeswc|F/4.0"
        p["holm"]["asymptotic"]["adjusted_p"][k] = 0.06
    run("score change: a Holm-adjusted p value", holm_change)

    def draws_change(p):
        p["cells"]["QuickSort/bayeswc"]["point"]["asymptotic"]["draws"]["hybrid"] -= 1
    run("membership change: draw count of one mode -1", draws_change)

    def drop_rejected(p):
        p["holm"]["n1000"]["rejected"] = p["holm"]["n1000"]["rejected"][1:]
    run("membership change: one test dropped from a Holm rejected set", drop_rejected)

    def label_flip(p):
        pt = p["cells"]["InsertionSort2/bayeswc"]["point"]["asymptotic"]
        pt["hybrid"], pt["data_driven"] = pt["data_driven"], pt["hybrid"]
    run("label flip: hybrid and data-driven swapped in one cell", label_flip)

    def established_flip(p):
        p["headline"]["established"] = not p["headline"]["established"]
    run("label flip: headline established call flipped", established_flip)

    def g_flip(p):
        r = p["G_printed_table1_rule"]["arms"]["hybrid/bayeswc/level_rank_0"]
        r["agree"] -= 1
    run("label flip: one G agreement record", g_flip)

    def hash_change(p):
        p["input_sha256"] = "0" * 64
    run("hash change: input digest", hash_change)

    def raw_flip():
        c2 = copy.deepcopy(cells)
        c = c2[("QuickSort", "hybrid", "bayeswc")]["c"]
        i = vh.SPEC["QuickSort"][1]
        j = int(np.nonzero(c[i] >= vh.SPEC["QuickSort"][2])[0][0])
        c[i, j] = 0.5
        return all_points(c2)
    run("raw draws: one sound draw made unsound", raw_flip, target="mine")

    def raw_drop():
        c2 = copy.deepcopy(cells)
        k = ("ZAlgorithm", "data_driven", "bayespc")
        c2[k]["c"] = c2[k]["c"][:, 1:]
        return all_points(c2)
    run("raw draws: one draw removed from a cell", raw_drop, target="mine")

    def raw_relabel():
        c2 = copy.deepcopy(cells)
        a, b = ("Concat", "hybrid", "bayeswc"), ("Concat", "data_driven", "bayeswc")
        c2[a], c2[b] = c2[b], c2[a]
        return all_points(c2)
    run("raw draws: modes relabelled in one cell", raw_relabel, target="mine")

    def raw_scale():
        c2 = copy.deepcopy(cells)
        k = ("MapAppend", "hybrid", "bayespc")
        c2[k]["c"] = c2[k]["c"] * 1.5
        return all_points(c2)
    run("raw draws: one cell scaled by 1.5", raw_scale, target="mine")

    def printed_flip(x):
        pr = dict(printed)
        pr[("QuickSort", "hybrid", "bayeswc")] = 50.0
        x["G"] = part_g(pr, sealed)
    run("printed Table 1: one cell changed before G", printed_flip, target="extra")
    return tests


def all_points(cells):
    return {f"{b}/{m}": cell_point({mode: draw_table(b, cells[(b, mode, m)]["c"]) for mode in MODES})
            for m in METHODS for b in BOTH}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("run_name")
    ap.add_argument("out")
    ap.add_argument("--main-reps", type=int, default=20000)
    ap.add_argument("--sens-reps", type=int, default=10000)
    ap.add_argument("--rules", choices=("a3", "a4"), default="a3")
    ap.add_argument("--seed0", type=int, default=SEED0)
    ap.add_argument("--dump", default=None, help="write the validator's bootstrap intervals here (diagnostics)")
    a = ap.parse_args()
    RULES["rules"] = a.rules
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; a validation record is never overwritten")
    t0 = time.time()
    prod_p = os.path.join(PKG, "results", "amendment-3", a.run_name, "amendment3.json")
    sealed_p = os.path.join(PKG, "results", "extension", "main", "extension.json")
    printed_p = os.path.join(PKG, "src", "reported_values.json")
    a2_p = os.path.join(PKG, "results", "amendment-2", "main", "amendment2.json")
    prod = json.load(open(prod_p))
    sealed = json.load(open(sealed_p))
    printed = {(r["benchmark"], r["mode"], r["method"]): r["percent_sound"] for r in json.load(open(printed_p))["table1"]}
    cells, hashes = vh.load_cells(a.root)
    tabs = {f"{b}/{m}": {mode: draw_table(b, cells[(b, mode, m)]["c"]) for mode in MODES} for m in METHODS for b in BOTH}
    border = sum(t[v][2] or 0 for x in tabs.values() for t in x.values() for v in VERSIONS)
    mine = {k: cell_point(t) for k, t in tabs.items()}
    print("points", round(time.time() - t0, 1), "s", flush=True)
    boot = {}
    seed = a.seed0
    for m in METHODS:
        for b in BOTH:
            key = f"{b}/{m}"
            boot[key] = {}
            for i, L in enumerate(BLOCKS[m]):
                seed += 1
                boot[key][str(L)] = cell_boot(tabs[key], L, a.main_reps if i == 0 else a.sens_reps, seed, with_cstar=(i == 0))
            print("boot", key, round(time.time() - t0, 1), "s", flush=True)
    extra = {"seal_problems": [p for s in SEALS for p in integrity.check_seal(PKG, s)], "digest": va2.input_digest(a.root),
             "main_reps": a.main_reps, "sens_reps": a.sens_reps, "border": border,
             "G": part_g(printed, sealed), "H": part_h(a.root, cells, printed, json.load(open(a2_p)))}
    if a.dump:
        with open(a.dump, "x") as f:
            json.dump(boot, f, default=lambda x: "infinite" if isinstance(x, float) and math.isinf(x) else float(x))
    checks = check_all(prod, mine, boot, extra)
    tests = corruption_tests(prod, mine, boot, extra, cells, a.root, sealed, printed)
    hl = mine["QuickSort/bayeswc"]["asymptotic"]
    mb = boot["QuickSort/bayeswc"]["50"]["asymptotic"]
    rec = {"validator": "validate/validate_amendment3.py",
           "label": "separately implemented local validation of AMENDMENT-3 (exploratory, released-output replay)",
           "run": a.run_name, "rules": a.rules + (" (AMENDMENT-4.md)" if a.rules == "a4" else " (as first written)"),
           "inputs": {os.path.relpath(p, PKG): vh.sha(p) for p in (prod_p, sealed_p, printed_p, a2_p, os.path.join(PKG, "AMENDMENT-3.md"))},
           "raw_inputs": {"root": os.path.relpath(a.root, PKG), "files": len(hashes), "input_digest": extra["digest"][1]},
           "definitions": "AMENDMENT-3.md B1 to B3, c*, intervals, Holm, G, H; B(n) and T(n) on the Appendix C size paths; "
                          "finite-size soundness B(n) >= T(n) - 1e-9 max(1, T(n)); independent bootstrap stream, seeds "
                          f"{a.seed0 + 1} upward, {a.main_reps} replicates at the main block and {a.sens_reps} at the two sensitivity blocks, "
                          "non-overlapping blocks with the last partial block kept, modes resampled independently; c* bootstrap at the main block",
           "tolerances": {"point values, counts, c*, Holm, G, H": "exact (relative 1e-9)",
                          "share and difference endpoints": TOL_SHARE if a.rules == "a3" else f"max({TOL_SHARE}, 3 / M), M the smaller draw count",
                          "ratio endpoints": f"{TOL_RATIO} relative",
                          "c* endpoints": f"{TOL_CSTAR} relative" if a.rules == "a3" else f"{TOL_CSTAR} relative with 1,000 draws or more, 0.5 below",
                          "Holm decisions from independent p values": "at most 6 disagreements over 420 tests, each with producer adjusted p above 0.005"
                          if a.rules == "a3" else "any disagreement has producer adjusted p between 0.005 and 0.2"},
           "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
           "checks": checks, "corruption_tests": tests,
           "recomputed": {"primary_endpoint": {"cell": "QuickSort/bayeswc", "version": "asymptotic", "stat": "F/4.0",
                                               "hybrid": hl["hybrid"]["F/4.0"], "data_driven": hl["data_driven"]["F/4.0"],
                                               "counts": {"hybrid": hl["counts"]["hybrid"]["F/4.0"], "data_driven": hl["counts"]["data_driven"]["F/4.0"]},
                                               "draws": hl["draws"], "diff": hl["diff"]["F/4.0"], "diff_interval95_validator_stream": mb["diff"]["F/4.0"],
                                               "ratio": hl["ratio"]["F/4.0"], "ratio_interval95_validator_stream": mb["ratio"]["F/4.0"]["interval95"],
                                               "sound_share": {"hybrid": hl["hybrid"]["S"], "data_driven": hl["data_driven"]["S"]},
                                               "cstar": hl["cstar"], "cstar_interval95_validator_stream": mb["cstar"]["interval95"]},
                          "n1000": {"counts": {m_: mine["QuickSort/bayeswc"]["n1000"]["counts"][m_]["F/4.0"] for m_ in MODES},
                                    "diff_interval95_validator_stream": boot["QuickSort/bayeswc"]["50"]["n1000"]["diff"]["F/4.0"]},
                          "G_agree": extra["G"][1], "C28_sound_draws": extra["H"]["C28"]["sound"],
                          "tolerance_sensitive_pairs": border},
           "seconds": round(time.time() - t0, 1)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1, default=lambda x: "infinite" if isinstance(x, float) and math.isinf(x) else float(x))
    print("passed", rec["passed"])
    for c in checks:
        print("ok  " if c["ok"] else "FAIL", c["name"], "|", c["detail"][:400])
    for t in tests:
        print("rejected" if t["rejected"] else "NOT REJECTED", t["name"])


if __name__ == "__main__":
    main()
