"""Run one sealed runner (reproduction or extension) once and keep a gzip receipt.

Usage: python3 scripts/run_sealed_with_receipt.py <reproduction|extension> <run_name>
Receipt: results/receipts/<runner>-<run_name>.json.gz (write-once).
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

runner, run_name = sys.argv[1], sys.argv[2]
root = os.path.join(PKG, "private", "src", "hybrid_aara_artifact", "benchmark_suite")
py = os.path.join(PKG, "private", "venv", "bin", "python")
script = os.path.join(PKG, "scripts", f"run_{runner}.py")
rec = integrity.run_with_receipt([py, script, root, run_name],
                                 os.path.join(PKG, "results", "receipts", f"{runner}-{run_name}.json.gz"),
                                 cwd=PKG, timeout=7200, env={"PATH": "/usr/bin:/bin"},
                                 inputs=[script])
print("returncode", rec["returncode"], "seconds", rec["seconds"])
print(rec["stdout"][-4000:])
print(rec["stderr"][-2000:])
sys.exit(0 if rec["returncode"] == 0 else 1)
