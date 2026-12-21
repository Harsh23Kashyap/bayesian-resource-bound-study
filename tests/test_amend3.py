"""Synthetic tests for src/amend3.py (no released data is read)."""
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import amend3 as a3  # noqa: E402
import hybrid_rescore as hr  # noqa: E402


def synth(bench, m, shift, seed):
    rng = np.random.default_rng(seed)
    spec = hr.SPECS[bench]
    x = np.abs(rng.normal(0.5, 0.3, size=(m, len(spec["keys"]))))
    x[:, spec["lead"]] = spec["thr"] * np.exp(rng.normal(shift, 0.8, size=m))
    return x


def brute_cstar(sh, rh, sd, rd):
    grid = np.unique(np.concatenate([[1.0], rh[sh & (rh > 1)], rd[sd & (rd > 1)]]))
    fh = np.array([np.mean(sh & (rh <= c)) for c in grid])
    fd = np.array([np.mean(sd & (rd <= c)) for c in grid])
    ok = fh - fd >= -1e-12
    for i in range(len(grid)):
        if ok[i:].all():
            return float(grid[i])
    return math.inf


def test_cstar_matches_brute_force_and_weights():
    for seed in range(6):
        sh = np.random.default_rng(seed).random(300) < 0.7
        sd = np.random.default_rng(seed + 50).random(250) < 0.5
        rh = np.exp(np.random.default_rng(seed + 1).normal(1.0, 1.0, 300))
        rd = np.exp(np.random.default_rng(seed + 2).normal(0.3, 1.0, 250))
        cr = a3.Crossover(sh, rh, sd, rd)
        assert cr.cstar() == brute_cstar(sh, rh, sd, rd)
        idx_h = np.random.default_rng(seed + 3).integers(0, 300, 300)
        idx_d = np.random.default_rng(seed + 4).integers(0, 250, 250)
        wh = np.bincount(idx_h, minlength=300).astype(float)
        wd = np.bincount(idx_d, minlength=250).astype(float)
        assert cr.cstar(wh, wd) == brute_cstar(sh[idx_h], rh[idx_h], sd[idx_d], rd[idx_d])
        batch = cr.cstar_batch(np.stack([wh, np.ones(300), np.zeros(300)]), np.stack([wd, np.ones(250), np.ones(250)]))
        assert list(batch) == [cr.cstar(wh, wd), cr.cstar(), cr.cstar(np.zeros(300), np.ones(250))]


def test_cstar_edge_cases():
    r = np.array([2.0, 3.0, 5.0])
    assert a3.Crossover(np.ones(3, bool), r, np.zeros(3, bool), r).cstar() == 1.0
    assert math.isinf(a3.Crossover(np.zeros(3, bool), r, np.ones(3, bool), r).cstar())
    # hybrid behind below 5, level from 5 on
    sh, rh = np.array([True, True, True]), np.array([5.0, 6.0, 7.0])
    sd, rd = np.array([True, False, False]), np.array([1.5, 1.0, 1.0])
    assert a3.Crossover(sh, rh, sd, rd).cstar() == 5.0


def test_versions_and_shares_are_consistent():
    for b in hr.BOTH_MODES:
        x = synth(b, 200, 0.2, 7)
        v = a3.draw_versions(b, x)
        for name, (s, rho) in v.items():
            w = a3.indicators(s, rho).mean(axis=0)
            assert all(w[i] <= w[i + 1] + 1e-15 for i in range(1, len(w) - 1))
            assert all(w[i] <= w[0] + 1e-15 for i in range(1, len(w)))
        assert np.all(v["uniform_le_1000"][0] <= v["n1000"][0])
        assert np.all(v["uniform_le_1000"][0] <= v["n10"][0])
        t = hr.SPECS[b]["truth"](1000.0)
        b1000 = hr.SPECS[b]["pred"](x.T, 1000.0)
        assert np.allclose(v["n1000"][1], b1000 / t)


def test_boot_reproducible_and_point_inside():
    b = "QuickSort"
    xh, xd = synth(b, 400, 0.5, 1), synth(b, 400, -0.5, 2)
    point, vh, vd = a3.cell_point(b, xh, xd)
    r1 = a3.cell_boot(vh, vd, 50, 300, 11)
    r2 = a3.cell_boot(vh, vd, 50, 300, 11)
    assert r1 == r2
    assert point["asymptotic"]["hybrid"]["S"] > point["asymptotic"]["data_driven"]["S"]
    lo, hi = r1["asymptotic"]["diff"]["S"]
    assert lo <= point["asymptotic"]["diff"]["S"] <= hi


def test_pvalue_and_holm():
    assert a3.pvalue(np.zeros(99)) == 1.0
    assert a3.pvalue(np.ones(99)) == 2 / 100
    adj = a3.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj["a"] == 0.03 and adj["c"] == 0.06 and adj["b"] == 0.06


def test_printed_rule_order_statistic():
    printed, sealed = {}, {}
    pct = {"MapAppend": 100, "Concat": 90, "InsertionSort2": 80, "QuickSort": 70, "QuickSelect": 60,
           "MedianOfMedians": 95, "ZAlgorithm": 85}
    for b, p in pct.items():
        printed[(b, "hybrid", "bayeswc")] = p
    for b in pct:
        sealed[b] = {"q": None, "outcome": "x"}
    r = a3.printed_rule(printed, sealed, "hybrid", "bayeswc", 0)
    assert [b for b in r if r[b]["outcome_printed"] == "unsound"] == ["QuickSelect"]
    assert abs(r["QuickSelect"]["q_printed"] - 0.3) < 1e-12
    assert abs(r["MapAppend"]["q_printed"] - 0.4) < 1e-12
