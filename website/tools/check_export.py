"""Check a record downloaded from the study page against the data it claims to come from.

Usage: python3 website/tools/check_export.py <record.json> [data.json]
The data file defaults to website/dist/data.json, then website/public/data.json. Exit 0 and ACCEPTED when the
record's hash, claim ids and budget values all agree with the data; exit 1 with the reasons otherwise.

A record is one benchmark cell, a benchmark and a method (BayesWC or BayesPC), read at n = 1000: each mode's sound
draws, its draws sound and within 4 times the true cost and its shares within 1.25, 2, 4 and 10 times (AMENDMENT-3),
with the leading-coefficient counts beside them. A BayesWC record adds the crossover c* with its 95% interval under
both definitions, each mode's regret R of the held-out quantile rule (AMENDMENT-5) and the 7-benchmark contrast with
that benchmark dropped (AMENDMENT-6), and per mode m with the signed margin log(s / T) of the quantile-rule report
(AMENDMENT-6, C79); a BayesPC record adds the effective sample sizes instead, since BayesPC is
described only.
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]
NEEDED_CLAIMS = {"bayeswc": {"C48", "C51", "C62", "C67", "C78", "C79"}, "bayespc": {"C63", "C65"}}
WC_ONLY = ("cstar", "cstar_interval95", "cstar_lead", "cstar_lead_interval95", "regret", "drop", "margin")


def check_mode(name, mode):
    """Internal consistency of one mode: counts within their draws, the share within 4 times equal to its count over
    the draws, and a share within a budget never above the share within a larger budget or above the sound share."""
    problems = []
    try:
        draws, sound, within4, f = mode["draws"], mode["sound"], mode["within4"], mode["F"]
    except (KeyError, TypeError):
        return [f"{name}: missing fields"]
    if not (isinstance(draws, int) and draws > 0 and 0 <= within4 <= sound <= draws):
        problems.append(f"{name}: counts are not 0 <= within4 <= sound <= draws")
        return problems
    if len(f) != 4 or not math.isclose(f[2], within4 / draws, abs_tol=1e-12):
        problems.append(f"{name}: the share within 4 times is not within4 / draws")
    elif any(a > b + 1e-12 for a, b in zip(f, f[1:])) or f[-1] > sound / draws + 1e-12:
        problems.append(f"{name}: shares within a budget are not increasing up to the sound share")
    return problems


def check(record, data):
    if not isinstance(record, dict) or not isinstance(data, dict):
        return ["record and data must be JSON objects"]
    if not all(isinstance(record.get(key), str) for key in ("benchmark", "method")):
        return ["benchmark and method must be strings"]
    claim_ids = record.get("claim_ids")
    if not isinstance(claim_ids, list) or not all(isinstance(value, str) for value in claim_ids):
        return ["claim_ids must be an array of strings"]
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    if digest != data.get("data_sha256"):
        problems.append("the data file does not match its own data_sha256")
    if type(record.get("schema")) is not int or record["schema"] != 1:
        problems.append("record schema is not 1")
    if record.get("data_sha256") != data.get("data_sha256"):
        problems.append("record was exported from different data (data_sha256 differs)")
    if record.get("package_version") != data.get("package_version"):
        problems.append("package_version differs")
    cells = {(c["benchmark"], c["method"]): c for c in data.get("budget", {}).get("cells", [])}
    cell = cells.get((record.get("benchmark"), record.get("method")))
    if cell is None:
        return problems + [f"unknown cell {record.get('benchmark')!r} {record.get('method')!r}"]
    ids = {c["id"] for c in data["claims"]}
    need = NEEDED_CLAIMS[cell["method"]]
    claim_ids = record.get("claim_ids") or []
    if not claim_ids or any(c not in ids for c in claim_ids) or not need <= set(claim_ids):
        problems.append(f"claim ids missing or unknown (need {', '.join(sorted(need))}): {claim_ids}")
    if record.get("budgets") != data["budget"]["budgets"]:
        problems.append("budget list differs from the data")
    for mode in ("data_driven", "hybrid"):
        if record.get(mode) != cell[mode]:
            problems.append(f"{mode} values differ from the data")
        else:
            problems += check_mode(mode, record[mode])
    if record.get("lead") != cell["lead"]:
        problems.append("leading-coefficient counts differ from the data")
    if cell["method"] == "bayeswc":
        for key in WC_ONLY:
            if record.get(key) != cell[key]:
                problems.append(f"{key} differs from the data")
        if not problems:
            for key in ("cstar", "cstar_lead"):
                c, lo_hi = record[key], record[f"{key}_interval95"]
                if not (c >= 1 and lo_hi[0] >= 1 and lo_hi[0] <= lo_hi[1]):
                    problems.append(f"{key} and its interval must be at least 1, lower end first")
            r = record["regret"]
            if not math.isclose(abs(r["hybrid"]) - abs(r["data_driven"]), r["diff"], abs_tol=1e-9):
                problems.append("regret difference is not |R hybrid| minus |R data-driven|")
            if (r["hybrid"] >= 0) != r["hybrid_sound"] or (r["data_driven"] >= 0) != r["data_driven_sound"]:
                problems.append("a regret below 0 must be marked unsound, and only then")
            for mode, v in record["margin"].items():
                if not (v["m"] >= 1 - 1e-9 and (v["margin"] >= 0) == v["safe"]):
                    problems.append(f"{mode}: m must be at least 1 and a margin below 0 marked unsafe, and only then")
            d = record["drop"]
            lo, hi = d["delta_Q_inner95"]
            if not lo <= hi:
                problems.append("the fold's draws-only interval must have its lower end first")
            folds = {f["dropped"]: f for f in data.get("influence", [])}
            f = folds.get(record["benchmark"])
            if f is None or f["delta_Q"] != d["delta_Q"] or f["lead_delta_Q"] != d["lead_delta_Q"]:
                problems.append("the fold line differs from the data's delete-one table")
    else:
        if any(k in record for k in WC_ONLY):
            problems.append("a BayesPC record carries c*, an interval or a regret: BayesPC is described only")
        if record.get("ess") != cell["ess"]:
            problems.append("effective sample sizes differ from the data")
    return problems


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip())
        sys.exit(2)
    path = sys.argv[2] if len(sys.argv) > 2 else next((p for p in DEFAULTS if os.path.exists(p)), None)
    if path is None:
        print("REJECTED: no data.json found; build the site or supply its path")
        sys.exit(1)
    try:
        with open(sys.argv[1]) as f:
            record = json.load(f)
        with open(path) as f:
            data = json.load(f)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"REJECTED: unable to read JSON input ({type(error).__name__})")
        sys.exit(1)
    problems = check(record, data)
    for p in problems:
        print("REJECTED:", p)
    if problems:
        sys.exit(1)
    print(f"ACCEPTED: {record['benchmark']} {record['method']} record matches data_sha256 {data['data_sha256'][:12]} "
          f"and claims {', '.join(record['claim_ids'])}")


if __name__ == "__main__":
    main()
