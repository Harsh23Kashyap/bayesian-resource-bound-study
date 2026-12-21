"""Synthetic tests for src/amend7.py (no released data is read)."""
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import amend7 as a7  # noqa: E402


def test_layout_end_full_cell_is_interleaved_and_reversed():
    chain, it = a7.layout(1600, "end")
    # stored 0 is Stan index 1599: chain 3, iteration 399; stored 1599 is Stan index 0.
    assert (chain[0], it[0]) == (3, 399)
    assert (chain[1599], it[1599]) == (0, 0)
    assert list(chain[:8]) == [3, 2, 1, 0, 3, 2, 1, 0]
    for c in range(4):
        assert np.sum(chain == c) == 400
        assert sorted(it[chain == c]) == list(range(400))


def test_layout_three():
    chain, it = a7.layout(1200, "three")
    assert set(chain.tolist()) == {0, 1, 2}
    assert all(np.sum(chain == c) == 400 for c in range(3))
    assert list(chain[:6]) == [2, 1, 0, 2, 1, 0]


def test_quarters_contiguous():
    q = a7.quarters(1562)
    assert q[0] == 0 and q[-1] == 3
    assert np.all(np.diff(q) >= 0)
    assert sum(np.bincount(q)) == 1562


def test_rhat_iid_near_one_and_shifted_chains_large():
    rng = np.random.default_rng(1)
    x = rng.normal(size=1600)
    chain, it = a7.layout(1600)
    pos = a7.chain_positions(chain, it)
    groups = [pos[c] for c in sorted(pos)]
    assert a7.rhat_rank(x, groups) < 1.02
    y = x.copy()
    y[pos[0]] += 3.0
    assert a7.rhat_rank(y, groups) > 1.1


def test_ess_iid_and_ar1():
    rng = np.random.default_rng(2)
    iid = rng.normal(size=(8, 200))
    e = a7.ess_multi(iid)
    assert 1200 < e < 2200
    ar = np.zeros((8, 200))
    for c in range(8):
        for t in range(1, 200):
            ar[c, t] = 0.9 * ar[c, t - 1] + rng.normal()
    assert a7.ess_multi(ar) < 400
    assert a7.ess_multi(np.ones((8, 200))) is None


def test_interleaved_autocorrelation_shows_at_lag_4():
    rng = np.random.default_rng(3)
    chains = np.zeros((4, 400))
    for c in range(4):
        for t in range(1, 400):
            chains[c, t] = 0.7 * chains[c, t - 1] + rng.normal()
    stan = chains.T.reshape(-1)  # chain fastest, as PyStan 3 flattens
    stored = stan[::-1]
    ac = a7.acf(stored, 6)
    assert ac[3] == max(ac)


def test_chain_block_indices_keep_chain_membership():
    rng = np.random.default_rng(4)
    chain, it = a7.layout(1562)
    pos = a7.chain_positions(chain, it)
    idx = a7.chain_block_indices(pos, 12, rng)
    assert len(idx) == 1562
    for c in pos:
        assert np.sum(chain[idx] == c) == len(pos[c])


def test_wilson_and_survival():
    lo, hi = a7.wilson(0.5, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60
    assert a7.side([-1.0, -0.5]) == "below"
    assert a7.side([-1.0, 0.5]) == "contains 0"
    assert a7.survive_contrast([-2.0, -1.0], [-3.0, -0.5])["survives"]
    assert not a7.survive_contrast([-2.0, 0.1], [-3.0, -0.5])["survives"]
    old = {"interval95": [5.0, 7.0], "end_infinite": [False, False]}
    new = {"interval95": [4.0, None], "end_infinite": [False, True]}
    assert not a7.survive_cstar(new, old)["survives"]
