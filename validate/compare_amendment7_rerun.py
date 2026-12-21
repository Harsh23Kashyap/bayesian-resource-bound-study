"""Compare the AMENDMENT-7 main run with a clean rerun, leaf by leaf, timings excluded.

Usage: python validate/compare_amendment7_rerun.py <rerun_name> <rerun_benchmark_suite> <out.json>
Rule (PROTOCOL.md Rerun tolerance; AMENDMENT-7 seeds fixed): every compared field must be exactly equal.
The rerun's raw inputs must have the same 153-file digest as the main run's.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import validate_amendment2 as va2  # noqa: E402

EXCLUDED = {"/seconds"}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    run, root, out = sys.argv[1], sys.argv[2], sys.argv[3]
    a_p = os.path.join(PKG, "results", "amendment-7", "main", "amendment7.json")
    b_p = os.path.join(PKG, "results", "amendment-7", run, "amendment7.json")
    a, b = dict(va2.leaves(json.load(open(a_p)))), dict(va2.leaves(json.load(open(b_p))))
    keys = sorted((set(a) | set(b)) - EXCLUDED)
    diffs = [{"field": k, "main": a.get(k, "<missing>"), run: b.get(k, "<missing>")}
             for k in keys if a.get(k, "<missing>") != b.get(k, "<missing>")]
    steps = [[json.loads(ln)["step"] for ln in open(os.path.join(PKG, "results", "amendment-7", r, "progress.jsonl"))] for r in ("main", run)]
    if steps[0] != steps[1]:
        diffs.append({"field": "progress.jsonl steps", "main": steps[0], run: steps[1]})
    files, digest = va2.input_digest(root)
    if (files, digest) != (a.get("/input_files"), a.get("/input_sha256")):
        diffs.append({"field": "rerun raw input digest", "main": [a.get("/input_files"), a.get("/input_sha256")], run: [files, digest]})
    rel = os.path.relpath(root, PKG)
    rec = {"label": "clean rerun of AMENDMENT-7",
           "environment": "fresh clone of github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102 "
                          f"({os.path.dirname(rel)}, {files} input files, digest {digest}); "
                          "fresh venv from environment/uv.lock with uv sync --frozen --no-cache through prt heavy (private/rerun7/venv, CPython 3.12.13, numpy 2.1.3); "
                          "src, scripts, validate and tests __pycache__ removed first; python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, PATH=/usr/bin:/bin",
           "commands": [
               "git clone --depth 1 https://github.com/LongPham7/hybrid_aara_artifact private/rerun7/hybrid_aara_artifact && git -C private/rerun7/hybrid_aara_artifact rev-parse HEAD  (prints 202025425d37db2bcb84af010278cbfaa1158102)",
               "cd ../../toolkit && PRT_HEAVY_GB=1 python3 -m prt heavy -- /bin/sh -c \"cd <pkg> && UV_PROJECT_ENVIRONMENT=<pkg>/private/rerun7/venv uv sync --frozen --no-cache --project environment\"",
               "cd <pkg> && command find src scripts validate tests -name __pycache__ -type d -prune -exec rm -rf {} +",
               "cd <pkg> && python3 scripts/run_amendment7_with_receipt.py rerun <pkg>/private/rerun7/venv/bin/python <pkg>/private/rerun7/hybrid_aara_artifact/benchmark_suite",
               f"cd <pkg> && private/rerun7/venv/bin/python -B validate/compare_amendment7_rerun.py {run} {rel} {os.path.relpath(out, PKG)}"],
           "compared": [f"results/amendment-7/main/amendment7.json vs results/amendment-7/{run}/amendment7.json: {len(keys)} leaf fields "
                        "(BayesPC counts; layout check; 17 BayesWC cell records with ACF, split and quarter R-hat, ESS, Wilson intervals, "
                        "chain and quarter tables and retention; the other Concat hybrid layout; c* subsets; C1 and C2 chain-stratified "
                        "bootstrap at blocks 12, 6, 25 and the other Concat layout; survival table; primary)",
                        "progress.jsonl step names", "raw input digest of the fresh clone"],
           "excluded_fields": sorted(EXCLUDED) + ["progress.jsonl seconds (timings)"],
           "tolerances": {"all compared fields": "exact equality (same seeds)"},
           "matched": not diffs, "differences": diffs[:50], "n_differences": len(diffs),
           "hashes": {os.path.relpath(p, PKG): sha(p) for p in (a_p, b_p)}}
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print("matched", rec["matched"], "fields", len(keys), "differences", len(diffs))


if __name__ == "__main__":
    main()
