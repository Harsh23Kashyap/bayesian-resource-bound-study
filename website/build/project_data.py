"""Write public/data.json from validated results only. Fails if a live validation did not pass or its input hash changed.

A validation record named in results/validation-disposition.json as superseded stays on disk unedited; the record
that supersedes it must pass instead.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
BENCHMARKS = ["MapAppend", "Concat", "InsertionSort2", "QuickSort", "QuickSelect", "MedianOfMedians", "ZAlgorithm"]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def live_validations():
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    disposition = os.path.join(PKG, "results", "validation-disposition.json")
    superseded = {}
    if os.path.exists(disposition):
        superseded = {s["record"]: s["superseded_by"] for s in load("results/validation-disposition.json")["superseded"]}
    for old, new in superseded.items():
        assert new in names, f"{old} is superseded by {new}, which is missing"
    return [n for n in names if n not in superseded]


def arm_record(arm, t1):
    out = {"q": arm["q"], "outcome": arm["outcome"], "log_ratio": arm["log_ratio"],
           "table1_percent": t1["ours"], "draws": t1["draws"]}
    if "failure_multiple" in arm:
        out["failure_multiple"] = arm["failure_multiple"]
    return out


def slack_record(amend, amend3, b):
    """Per-benchmark soundness and slack from the second amendment (BayesWC, n = 1000, blocks of 50 draws).

    QuickSelect's data-driven arm has 3 sound draws and 479 of 10,000 replicates with none (AMENDMENT-3 H), so its
    interval is not estimable and is projected as null (claim C28)."""
    rec = amend["B_per_benchmark"][f"{b}/bayeswc"]
    diff = rec["bootstrap"]["50"]["diff"]
    interval = diff["median_log_ratio_sound"]
    if b == "QuickSelect":
        h = amend3["H_records"]["C28_quickselect"]
        assert h["data_driven_bayeswc_sound_draws"] == 3 and h["amendment2_replicates_with_no_sound_draw"]["data_driven"] > 0
        interval = None
    return {"median_log_ratio_sound_diff": rec["point"]["diff"]["median_log_ratio_sound"],
            "median_log_ratio_sound_diff_interval95": interval,
            "sound_fraction_diff": rec["point"]["diff"]["sound_fraction"]}


BUDGETS = ["F/1.25", "F/2.0", "F/4.0", "F/10.0"]


def budget_mode(point, mode, with_f):
    out = {"sound": point["counts"][mode]["S"], "within4": point["counts"][mode]["F/4.0"], "draws": point["draws"][mode]}
    if with_f:
        out["F"] = [point[mode][k] for k in BUDGETS]
    return out


def budget_cells(amend3, amend5):
    """The 14 two-mode cells. BayesWC: Table 1 under a tightness budget at n = 1000 (the primary definition, C62) with
    its c* and 95% interval, the leading-coefficient counts and c* as the sensitivity (C48), and each mode's regret R
    of the held-out quantile rule with the per-benchmark difference in |R| and its interval (AMENDMENT-5, C67).
    BayesPC: counts at n = 1000 and the effective sample size of log(bound / true cost) per mode (C63); no c*,
    interval or regret, since BayesPC is described only (C65)."""
    cells = []
    a5_point = amend5["point"]["bayeswc/n1000"]["per_benchmark"]
    a5_boot = amend5["bootstrap"]["n1000/50"]["per_benchmark"]
    for method in ("bayeswc", "bayespc"):
        for b in BENCHMARKS:
            rec = amend3["cells"][f"{b}/{method}"]
            n1000, lead = rec["point"]["n1000"], rec["point"]["asymptotic"]
            boot = rec["bootstrap"][str(rec["main_block"])]
            cell = {"benchmark": b, "method": method,
                    "data_driven": budget_mode(n1000, "data_driven", True), "hybrid": budget_mode(n1000, "hybrid", True),
                    "lead": {m: budget_mode(lead, m, False) for m in ("data_driven", "hybrid")}}
            if method == "bayeswc":
                cell["cstar"] = n1000["cstar"]
                cell["cstar_interval95"] = boot["n1000"]["cstar"]["interval95"]
                cell["cstar_lead"] = lead["cstar"]
                cell["cstar_lead_interval95"] = boot["asymptotic"]["cstar"]["interval95"]
                p = a5_point[b]
                cell["regret"] = {"hybrid": p["hybrid"]["R_Q"], "data_driven": p["data_driven"]["R_Q"],
                                  "hybrid_sound": p["hybrid"]["sound_Q"], "data_driven_sound": p["data_driven"]["sound_Q"],
                                  "diff": p["dQ"], "diff_interval95": a5_boot[b]["dQ"]["interval95"]}
            else:
                cell["ess"] = {m: amend5["ess"][f"{b}/{m}/bayespc"]["ess_log_rho_1000"] for m in ("data_driven", "hybrid")}
            cells.append(cell)
    return cells


INFLUENCE_KEYS = ("delta_Q", "delta_Q_inner95", "delta_Q_full95_sensitivity", "delta_K", "safe_of_n", "mean_slack",
                  "lead_delta_Q", "benchmarks")


def influence(amend6):
    """AMENDMENT-6's delete-one-benchmark table (C78): the all-7 row, then one row per dropped benchmark, each with the
    coverage contrast, its draws-only interval and sensitivity range, the safety-factor contrast, the safe quantile-rule
    reports, their mean log(bound / true cost) and the leading-coefficient contrast with m fixed."""
    rows = []
    for r in amend6["influence_table"]:
        row = {"set": r["set"], "dropped": None if r["set"] == "all" else r["set"].split(":", 1)[1]}
        row.update({k: r[k] for k in INFLUENCE_KEYS})
        rows.append(row)
    return rows


def margin_record(p):
    """AMENDMENT-6, all 7 benchmarks, coverage at n = 1000 (C79): per mode, m (the mode's own best sampled sound draw,
    as rho = B(1000) / T(1000)) and the signed margin log(s / T) of the quantile-rule report, safe when it is at least 0."""
    return {mode: {"m": p[mode]["m"], "margin": p[mode]["slack_Q"], "safe": p[mode]["safe_Q"]} for mode in ("hybrid", "data_driven")}


def regret_summary(amend5):
    """AMENDMENT-5's primary endpoint, its control and the leading-coefficient sensitivity (C51, C52, C53, C58)."""
    prim = amend5["primary"]
    summ = amend5["point"]["bayeswc/n1000"]["summary"]
    # no Holm value is projected; the page quotes the AMENDMENT-6 conditional draws-only range (C51) instead
    return {"point": prim["point"], "interval95_full": prim["interval95_full"], "interval95_inner": prim["interval95_inner"],
            "mean_abs_hybrid": summ["mean_LQ_hybrid"], "mean_abs_data_driven": summ["mean_LQ_data_driven"],
            "control": {k: prim["control"][k] for k in ("point", "interval95_full")},
            "lead": {"point": amend5["point"]["bayeswc/lead"]["summary"]["delta_Q"],
                     "interval95_full": amend5["bootstrap"]["lead/50"]["full_Q"]["interval95"]}}


