"""Run the development-slice baseline once and keep a gzip receipt."""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

root = os.path.join(PKG, "private", "src", "hybrid_aara_artifact", "benchmark_suite")
py = os.path.join(PKG, "private", "venv", "bin", "python")
rec = integrity.run_with_receipt([py, os.path.join(PKG, "scripts", "" + os.environ.get("STEP", "baseline_dev") + ".py"), root,
                                  os.path.join(PKG, "results", os.environ.get("STEP_OUT", "baseline-dev"))],
                                 os.path.join(PKG, "results", "receipts", os.environ.get("STEP_OUT", "baseline-dev") + ".json.gz"), cwd=PKG,
                                 env={"PATH": "/usr/bin:/bin"})
print(rec["returncode"], rec["seconds"], rec["stdout"], rec["stderr"][-2000:])
