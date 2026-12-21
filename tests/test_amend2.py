"""Synthetic tests for src/amend2.py (no released data is read except the paper text for table parsing)."""
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import amend2 as a2  # noqa: E402
import extension as ex  # noqa: E402
import hybrid_rescore as hr  # noqa: E402


def synthetic(seed=0, m_wc=400, m_pc=120):
    rng = np.random.default_rng(seed)
    data = {}
    for i, b in enumerate(hr.BOTH_MODES):
        spec = hr.SPECS[b]
        k = len(spec["keys"])
        for mode in hr.MODES:
            for method, m in (("bayeswc", m_wc), ("bayespc", m_pc)):
                x = np.abs(rng.normal(0.5, 0.3, size=(m, k)))
                frac = 0.1 + 0.05 * i + (0.3 if mode == "data_driven" else 0.0)
                x[:, spec["lead"]] = spec["thr"] * (1 + rng.normal(0.4 - frac, 0.3, size=m))
                data[(b, mode, method)] = x
    return data


def test_identity_matches_lobo_and_bounds_unsound_count():
    data = synthetic()
    for mode, method in ex.ARMS:
        for rank in (0, 1):
            chk = a2.identity_check(data, mode, method, rank)
            res = ex.lobo(data, mode, method, level_rank=rank)
            assert all(chk[b]["predicted"] == res[b]["outcome"] for b in hr.BOTH_MODES)
            assert sum(chk[b]["predicted"] == "unsound" for b in hr.BOTH_MODES) <= rank + 1


def test_cell_stats_monotone_in_cost_and_bounded_by_sound_fraction():
    data = synthetic()
    for key, x in data.items():
        s = a2.cell_stats(key[0], x)
        f = [s["F"][str(c)] for c in a2.COST_MULTIPLES]
        assert all(f[i] <= f[i + 1] + 1e-12 for i in range(len(f) - 1))
        assert f[-1] <= s["sound_fraction"] + 1e-12
        c = a2.curve(key[0], x)
        assert all(c[i] <= c[i + 1] + 1e-12 for i in range(len(c) - 1))


def test_ess_white_noise_and_ar1():
    rng = np.random.default_rng(3)
    z = rng.normal(size=4000)
    assert 3000 < a2.ess(z) < 5500
    x = np.zeros(4000)
    for t in range(1, 4000):
        x[t] = 0.9 * x[t - 1] + z[t]
    assert a2.ess(x) < 600
    assert a2.ess(np.ones(10)) is None


def test_bootstraps_run_with_fixed_denominators():
    data = synthetic()
    pb = a2.per_benchmark_boot(data, "QuickSort", "bayeswc", 50, 30, 1)
    assert pb["replicates"] == 30 and pb["diff"]["sound_fraction"] is not None
    recs = {mode: ex.lobo(data, mode, "bayeswc") for mode in hr.MODES}
    qs = {(b, mode): (recs[mode][b]["q"] if recs[mode][b]["q"] is not None else 1.0) for b in hr.BOTH_MODES for mode in hr.MODES}
    fq = a2.fixed_q_boot(data, "bayeswc", qs, hr.BOTH_MODES[:5], 50, 30, 2)
    assert fq["replicates"] == 30 and len(fq["all7"]["interval95_full"]) == 2 and len(fq["subset"]["benchmarks"]) == 5
    rb = a2.refit_boot(data, "bayeswc", 50, 30, 3, hr.BOTH_MODES[:5])
    for mode in hr.MODES:
        for b in hr.BOTH_MODES:
            assert sum(rb["outcome_counts_per_benchmark"][mode][b].values()) == 30
    sq = a2.same_q_boot(data, "bayespc", a2.SAME_Q, 25, 30, 4, {0.5: [], 0.9: hr.BOTH_MODES[:3], 0.95: hr.BOTH_MODES})
    assert sq["0.9"]["replicates"] == 30 and "both_sound_subset" in sq["0.9"] and "both_sound_subset" not in sq["0.5"]
    pt = a2.same_q_point(data, "bayeswc", 0.9)
    for b in hr.BOTH_MODES:
        r, snd = a2.sorted_cell(b, data[(b, "hybrid", "bayeswc")])
        assert abs(pt[b]["log_ratio_hybrid"] - r[a2.qrule.rank_at(0.9, len(r))]) < 1e-12
    assert a2.cost_order_u(data, "hybrid", "bayeswc")


def test_parse_tables_on_paper_text():
    path = os.path.join(PKG, "private", "paper", "paper.txt")
    if not os.path.exists(path):
        return
    with open(path) as f:
        t = a2.parse_tables(f.read())
    assert sorted(t) == list(range(2, 12))
    for tab in t.values():
        assert len(tab["rows"]) == 9
        assert all(len(v) == 6 for _, _, v in tab["rows"])
        assert [n for _, n, _ in tab["rows"]] == [10] * 3 + [100] * 3 + [1000] * 3


def test_audit_flags_duplicate_tables():
    data = synthetic()
    rows = []
    for n in (10, 100, 1000):
        for method in ("opt", "bayeswc", "bayespc"):
            rows.append([method, n, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]])
    printed = {7: {"benchmark": "MedianOfMedians", "rows": rows}, 8: {"benchmark": "QuickSelect", "rows": rows}}
    data_all = dict(data)
    for b in hr.BOTH_MODES:
        for mode in hr.MODES:
            data_all[(b, mode, "opt")] = data[(b, mode, "bayeswc")][:1]
    rep = a2.audit_tables(data_all, printed)
    assert rep["identical_number_pairs"][0]["identical_numbers"] == 54