def both_sound(amend):
    """The fixed-denominator companion of the sealed rule (AMENDMENT-2 C, blocks of 50; claim C30)."""
    c = amend["C_both_sound"]
    return {"benchmarks": c["benchmarks"], "mean_D": c["mean_D"], "interval95_full": c["fixed_q"]["50"]["subset"]["interval95_full"]}


def main():
    live = live_validations()
    assert live, "no validation results"
    for name in live:
        rec = load(f"results/{name}")
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            path = os.path.join(PKG, rel)
            if rel.startswith("private/") and not os.path.exists(path):
                # private inputs (the paper's text) are not shipped; the record's hash was checked where it was made
                print(f"note: {rel} is private and absent here; its hash in {name} is not rechecked")
                continue
            assert sha256(path) == digest, f"{rel} changed after {name}"
    ext = load("results/extension/main/extension.json")
    rep = load("results/reproduction/main/reproduction.json")
    amend = load("results/amendment-2/main/amendment2.json")
    amend3 = load("results/amendment-3/main/amendment3.json")
    amend5 = load("results/amendment-5/main/amendment5.json")
    amend6 = load("results/amendment-6/main/amendment6.json")
    t1 = {(r["benchmark"], r["mode"], r["method"]): r for r in rep["table1"]}
    prim = ext["primary"]
    benchmarks = []
    for b in BENCHMARKS:
        benchmarks.append({
            "name": b,
            "data_driven": arm_record(ext["arms"]["data_driven/bayeswc"][b], t1[(b, "data_driven", "bayeswc")]),
            "hybrid": arm_record(ext["arms"]["hybrid/bayeswc"][b], t1[(b, "hybrid", "bayeswc")]),
            "log_ratio_diff": prim["per_benchmark_log_ratio_diff"][b],
            "slack": slack_record(amend, amend3, b),
        })
    claims = load("claims.json")["claims"]
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "validations": live,
        "benchmarks": benchmarks,
        "primary": {k: prim[k] for k in ("mean_log_ratio_diff", "ratio", "pairs", "interval95_full", "interval95_inner", "ratio_interval95_full")},
        "counts": ext["counts"],
        "reproduction": rep["summary"],
        "both_sound": both_sound(amend),
        "regret": regret_summary(amend5),
        "budget": {"budgets": amend3["budgets"], "version": "n1000", "cells": budget_cells(amend3, amend5)},
        "influence": influence(amend6),
    }
    folds = {r["dropped"]: r for r in data["influence"]}
    per = amend6["point"]["n1000"]["folds"]["all"]["per_benchmark"]
    for cell in data["budget"]["cells"]:
        if cell["method"] == "bayeswc":
            f = folds[cell["benchmark"]]
            cell["drop"] = {"delta_Q": f["delta_Q"], "delta_Q_inner95": f["delta_Q_inner95"], "lead_delta_Q": f["lead_delta_Q"]}
            cell["margin"] = margin_record(per[cell["benchmark"]])
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), "from", ", ".join(live))


if __name__ == "__main__":
    main()
