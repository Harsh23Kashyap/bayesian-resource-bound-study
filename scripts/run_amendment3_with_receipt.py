"""Run the sealed AMENDMENT-3 runner once and keep a gzip receipt.

Usage: python3 scripts/run_amendment3_with_receipt.py <run_name> [<venv_python> <benchmark_suite>]
Defaults: private/venv and the main artifact clone. Receipt: results/receipts/amendment3-<run_name>.json.gz (write-once).
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

run_name = sys.argv[1]
py = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PKG, "private", "venv", "bin", "python")
root = sys.argv[3] if len(sys.argv) > 3 else os.path.join(PKG, "private", "src", "hybrid_aara_artifact", "benchmark_suite")
script = os.path.join(PKG, "scripts", "run_amendment3.py")
rec = integrity.run_with_receipt([py, "-B", script, root, run_name],
                                 os.path.join(PKG, "results", "receipts", f"amendment3-{run_name}.json.gz"),
                                 cwd=PKG, timeout=7200,
                                 env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"},
                                 inputs=[script, os.path.join(PKG, "src", "amend3.py"), os.path.join(PKG, "AMENDMENT-3.md")])
print("returncode", rec["returncode"], "seconds", rec["seconds"])
print(rec["stdout"][-4000:])
print(rec["stderr"][-3000:])
sys.exit(0 if rec["returncode"] == 0 else 1)
