"""Synthetic tests for src/amend6.py (no released data is read)."""
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import amend5 as a5  # noqa: E402
import amend6 as a6  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
import qrule  # noqa: E402


def synth(bench, m, shift, seed):
    rng = np.random.default_rng(seed)
    spec = hr.SPECS[bench]
    x = np.abs(rng.normal(0.01, 0.005, size=(m, len(spec["keys"]))))
    x[:, spec["lead"]] = spec["thr"] * np.exp(rng.normal(shift, 0.8, size=m))
    return x


def synth_data(m=120, seed=0):
    return {(b, mode): synth(b, m, 0.8 if mode == "hybrid" else -0.2, seed + 10 * i + (mode == "hybrid"))
            for i, b in enumerate(a6.BENCHES) for mode in a6.MODES}


def brute(data, version, S):
    """Loop implementation of AMENDMENT-6 losses for evaluation set S (m = smallest sound rho, nan if none)."""
    cells = {}
    for (b, mode), x in data.items():
        key, rho, sound = a5.cell_arrays(b, x, version)
        o = np.argsort(key, kind="stable")
        rs = rho[o]
        k = int(np.sum(~sound))
        m = float(rho[sound].min()) if sound.any() else float("nan")
        cells[(b, mode)] = (rs, k / len(rs), m, rs[qrule.rank_at(0.5, len(rs))])
    L = {}
    for mode in a6.MODES:
        for h in S:
            rs, u, m, med = cells[(h, mode)]
            q = max(cells[(t, mode)][1] for t in S if t != h)
            s_q = rs[qrule.rank_at(q, len(rs))]
            kf = max(1.0 / cells[(t, mode)][3] for t in S if t != h)
            L[(h, mode)] = (abs(math.log(s_q / m)), abs(math.log(kf * med / m)))
    dq = np.mean([L[(h, "hybrid")][0] - L[(h, "data_driven")][0] for h in S])
    dkk = np.mean([L[(h, "hybrid")][1] - L[(h, "data_driven")][1] for h in S])
    return dq, dkk


def test_point_matches_brute_force_all_and_drop_one():
    data = synth_data()
    for v in a6.VERSIONS:
        pt = a6.point(data, v)["folds"]
        for name, S in a6.configs():
            dq, dkk = brute(data, v, S)
            assert abs(pt[name]["delta"]["Q"] - dq) < 1e-12
            assert abs(pt[name]["delta"]["KK"] - dkk) < 1e-12


def test_n1000_matches_amendment5_point():
    data = synth_data(seed=2)
    s5 = a5.point(data, "n1000")["summary"]
    p6 = a6.point(data, "n1000")["folds"]["all"]
    assert abs(p6["delta"]["Q"] - s5["delta_Q"]) < 1e-12 and abs(p6["delta"]["K"] - s5["delta_K"]) < 1e-12


def test_drop_one_uses_five_training_benchmarks():
    data = synth_data(seed=4)
    pt = a6.point(data, "n1000")["folds"]
    d = a6.BENCHES[0]
    S = [b for b in a6.BENCHES if b != d]
    for h in S:
        us = [pt["all"]["per_benchmark"][t]["hybrid"]["m"] for t in S]  # touch records exist
        assert all(x is not None for x in us)
        cells = a6.point(data, "n1000")["cells"]
        q = max(cells[f"{t}/hybrid"]["u"] for t in S if t != h)
        assert abs(pt[f"drop:{d}"]["per_benchmark"][h]["hybrid"]["q"] - q) < 1e-15


def test_no_sound_cell_is_undefined_not_one():
    rho = np.array([0.2, 0.5, 0.9])
    c = a6.cell_batch(rho, rho, rho >= 1.0, np.arange(3)[None, :])
    assert c["u"][0] == 1.0 and np.isnan(c["m"][0])
    v = a6.interval(np.array([1.0, np.nan, 3.0]))
    assert v["defined"] == 2 and v["undefined"] == 1


def test_lead_m_is_min_rho_among_sound():
    key = np.array([3.0, 1.0, 2.0, 4.0])
    rho = np.array([5.0, 0.5, 2.0, 1.5])
    sound = np.array([True, False, True, True])
    c = a6.cell_batch(key, rho, sound, np.arange(4)[None, :])
    assert c["m"][0] == 1.5  # rank-k draw by key would be rho 2.0


def test_identity_resample_equals_point_and_deterministic():
    data = synth_data(m=60, seed=5)
    bt = a6.boot(data, "n1000", 10 ** 6, 3, 1)
    pt = a6.point(data, "n1000")["folds"]
    for name, _ in a6.configs():
        assert np.allclose(bt[name]["inner_Q"], pt[name]["delta"]["Q"])
    a = a6.boot(data, "n1000", 10, 20, 9)
    b = a6.boot(data, "n1000", 10, 20, 9)
    assert np.array_equal(a["drop:Concat"]["full_K"], b["drop:Concat"]["full_K"], equal_nan=True)


def test_small_sample_statistics():
    assert abs(a6.betainc(2.0, 3.0, 0.5) - 0.6875) < 1e-12
    assert abs(a6.t_quantile(0.05, 6) - 2.446911851) < 1e-8
    t = a6.t_test([1.0, 2.0, 3.0, 4.0, 5.0])
    assert abs(t["t"] - 4.242640687) < 1e-8 and abs(t["p_two_sided"] - 0.013236) < 1e-5
    assert a6.wilcoxon_exact([-1, -2, -3, -4, -5, -6, -7])["p_two_sided_exact"] == 2 / 128
    assert a6.sign_test([-1, -1, -1, -1, -1, 1, 1])["p_two_sided_exact"] == 2 * 29 / 128
