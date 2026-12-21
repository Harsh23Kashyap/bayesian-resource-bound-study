"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference.

It also formats each projected number the way the page shows it and checks that the shown string is a display
value of a claim, so the page cannot print a number that claims.json does not hold.
"""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def fmt_cstar(x):
    """c* as the page prints it: 1 exactly as "1", three figures under 100 (three decimals when two would read 1.00),
    whole numbers from 100."""
    if x == 1:
        return "1"
    if x >= 100:
        return f"{x:.0f}"
    text = f"{x:.2f}"
    return f"{x:.3f}" if text == "1.00" else text


def tokens(values):
    return {str(v).replace(",", "").rstrip(",") for v in values}


def l2(x):
    return f"{x:.2f}"


def check_budget(data, amend3, amend5, claims):
    """Every cell field against AMENDMENT-3 (n = 1000 and the leading coefficient) and AMENDMENT-5, and every string the
    page prints for a cell against the claim that holds it: C62 (n = 1000 counts and c*), C48 (leading-coefficient
    counts and c*), C67 (regret per benchmark), C63 (BayesPC counts and effective sample sizes)."""
    problems = []
    def shown(*ids):
        out = set()
        for i in ids:
            out |= tokens(claims[i]["display_values"])
        return out
    wc_n1000, wc_lead, wc_regret, pc = shown("C62"), shown("C48"), shown("C67"), shown("C63")
    budget = data.get("budget") or {}
    if budget.get("budgets") != amend3["budgets"] or budget.get("version") != "n1000":
        problems.append("budget list or version differs from AMENDMENT-3 n1000")
    cells = budget.get("cells") or []
    if len(cells) != 14:
        problems.append(f"{len(cells)} budget cells, expected 14")
    keys = ["F/1.25", "F/2.0", "F/4.0", "F/10.0"]
    a5p = amend5["point"]["bayeswc/n1000"]["per_benchmark"]
    a5b = amend5["bootstrap"]["n1000/50"]["per_benchmark"]
    for c in cells:
        rec = amend3["cells"][f"{c['benchmark']}/{c['method']}"]
        n1000, lead = rec["point"]["n1000"], rec["point"]["asymptotic"]
        boot = rec["bootstrap"][str(rec["main_block"])]
        tag = f"{c['benchmark']} {c['method']}"
        wc = c["method"] == "bayeswc"
        for mode in ("data_driven", "hybrid"):
            m = c[mode]
            want = {"sound": n1000["counts"][mode]["S"], "within4": n1000["counts"][mode]["F/4.0"],
                    "draws": n1000["draws"][mode], "F": [n1000[mode][k] for k in keys]}
            if m != want:
                problems.append(f"{tag} {mode} differs from AMENDMENT-3 n1000")
                continue
            if m["within4"] > m["sound"] or abs(m["F"][2] - m["within4"] / m["draws"]) > 1e-12:
                problems.append(f"{tag} {mode}: within-4 count does not agree with its share")
            lw = {"sound": lead["counts"][mode]["S"], "within4": lead["counts"][mode]["F/4.0"], "draws": lead["draws"][mode]}
            if c["lead"][mode] != lw:
                problems.append(f"{tag} {mode} leading-coefficient counts differ from AMENDMENT-3")
            allowed = wc_n1000 if wc else pc
            # a BayesPC panel prints its stored draws and within-4 count only (C63 states no BayesPC sound count)
            for text in ((str(m["sound"]), str(m["within4"]), str(m["draws"])) if wc else (str(m["within4"]), str(m["draws"]))):
                if text not in allowed:
                    problems.append(f"{tag} {mode}: shown value {text} is not a {'C62' if wc else 'C63'} display value")
            if wc and (str(lw["within4"]) not in wc_lead or str(lw["draws"]) not in wc_lead):
                problems.append(f"{tag} {mode}: shown leading-coefficient count is not a C48 display value")
        if wc:
            if c.get("cstar") != n1000["cstar"] or c.get("cstar_interval95") != boot["n1000"]["cstar"]["interval95"]:
                problems.append(f"{tag}: c* at n = 1000 or its interval differs from AMENDMENT-3")
            if c.get("cstar_lead") != lead["cstar"] or c.get("cstar_lead_interval95") != boot["asymptotic"]["cstar"]["interval95"]:
                problems.append(f"{tag}: leading-coefficient c* or its interval differs from AMENDMENT-3")
            for x in [c["cstar"], *c["cstar_interval95"]]:
                if fmt_cstar(x) not in wc_n1000:
                    problems.append(f"{tag}: shown c* value {fmt_cstar(x)} is not a C62 display value")
            for x in [c["cstar_lead"], *c["cstar_lead_interval95"]]:
                if fmt_cstar(x) not in wc_lead:
                    problems.append(f"{tag}: shown leading-coefficient c* {fmt_cstar(x)} is not a C48 display value")
            p = a5p[c["benchmark"]]
            want = {"hybrid": p["hybrid"]["R_Q"], "data_driven": p["data_driven"]["R_Q"],
                    "hybrid_sound": p["hybrid"]["sound_Q"], "data_driven_sound": p["data_driven"]["sound_Q"],
                    "diff": p["dQ"], "diff_interval95": a5b[c["benchmark"]]["dQ"]["interval95"]}
            if c.get("regret") != want:
                problems.append(f"{tag}: regret differs from AMENDMENT-5")
            else:
                for x in (want["hybrid"], want["data_driven"], want["diff"], *want["diff_interval95"]):
                    if l2(x).lstrip("-") not in wc_regret and l2(x) not in wc_regret:
                        problems.append(f"{tag}: shown regret value {l2(x)} is not a C67 display value")
            if "ess" in c:
                problems.append(f"{tag}: a BayesWC cell carries a BayesPC field")
        else:
            for k in ("cstar", "cstar_interval95", "cstar_lead", "cstar_lead_interval95", "regret"):
                if k in c:
                    problems.append(f"{tag}: BayesPC is described only, but the cell carries {k}")
            for mode in ("data_driven", "hybrid"):
                want = amend5["ess"][f"{c['benchmark']}/{mode}/bayespc"]["ess_log_rho_1000"]
                if (c.get("ess") or {}).get(mode) != want:
                    problems.append(f"{tag} {mode}: effective sample size differs from AMENDMENT-5")
                elif f"{want:.1f}" not in pc:
                    problems.append(f"{tag} {mode}: shown effective sample size {want:.1f} is not a C63 display value")
    return problems


def check_regret(data, amend, amend5, claims):
    """The regret summary against AMENDMENT-5 and C51, C52, C58; the both-sound interval against AMENDMENT-2 and C30."""
    problems = []
    prim = amend5["primary"]
    summ = amend5["point"]["bayeswc/n1000"]["summary"]
    want = {"point": prim["point"], "interval95_full": prim["interval95_full"], "interval95_inner": prim["interval95_inner"],
            "mean_abs_hybrid": summ["mean_LQ_hybrid"], "mean_abs_data_driven": summ["mean_LQ_data_driven"],
            "control": {k: prim["control"][k] for k in ("point", "interval95_full")},
            "lead": {"point": amend5["point"]["bayeswc/lead"]["summary"]["delta_Q"],
                     "interval95_full": amend5["bootstrap"]["lead/50"]["full_Q"]["interval95"]}}
    if data.get("regret") != want:
        problems.append("regret summary differs from AMENDMENT-5")
    c = amend["C_both_sound"]
    bs = {"benchmarks": c["benchmarks"], "mean_D": c["mean_D"], "interval95_full": c["fixed_q"]["50"]["subset"]["interval95_full"]}
    if data.get("both_sound") != bs:
        problems.append("both-sound interval differs from AMENDMENT-2")
    else:
        c30 = tokens(claims["C30"]["display_values"])
        for text in (f"{bs['mean_D']:.2f}", f"{bs['interval95_full'][0]:.2f}", f"{bs['interval95_full'][1]:.3f}"):
            if text not in c30:
                problems.append(f"both-sound value {text} is not a C30 display value")
    c4 = tokens(claims["C4"]["display_values"]) | tokens(claims["C5"]["display_values"])
    p = data["primary"]
    for text in (f"{p['mean_log_ratio_diff']:.3f}", f"{p['interval95_full'][0]:.2f}", f"{p['interval95_full'][1]:.2f}"):
        if text not in c4:
            problems.append(f"printed sealed-rule value {text} is not a C4 or C5 display value")
    return problems


def f2(x):
    """The fold lane's format, the same as C78's: two decimals, three where two would print a nonzero end as 0.00."""
    return f"{x:.3f}" if abs(x) < 0.01 else f"{x:.2f}"


def check_influence(data, amend6, claims):
    """The delete-one table against AMENDMENT-6 and every string the fold lane prints against C78 (with C71 and C73), and
    each BayesWC cell's fold line against the row that drops its benchmark."""
    problems = []
    keys = ("delta_Q", "delta_Q_inner95", "delta_Q_full95_sensitivity", "delta_K", "safe_of_n", "mean_slack",
            "lead_delta_Q", "benchmarks")
    want = []
    for r in amend6["influence_table"]:
        row = {"set": r["set"], "dropped": None if r["set"] == "all" else r["set"].split(":", 1)[1]}
        row.update({k: r[k] for k in keys})
        want.append(row)
    if data.get("influence") != want:
        return ["influence table differs from AMENDMENT-6"]
    shown = tokens(claims["C78"]["display_values"]) | tokens(claims["C71"]["display_values"]) | tokens(claims["C73"]["display_values"])
    for r in want:
        for x in (r["delta_Q"], *r["delta_Q_inner95"], *r["delta_Q_full95_sensitivity"], r["lead_delta_Q"]):
            if f2(x) not in shown and f2(x).lstrip("-") not in shown:
                problems.append(f"{r['set']}: shown fold value {f2(x)} is not a C78 display value")
    folds = {r["dropped"]: r for r in want}
    per = amend6["point"]["n1000"]["folds"]["all"]["per_benchmark"]
    c79 = tokens(claims["C79"]["display_values"])
    for c in data["budget"]["cells"]:
        if c["method"] == "bayeswc":
            f = folds[c["benchmark"]]
            if c.get("drop") != {"delta_Q": f["delta_Q"], "delta_Q_inner95": f["delta_Q_inner95"], "lead_delta_Q": f["lead_delta_Q"]}:
                problems.append(f"{c['benchmark']} bayeswc: fold line differs from AMENDMENT-6")
            p = per[c["benchmark"]]
            want_m = {mode: {"m": p[mode]["m"], "margin": p[mode]["slack_Q"], "safe": p[mode]["safe_Q"]} for mode in ("hybrid", "data_driven")}
            if c.get("margin") != want_m:
                problems.append(f"{c['benchmark']} bayeswc: m or signed margin differs from AMENDMENT-6")
            else:
                for mode, v in want_m.items():
                    if (v["margin"] >= 0) != v["safe"]:
                        problems.append(f"{c['benchmark']} {mode}: safe flag disagrees with the sign of the margin")
                    for x in (v["m"], v["margin"]):
                        if l2(x) not in c79 and l2(x).lstrip("-") not in c79:
                            problems.append(f"{c['benchmark']} {mode}: shown value {l2(x)} is not a C79 display value")
        elif "drop" in c or "margin" in c:
            problems.append(f"{c['benchmark']} bayespc: BayesPC is described only, but the cell carries a fold line or margin")
    return problems


