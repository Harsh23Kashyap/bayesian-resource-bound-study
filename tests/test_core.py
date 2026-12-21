"""Unit tests on synthetic draws only; no released outputs are read."""
import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
import extension as ex  # noqa: E402
import hybrid_rescore as hr  # noqa: E402
import qrule  # noqa: E402


def quick(lead_values, c1=0.0):
    lead_values = np.asarray(lead_values, dtype=float)
    return np.stack([np.zeros_like(lead_values), np.full_like(lead_values, c1), lead_values], axis=1)


def test_quicksort_basis_and_gap():
    c = quick([1.0])
    assert hr.relative_gap("QuickSort", c, 1000)[0] == pytest.approx(0.0)
    assert hr.relative_gap("QuickSort", quick([2.0]), 10)[0] == pytest.approx(1.0)


def test_concat_and_mapappend_paths():
    concat = np.array([[0.0, 0.0, 1.0, 0.0]])
    assert hr.relative_gap("Concat", concat, 100)[0] == pytest.approx(0.0)
    mapappend = np.array([[0.0, 1.0, 1.0]])
    assert hr.relative_gap("MapAppend", mapappend, 10)[0] == pytest.approx(1.0)


def test_round_truth():
    assert hr.SPECS["Round"]["truth"](6) == 3
    assert hr.SPECS["Round"]["truth"](7) == 7


def test_sound_fraction_threshold_inclusive():
    assert hr.sound_fraction("QuickSort", quick([0.5, 1.0, 1.5, 0.99])) == pytest.approx(0.5)
    assert hr.sound_fraction("MedianOfMedians", np.array([[0.0, 10.0], [0.0, 9.9]])) == pytest.approx(0.5)


def test_rank_and_critical_quantile():
    assert qrule.rank_at(0.0, 10) == 0
    assert qrule.rank_at(1.0, 10) == 9
    assert qrule.rank_at(0.3, 10) == 3
    sound = np.array([False, False, False, True, True, True, True, True, True, True])
    u = qrule.critical_quantile(sound)
    assert u == pytest.approx(0.3)
    assert sound[qrule.rank_at(u, 10)]
    assert not sound[qrule.rank_at(u - 0.1, 10)]
    assert qrule.critical_quantile(np.zeros(5, dtype=bool)) is None


def test_choose_q_and_fallback():
    assert qrule.choose_q([0.1, 0.3, 0.2]) == pytest.approx(0.3)
    assert qrule.choose_q([0.1, 0.3, 0.2], level_rank=1) == pytest.approx(0.2)
    assert qrule.choose_q([0.1, None, 0.2]) == qrule.FALLBACK
    assert qrule.choose_q([0.1, None, 0.2], level_rank=1) == pytest.approx(0.2)


def test_block_resample_keeps_length_and_blocks():
    rng = np.random.default_rng(0)
    idx = qrule.block_resample(103, 10, rng)
    assert len(idx) == 103
    assert idx.min() >= 0 and idx.max() < 103
    assert np.all(np.diff(idx[:10]) == 1)


def test_first_unsound_size():
    s = hr.SPECS["QuickSort"]
    row = np.array([100.0, 0.0, 0.5])
    n = qrule.first_unsound_size(s["pred"], s["truth"], row)
    assert s["pred"](row, n) < s["truth"](n)
    assert s["pred"](row, n - 1) >= s["truth"](n - 1)
    assert qrule.first_unsound_size(s["pred"], s["truth"], np.array([0.0, 0.0, 1.0])) is None


def test_lobo_on_synthetic_cells():
    rng = np.random.default_rng(1)
    data = {}
    unsound_share = {"QuickSort": 0.2, "QuickSelect": 0.4, "MedianOfMedians": 0.1}
    for b, share in unsound_share.items():
        lead = hr.SPECS[b]["lead"]
        thr = hr.SPECS[b]["thr"]
        width = len(hr.SPECS[b]["keys"])
        m = 100
        c = np.zeros((m, width))
        k = int(share * m)
        c[:, lead] = np.concatenate([rng.uniform(0, thr * 0.9, k), rng.uniform(thr, thr * 3, m - k)])
        data[(b, "hybrid", "bayeswc")] = c
    res = ex.lobo(data, "hybrid", "bayeswc", held_out_set=list(unsound_share))
    assert res["QuickSort"]["q"] == pytest.approx(0.4)
    assert res["QuickSelect"]["q"] == pytest.approx(0.2)
    assert res["QuickSelect"]["outcome"] == "unsound"
    assert res["QuickSort"]["outcome"] == "sound"
    data[("QuickSelect", "hybrid", "bayeswc")][:, 2] = 0.1
    res = ex.lobo(data, "hybrid", "bayeswc", held_out_set=list(unsound_share))
    assert res["QuickSort"]["outcome"] == "fallback"
    assert res["QuickSelect"]["outcome"] == "unsound"


def test_paired_differences_skip_fallback():
    h = {"A": {"log_ratio": 2.0}, "B": {"log_ratio": None}, "C": {"log_ratio": 1.0}}
    d = {"A": {"log_ratio": 1.5}, "B": {"log_ratio": 0.0}, "C": {"log_ratio": None}}
    assert ex.paired_differences(h, d) == {"A": pytest.approx(0.5)}


def test_runners_refuse_existing_output(tmp_path):
    sys.path.insert(0, "../../toolkit")
    from prt import integrity
    p = tmp_path / "x.json"
    with integrity.open_new(str(p)) as f:
        f.write("{}")
    with pytest.raises(FileExistsError):
        integrity.open_new(str(p))
