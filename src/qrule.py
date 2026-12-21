"""An 'act on the q-th posterior quantile' rule for posterior samples of cost bounds.

Draws in a cell are ordered by their leading coefficient. The bound reported at
quantile q is the draw at 0-based rank ceil(q * M) (capped at M - 1), so q = 0 is
the smallest draw and q = 1 the largest. A cell's critical quantile u is its
fraction of unsound draws: the draw at rank ceil(u * M) = k is the first sound one,
so every q >= u reports a sound bound, and u is undefined (no sound draw) when
k = M.

Leave-one-benchmark-out rule: for one mode and one method, q is the largest
critical quantile among the training benchmarks (the split-conformal choice at
level 1, so that every training cell would have been sound). If any training cell
has no sound draw the rule falls back and reports nothing.
"""
import math

import numpy as np

FALLBACK = "fallback"


def sort_by_lead(coeffs, lead):
    return coeffs[np.argsort(coeffs[:, lead], kind="stable")]


def rank_at(q, m):
    return min(m - 1, int(math.ceil(q * m - 1e-12)))


def critical_quantile(sound):
    """Fraction of unsound draws, or None when no draw is sound."""
    k = int(np.sum(~sound))
    return None if k == len(sound) else k / len(sound)


def choose_q(train_u, level_rank=0):
    """Largest training critical quantile (level_rank=0) or the next one (1).

    Returns FALLBACK if the chosen rank points at a training cell with no sound draw."""
    vals = sorted(((math.inf if u is None else u) for u in train_u), reverse=True)
    q = vals[level_rank]
    return FALLBACK if math.isinf(q) else q


def block_resample(n, block, rng):
    """Indices for a non-overlapping block bootstrap of a length-n draw sequence.

    Blocks keep stored draw order; the last block may be short. The result has
    length n after trimming."""
    starts = np.arange(0, n, block)
    picks = rng.choice(starts, size=len(starts), replace=True)
    idx = np.concatenate([np.arange(s, min(s + block, n)) for s in picks])
    return idx[:n] if len(idx) >= n else np.concatenate([idx, idx[: n - len(idx)]])


def first_unsound_size(pred, truth, coeffs_row, n_max=10 ** 6):
    """Smallest integer n in 1..n_max with pred < truth, or None."""
    n = np.arange(1, n_max + 1, dtype=float)
    p = pred(coeffs_row, n)
    t = truth(n)
    bad = np.nonzero(p < t - 1e-9 * np.maximum(1.0, np.abs(t)))[0]
    return None if len(bad) == 0 else int(n[bad[0]])
