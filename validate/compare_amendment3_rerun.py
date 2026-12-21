"""Compare the AMENDMENT-3 main run with a clean rerun, leaf by leaf, timings excluded.

Usage: python validate/compare_amendment3_rerun.py <rerun_name> <out.json>
Rule (PROTOCOL.md Rerun tolerance, AMENDMENT-3 seeds fixed): every compared field must be exactly equal.
"""
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDED = {"/seconds"}


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}/{i}")
    else:
        yield path, x


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    run, out = sys.argv[1], sys.argv[2]
    a_p = os.path.join(PKG, "results", "amendment-3", "main", "amendment3.json")
    b_p = os.path.join(PKG, "results", "amendment-3", run, "amendment3.json")
    a, b = dict(leaves(json.load(open(a_p)))), dict(leaves(json.load(open(b_p))))
    keys = sorted((set(a) | set(b)) - EXCLUDED)
    diffs = [{"field": k, "main": a.get(k, "<missing>"), run: b.get(k, "<missing>")} for k in keys if a.get(k, "<missing>") != b.get(k, "<missing>")]
    # progress.jsonl differs only in timings; compare its step names
    steps = [[json.loads(ln)["step"] for ln in open(os.path.join(PKG, "results", "amendment-3", r, "progress.jsonl"))] for r in ("main", run)]
    if steps[0] != steps[1]:
        diffs.append({"field": "progress.jsonl steps", "main": steps[0], run: steps[1]})
    rec = {"label": "clean rerun of AMENDMENT-3",
           "environment": "fresh clone of github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102 "
                          "(private/rerun4/hybrid_aara_artifact, 153 input files, digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de); "
                          "fresh venv from environment/uv.lock with uv sync --frozen --no-cache through prt heavy (private/rerun4/venv, CPython 3.12.13, numpy 2.1.3); "
                          "src, scripts, validate and tests __pycache__ removed first; python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, PATH=/usr/bin:/bin",
           "commands": [
               "git clone --depth 1 https://github.com/LongPham7/hybrid_aara_artifact private/rerun4/hybrid_aara_artifact && git -C private/rerun4/hybrid_aara_artifact rev-parse HEAD  (prints 202025425d37db2bcb84af010278cbfaa1158102)",
               "cd ../../toolkit && PRT_HEAVY_GB=1 python3 -m prt heavy -- /bin/sh -c \"cd <pkg> && UV_PROJECT_ENVIRONMENT=<pkg>/private/rerun4/venv uv sync --frozen --no-cache --project environment\"",
               "cd <pkg> && python3 scripts/run_amendment3_with_receipt.py rerun <pkg>/private/rerun4/venv/bin/python <pkg>/private/rerun4/hybrid_aara_artifact/benchmark_suite",
               f"cd <pkg> && private/rerun4/venv/bin/python -B validate/compare_amendment3_rerun.py {run} {os.path.relpath(out, PKG)}"],
           "compared": [f"results/amendment-3/main/amendment3.json vs results/amendment-3/{run}/amendment3.json: {len(keys)} leaf fields "
                        f"(14 cells x 5 versions: counts, shares, differences, ratios, c*, every bootstrap interval and p value at 3 block lengths; Holm; block sensitivity; headline; table; G; H)",
                        "progress.jsonl step names"],
           "excluded_fields": sorted(EXCLUDED) + ["progress.jsonl seconds (timings)"],
           "tolerances": {"all compared fields": "exact equality (same seeds)"},
           "matched": not diffs, "differences": diffs[:50], "n_differences": len(diffs),
           "hashes": {os.path.relpath(p, PKG): sha(p) for p in (a_p, b_p)}}
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print("matched", rec["matched"], "fields", len(keys), "differences", len(diffs))


if __name__ == "__main__":
    main()
