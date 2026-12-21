"""Compare a clean rerun with the main run leaf by leaf (PROTOCOL.md Rerun tolerance: exact equality).

Usage: python validate/compare_rerun.py <run_name> <out.json>
Timings (the top-level "seconds" field) are excluded.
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
    compared, diffs, hashes = [], [], {}
    for kind in ("reproduction", "extension"):
        a = os.path.join("results", kind, "main", f"{kind}.json")
        b = os.path.join("results", kind, run, f"{kind}.json")
        with open(os.path.join(PKG, a)) as f:
            la = dict(leaves(json.load(f)))
        with open(os.path.join(PKG, b)) as f:
            lb = dict(leaves(json.load(f)))
        keys = (set(la) | set(lb)) - EXCLUDED
        for k in sorted(keys):
            if la.get(k, "<missing>") != lb.get(k, "<missing>"):
                diffs.append({"file": kind, "field": k, "main": la.get(k, "<missing>"), run: lb.get(k, "<missing>")})
        compared.append(f"{a} vs {b}: {len(keys)} leaf fields")
        hashes[a], hashes[b] = sha(os.path.join(PKG, a)), sha(os.path.join(PKG, b))
    rec = {
        "label": "clean rerun",
        "environment": ("fresh clone from github.com/LongPham7/hybrid_aara_artifact at commit "
                        "202025425d37db2bcb84af010278cbfaa1158102 (private/rerun2/hybrid_aara_artifact); fresh venv from "
                        "environment/uv.lock with uv sync --frozen --no-cache (private/rerun2/venv, CPython 3.12.13, numpy 2.1.3); "
                        "python -B, PYTHONDONTWRITEBYTECODE=1, empty PYTHONPYCACHEPREFIX, PYTHONNOUSERSITE=1, PATH=/usr/bin:/bin"),
        "commands": [
            "cd ../../toolkit && python3 -m prt heavy -- python3 "
            "./scripts/run_clean_rerun2.py reproduction " + run,
            "cd ../../toolkit && python3 -m prt heavy -- python3 "
            "./scripts/run_clean_rerun2.py extension " + run,
        ],
        "compared": compared,
        "excluded_fields": sorted(EXCLUDED),
        "tolerances": {"all compared fields": "exact equality"},
        "matched": not diffs,
        "differences": diffs[:200],
        "hashes": hashes,
    }
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print("matched", rec["matched"], "differences", len(diffs))
    print("\n".join(compared))


if __name__ == "__main__":
    main()
