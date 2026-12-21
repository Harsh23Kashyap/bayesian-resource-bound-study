# Environment

Re-scoring of released Hybrid AARA posteriors needs only Python 3.12 and numpy.

## Fresh machine
1. Install uv (https://docs.astral.sh/uv/).
2. From the package root:
   ```
   UV_PROJECT_ENVIRONMENT=$PWD/private/venv uv sync --frozen --project environment
   ```
3. Get the released outputs. Either clone the artifact repository at the pinned commit
   ```
   git clone https://github.com/LongPham7/hybrid_aara_artifact private/src/hybrid_aara_artifact
   git -C private/src/hybrid_aara_artifact checkout 202025425d37db2bcb84af010278cbfaa1158102
   ```
   or extract `benchmark_suite/` from the CC-BY-4.0 Zenodo image 10.5281/zenodo.10937074 (hybrid_aara.tar.gz, 2.87 GB) with tar.
4. Check the inputs: `private/venv/bin/python -c "import sys; sys.path.insert(0, 'src'); import hybrid_rescore as h; print(h.input_digest('private/src/hybrid_aara_artifact/benchmark_suite'))"` should print `(153, '889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de')`.
5. Tests: `private/venv/bin/python -m pytest -q tests`.

## Files
- `pyproject.toml`: pins numpy 2.1.3 and pytest 8.3.4 for CPython 3.12.
- `uv.lock`: the resolved lock.
