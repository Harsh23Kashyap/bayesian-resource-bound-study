"""Development-slice baseline: QuickSort cells of Table 1 and all of Table 9.

Usage: python scripts/baseline_dev.py <artifact_benchmark_suite_dir> <out_dir>
Refuses to write into an existing output directory.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import hybrid_rescore as hr  # noqa: E402


def printed_round(value, printed):
    decimals = len(str(printed).split(".")[1]) if "." in str(printed) else 0
    return round(value, decimals)


def main(root, out_dir):
    os.makedirs(out_dir, exist_ok=False)
    with open(os.path.join(HERE, "..", "src", "reported_values.json")) as f:
        rep = json.load(f)
    rows = []
    for r in rep["table1"]:
        if r["benchmark"] != "QuickSort":
            continue
        c = hr.load_coeffs(root, r["benchmark"], r["mode"], r["method"])
        ours = 100 * hr.sound_fraction(r["benchmark"], c)
        rows.append({"table": 1, **r, "draws": len(c), "ours": ours,
                     "match": printed_round(ours, r["percent_sound"]) == r["percent_sound"]})
    for r in rep["table9"]:
        c = hr.load_coeffs(root, r["benchmark"], r["mode"], r["method"])
        ours = hr.gap_percentiles(r["benchmark"], c, [r["size"]])[r["size"]]
        ok = all(abs(o - p) <= 0.005 + 1e-9 for o, p in zip(ours, r["p5_p50_p95"]))
        rows.append({"table": 9, **r, "draws": len(c), "ours": ours, "match": ok})
    summary = {"table1_cells": sum(r["table"] == 1 for r in rows),
               "table1_match": sum(r["table"] == 1 and r["match"] for r in rows),
               "table9_cells": sum(r["table"] == 9 for r in rows),
               "table9_match": sum(r["table"] == 9 and r["match"] for r in rows)}
    with open(os.path.join(out_dir, "baseline-dev.json"), "x") as f:
        json.dump({"summary": summary, "rows": rows}, f, indent=1)
    print(json.dumps(summary))
    return 0 if summary["table1_match"] == summary["table1_cells"] and summary["table9_match"] == summary["table9_cells"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
