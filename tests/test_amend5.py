"""Synthetic tests for src/amend5.py (no released data is read)."""
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import amend5 as a5  # noqa: E402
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
            for i, b in enumerate(a5.BENCHES) for mode in a5.MODES}


def brute(data, version):
    """Direct loop implementation of the AMENDMENT-5 rule-level losses."""
    cells = {}
    for (b, mode), x in data.items():
        key, rho, sound = a5.cell_arrays(b, x, version)
        o = np.argsort(key, kind="stable")
        rs, ss = rho[o], sound[o]
        k = int(np.sum(~ss))
        cells[(b, mode)] = (rs, k / len(rs), rs[k] if k < len(rs) else 1.0, rs[qrule.rank_at(0.5, len(rs))])
    out = {}
    for mode in a5.MODES:
        for b in a5.BENCHES:
            rs, u, m, med = cells[(b, mode)]
            q = max(cells[(t, mode)][1] for t in a5.BENCHES if t != b)
            s_q = rs[qrule.rank_at(q, len(rs))]
            kf = max(1.0 / cells[(t, mode)][3] for t in a5.BENCHES if t != b)
            out[(b, mode)] = (abs(math.log(s_q / m)), abs(math.log(kf * med / m)))
    dq = np.mean([out[(b, "hybrid")][0] - out[(b, "data_driven")][0] for b in a5.BENCHES])
    dk = np.mean([out[(b, "hybrid")][0] - out[(b, "data_driven")][1] for b in a5.BENCHES])
    return dq, dk


def test_point_matches_brute_force():
    data = synth_data()
    for v in a5.VERSIONS:
        s = a5.point(data, v)["summary"]
        dq, dk = brute(data, v)
        assert abs(s["delta_Q"] - dq) < 1e-12 and abs(s["delta_K"] - dk) < 1e-12


def test_sound_is_monotone_after_sorting():
    data = synth_data(seed=3)
    for (b, mode), x in data.items():
        for v in a5.VERSIONS:
            key, rho, sound = a5.cell_arrays(b, x, v)
            ss = sound[np.argsort(key, kind="stable")]
            first = int(np.argmax(ss)) if ss.any() else len(ss)
            assert not ss[:first].any() and ss[first:].all()


def test_no_sound_cell_uses_true_cost_reference():
    rs = np.array([[0.2, 0.5, 0.9]])
    u, m, med = a5.cell_summary(rs, np.array([3]))
    assert u[0] == 1.0 and m[0] == 1.0 and med[0] == 0.9  # rank ceil(0.5 * 3) = 2


def test_identity_resample_equals_point():
    data = synth_data(seed=5)
    bt = a5.boot(data, "n1000", 10 ** 6, 3, 1)
    s = a5.point(data, "n1000")["summary"]
    # one block covering all draws: every replicate is the stored sequence
    assert np.allclose(bt["inner_Q"], s["delta_Q"]) and np.allclose(bt["inner_K"], s["delta_K"])


def test_boot_is_deterministic():
    data = synth_data(seed=7)
    a = a5.boot(data, "n1000", 20, 50, 11)
    b = a5.boot(data, "n1000", 20, 50, 11)
    assert np.array_equal(a["full_Q"], b["full_Q"]) and np.array_equal(a["dK"], b["dK"])


def test_holm_and_pvalue():
    adj = a5.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == {"a": 0.03, "c": 0.06, "b": 0.06}
    assert a5.pvalue(np.ones(9)) == 0.2
