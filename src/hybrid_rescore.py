"""Re-scoring of released Hybrid AARA inference results.

Written for this study from the definitions in Pham, Saad and Hoffmann (PLDI 2024),
Section 7 and Appendix C. It reads the released inference_result.json and
input_data.json files and recomputes two things: the fraction of sound posterior
bounds (Table 1) and relative gaps at input sizes 10, 100 and 1000 (Tables 2 to 11).

Soundness follows the paper: a bound is sound when its leading coefficient reaches
the coefficient of the true worst-case bound. Coefficients are in the RaML
binomial basis, so the quadratic term is c * n * (n - 1) / 2.
"""
import json
import os

import numpy as np

BOTH_MODES = ["MapAppend", "Concat", "InsertionSort2", "QuickSort", "QuickSelect", "MedianOfMedians", "ZAlgorithm"]
DATA_DRIVEN_ONLY = ["BubbleSort", "Round", "EvenSplitOddTail"]
METHODS = ["opt", "bayeswc", "bayespc"]
MODES = ["data_driven", "hybrid"]
GAP_SIZES = [10, 100, 1000]

LIN = ["[]", "[::(*)]"]
QUAD = ["[]", "[::(*)]", "[::(*); ::(*)]"]
SEL_LIN = ["(*, [])", "(*, [::(*)])"]
SEL_QUAD = ["(*, [])", "(*, [::(*)])", "(*, [::(*); ::(*)])"]


def _lin(c, n):
    return c[0] + c[1] * n


def _quad(c, n):
    return c[0] + c[1] * n + c[2] / 2 * n * (n - 1)


def _round_truth(n):
    return 2.0 ** np.floor(np.log2(np.asarray(n, dtype=float) + 1)) - 1


# lead/thr: coefficient checked for soundness and its true value. pred and truth
# follow the paper's gap size path (MapAppend: two lists of length n; Concat: n inner lists, 5n elements).
SPECS = {
    "MapAppend": dict(keys=["([], [])", "([::(*)], [])", "([], [::(*)])"], lead=1, thr=1.0,
                      pred=lambda c, n: c[0] + c[1] * n + c[2] * n, truth=lambda n: n,
                      size=lambda x: len(x[0])),
    "Concat": dict(keys=["[]", "[::([])]", "[::([::(*)])]", "[::([]); ::([])]"], lead=2, thr=1.0,
                   pred=lambda c, n: c[0] + c[1] * n + c[2] * 5 * n + c[3] / 2 * n * (n - 1),
                   truth=lambda n: 5 * n, size=lambda x: len(x)),
    "InsertionSort2": dict(keys=LIN, lead=1, thr=1.0, pred=_lin, truth=lambda n: n, size=len),
    "QuickSort": dict(keys=QUAD, lead=2, thr=1.0, pred=_quad, truth=lambda n: n / 2 * (n - 1), size=len),
    "QuickSelect": dict(keys=SEL_QUAD, lead=2, thr=1.0, pred=_quad, truth=lambda n: n / 2 * (n - 1),
                        size=lambda x: len(x[1])),
    "MedianOfMedians": dict(keys=SEL_LIN, lead=1, thr=10.0, pred=_lin, truth=lambda n: 10 * n,
                            size=lambda x: len(x[1])),
    "ZAlgorithm": dict(keys=LIN, lead=1, thr=2.0, pred=_lin, truth=lambda n: 2 * n, size=len),
    "BubbleSort": dict(keys=QUAD, lead=2, thr=2.0, pred=_quad, truth=lambda n: n * (n - 1), size=len),
    "Round": dict(keys=LIN, lead=1, thr=1.0, pred=_lin, truth=_round_truth, size=len),
    # The EvenOddTail worst case needs a simulation of the program; gaps are not recomputed.
    "EvenSplitOddTail": dict(keys=LIN, lead=1, thr=2.0, pred=_lin, truth=None, size=len),
}


def cells():
    """All 51 Table 1 cells as (benchmark, mode, method)."""
    out = []
    for b in BOTH_MODES + DATA_DRIVEN_ONLY:
        for mode in MODES:
            if mode == "hybrid" and b in DATA_DRIVEN_ONLY:
                continue
            out += [(b, mode, m) for m in METHODS]
    return out


def cell_dir(root, bench, mode, method):
    return os.path.join(root, bench, "bin", mode, method)


def load_coeffs(root, bench, mode, method):
    """Array of shape (draws, coefficients), in the stored draw order."""
    with open(os.path.join(cell_dir(root, bench, mode, method), "inference_result.json")) as f:
        tc = json.load(f)["typing_context"]
    cols = [np.atleast_1d(np.asarray(tc[k], dtype=float)) for k in SPECS[bench]["keys"]]
    return np.stack(cols, axis=1)


def max_training_size(root, bench, mode="data_driven", method="bayeswc"):
    with open(os.path.join(cell_dir(root, bench, mode, method), "input_data.json")) as f:
        data = json.load(f)["input_data"]
    return max(SPECS[bench]["size"](x) for x in data)


def sound_mask(bench, coeffs):
    s = SPECS[bench]
    return coeffs[:, s["lead"]] >= s["thr"]


def sound_fraction(bench, coeffs):
    return float(np.mean(sound_mask(bench, coeffs)))


def relative_gap(bench, coeffs, n):
    s = SPECS[bench]
    t = s["truth"](n)
    return (s["pred"](coeffs.T, n) - t) / t


def gap_percentiles(bench, coeffs, sizes=GAP_SIZES):
    """5th, 50th and 95th percentiles of the relative gap (numpy linear interpolation)."""
    if SPECS[bench]["truth"] is None:
        return None
    return {n: [float(np.percentile(relative_gap(bench, coeffs, n), p)) for p in (5, 50, 95)] for n in sizes}


def input_digest(root):
    """sha256 over the 153 released cell files (inference_result, input_data, config), path-ordered."""
    import hashlib
    h = hashlib.sha256()
    count = 0
    for b, mode, method in sorted(cells()):
        for name in ("config.json", "inference_result.json", "input_data.json"):
            p = os.path.join(cell_dir(root, b, mode, method), name)
            with open(p, "rb") as f:
                h.update(f"{b}/{mode}/{method}/{name}".encode())
                h.update(hashlib.sha256(f.read()).digest())
            count += 1
    return count, h.hexdigest()
