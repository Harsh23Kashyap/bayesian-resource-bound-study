"""Sealed runner: Table 1 (51 cells) and Table 9 (18 cells) from the released outputs.

Usage: python scripts/run_reproduction.py <artifact_benchmark_suite_dir> <run_name>
Writes results/reproduction/<run_name>/reproduction.json; refuses to start if the
seal is broken or the run directory exists. Also records gap percentiles for every
benchmark with a closed-form worst case, for comparison with Tables 2 to 11.
"""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
import hybrid_rescore as hr  # noqa: E402
from prt import integrity  # noqa: E402


def printed_round(value, printed):
    decimals = len(str(printed).split(".")[1]) if "." in str(printed) else 0
    return round(value, decimals)


def main(root, run_name):
    problems = integrity.check_seal(PKG)
    if problems:
        sys.exit(f"seal check failed: {problems}")
    out = os.path.join(PKG, "results", "reproduction", run_name)
    os.makedirs(out, exist_ok=False)
    with open(os.path.join(PKG, "src", "reported_values.json")) as f:
        rep = json.load(f)
    t1 = []
    for r in rep["table1"]:
        c = hr.load_coeffs(root, r["benchmark"], r["mode"], r["method"])
        ours = 100 * hr.sound_fraction(r["benchmark"], c)
        t1.append({**r, "draws": len(c), "ours": ours, "match": printed_round(ours, r["percent_sound"]) == r["percent_sound"]})
    t9 = []
    for r in rep["table9"]:
        c = hr.load_coeffs(root, r["benchmark"], r["mode"], r["method"])
        ours = hr.gap_percentiles(r["benchmark"], c, [r["size"]])[r["size"]]
        t9.append({**r, "ours": ours, "match": all(abs(o - p) <= 0.005 + 1e-9 for o, p in zip(ours, r["p5_p50_p95"]))})
    gaps = {f"{b}/{m}/{k}": hr.gap_percentiles(b, hr.load_coeffs(root, b, m, k)) for b, m, k in hr.cells()}
    n_files, digest = hr.input_digest(root)
    rec = {"input_files": n_files, "input_sha256": digest, "table1": t1, "table9": t9, "gap_percentiles_all": gaps,
           "summary": {"table1": f"{sum(r['match'] for r in t1)} of {len(t1)}",
                       "table9": f"{sum(r['match'] for r in t9)} of {len(t9)}"}}
    with integrity.open_new(os.path.join(out, "reproduction.json")) as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec["summary"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