def main():
    with open(DIST) as f:
        data = json.load(f)
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append("claim count differs")

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")

    ext = load("results/extension/main/extension.json")
    rep = load("results/reproduction/main/reproduction.json")
    amend = load("results/amendment-2/main/amendment2.json")
    amend3 = load("results/amendment-3/main/amendment3.json")
    amend5 = load("results/amendment-5/main/amendment5.json")
    amend6 = load("results/amendment-6/main/amendment6.json")
    slack_shown = set(claims["C28"]["display_values"])
    t1 = {(r["benchmark"], r["mode"], r["method"]): r for r in rep["table1"]}
    shown = set()
    for cid in ("C7", "C9", "C22"):
        shown.update(claims[cid]["display_values"])
    for b in data["benchmarks"]:
        name = b["name"]
        for mode, key in (("data_driven", "data_driven/bayeswc"), ("hybrid", "hybrid/bayeswc")):
            arm, src, row = b[mode], ext["arms"][key][name], t1[(name, mode, "bayeswc")]
            for field in ("q", "outcome", "log_ratio"):
                if arm[field] != src[field]:
                    problems.append(f"{name} {mode} {field} differs from results")
            if arm.get("failure_multiple") != src.get("failure_multiple"):
                problems.append(f"{name} {mode} failure_multiple differs from results")
            if arm["table1_percent"] != row["ours"] or arm["draws"] != row["draws"]:
                problems.append(f"{name} {mode} Table 1 value differs from results")
            for text in (f"{arm['q']:.3f}", f"{arm['log_ratio']:.2f}", f"{arm['table1_percent']:.1f}"):
                if text not in shown and text.rstrip("0").rstrip(".") not in shown:
                    problems.append(f"{name} {mode}: shown value {text} is not a claim display value")
            if "failure_multiple" in arm:
                text = f"{arm['failure_multiple']:.3f}".rstrip("0").rstrip(".")
                if text not in shown:
                    problems.append(f"{name} {mode}: failure multiple {text} is not a claim display value")
        if b["log_ratio_diff"] != ext["primary"]["per_benchmark_log_ratio_diff"][name]:
            problems.append(f"{name} log ratio difference differs from results")
        if f"{b['log_ratio_diff']:.2f}" not in shown:
            problems.append(f"{name}: shown difference {b['log_ratio_diff']:.2f} is not a claim display value")
        src = amend["B_per_benchmark"][f"{name}/bayeswc"]
        want = {"median_log_ratio_sound_diff": src["point"]["diff"]["median_log_ratio_sound"],
                "median_log_ratio_sound_diff_interval95": src["bootstrap"]["50"]["diff"]["median_log_ratio_sound"],
                "sound_fraction_diff": src["point"]["diff"]["sound_fraction"]}
        if name == "QuickSelect":
            # 3 sound data-driven draws; replicates with none were dropped, so no interval is shown (C28, AMENDMENT-3 H)
            h = amend3["H_records"]["C28_quickselect"]
            if h["data_driven_bayeswc_sound_draws"] != 3:
                problems.append("QuickSelect sound-draw count differs from AMENDMENT-3 H")
            want["median_log_ratio_sound_diff_interval95"] = None
        if b.get("slack") != want:
            problems.append(f"{name} slack record differs from the second amendment's results")
        else:
            # the page prints the point with its sign and the interval ends to two decimals
            point = want["median_log_ratio_sound_diff"]
            texts = [f"{point:+.2f}"] + [f"{x:.2f}" for x in (want["median_log_ratio_sound_diff_interval95"] or [])]
            for text in texts:
                if text not in slack_shown:
                    problems.append(f"{name}: shown slack value {text} is not a C28 display value")
    problems += check_budget(data, amend3, amend5, claims)
    problems += check_regret(data, amend, amend5, claims)
    problems += check_influence(data, amend6, claims)
    for k, v in data["primary"].items():
        if ext["primary"][k] != v:
            problems.append(f"primary {k} differs from results")
    if data["counts"] != ext["counts"]:
        problems.append("counts differ from results")
    if data["reproduction"] != rep["summary"]:
        problems.append("reproduction summary differs from results")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
