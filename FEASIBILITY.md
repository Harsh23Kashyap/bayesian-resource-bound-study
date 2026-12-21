# Feasibility

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB), Darwin 25.6.0, 41 GB free disk at the start of the stage.

## Tools and versions
- uv 0.11.31 (Homebrew), CPython 3.12.13 managed by uv.
- numpy 2.1.3, pytest 8.3.4 (pinned in `environment/pyproject.toml`, locked in `environment/uv.lock`, sha256 40ee97b91e73eb8e566a3dd974ba5741b3bd8f4319d63e4b6d1fa330d33a9e71).
- No GPU, model or network access is needed by the runners.

## Install commands actually used
```
cd environment && uv lock
UV_PROJECT_ENVIRONMENT=<package>/private/venv uv sync --frozen --project environment
```
The virtual environment lives in `private/venv` so it is never copied into a public release.

## Inputs
- Released inference outputs: github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102, shallow clone in `private/src/hybrid_aara_artifact` (no licence file, so kept private). 153 files are read (config.json, inference_result.json and input_data.json for each of 51 cells); their combined digest from `hybrid_rescore.input_digest` is 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de. Both runners record it again.
- Licensed copy: Zenodo 10.5281/zenodo.10937074 (CC-BY-4.0) holds the same artifact inside hybrid_aara.tar.gz (2,871,391,530 bytes, md5 ebcbf487356888d22f1eb672ebac84a2). A download was started this stage and stopped after about 15 MB in roughly 3 minutes (well under 1 MB/s), which would take hours. Whether the GitHub files equal the Zenodo files is therefore unverified; see Unrun in PROTOCOL.md. A partial file of about 15 MB is left in `cache/datasets/zenodo-10937074-hybrid-aara/` (deletion was not permitted from this stage).
- Transcribed reported values: `src/reported_values.json` (Table 1, 51 cells; Table 9, 18 cells), sha256 36236b8785c6e16234eb335783089db5171aa9d786c7faf29f3d6d9ada7ca277.

## Preflight
- `pytest tests`: 11 of 11 passed (synthetic data only).
- Development baseline: 6 of 6 QuickSort Table 1 cells and 18 of 18 Table 9 cells within tolerance in 0.25 s (BASELINE_FIDELITY.md).
- Development power check (`scripts/dev_power.py`, QuickSort, 2000 block-bootstrap replicates per cell): 14.1 s. The full extension (28 cells, 10 seeds of 2000 replicates, 5 secondary analyses) is estimated at a few minutes of CPU.

## Not feasible here
- Fresh inference: needs the x86 Docker image (OCaml 4.06.1, RaML, PyStan, Volesti, Intel MKL). No Docker on this laptop. Consequence: no new MCMC seeds; seeds in this study are bootstrap seeds over the released draws.
