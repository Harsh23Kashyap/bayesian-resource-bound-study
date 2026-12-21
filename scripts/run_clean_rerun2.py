"""Second clean rerun (validator stage): one sealed runner from a fresh GitHub clone and a fresh no-cache venv.

Usage: python3 scripts/run_clean_rerun2.py <reproduction|extension> <run_name>
Inputs: private/rerun2/hybrid_aara_artifact (cloned from GitHub at the pinned commit) and
private/rerun2/venv (uv sync --frozen --no-cache). Bytecode caches are off (-B, empty pycache prefix).
Receipt: results/receipts/<runner>-<run_name>.json.gz.
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

runner, run_name = sys.argv[1], sys.argv[2]
root = os.path.join(PKG, "private", "rerun2", "hybrid_aara_artifact", "benchmark_suite")
py = os.path.join(PKG, "private", "rerun2", "venv", "bin", "python")
script = os.path.join(PKG, "scripts", f"run_{runner}.py")
prefix = os.path.join(PKG, "private", "rerun2", f"pycache-empty-{runner}")
os.makedirs(prefix, exist_ok=False)
rec = integrity.run_with_receipt([py, "-B", script, root, run_name],
                                 os.path.join(PKG, "results", "receipts", f"{runner}-{run_name}.json.gz"),
                                 cwd=PKG, timeout=7200,
                                 env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1",
                                      "PYTHONPYCACHEPREFIX": prefix, "PYTHONNOUSERSITE": "1"},
                                 inputs=[script])
print("returncode", rec["returncode"], "seconds", rec["seconds"])
print(rec["stdout"][-4000:])
print(rec["stderr"][-2000:])
sys.exit(0 if rec["returncode"] == 0 else 1)
