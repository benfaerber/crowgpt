import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_sets as vs  # isort: skip

import json
from collections import Counter

import numpy as np


def test_nested_and_independent():
    y = np.repeat(np.arange(8), [16, 7, 10, 15, 6, 8, 5, 7])
    ids, focal = vs.roster(y)
    assert focal.tolist() == [0, 3]
    rng = np.random.default_rng(122)
    for free in [True, False]:
        sample = vs.draw(rng, ids, 3, n=20, independent=free)
        assert sample.shape == (3, 20, 15)
        for solo, trio, crowd in sample.transpose(1, 0, 2):
            assert all(len(np.unique(x)) == 15 for x in (solo, trio, crowd))
            for k, x in zip((1, 3, 5), (solo, trio, crowd), strict=True):
                assert sorted(Counter(y[x]).values()) == [15 // k] * k
            if not free:
                assert set(y[trio]) < set(y[crowd]) and len(set(trio) & set(crowd)) == 9
                assert len(set(solo) & set(crowd)) == 3 and len(set(solo) & set(trio)) == 5


def test_distances_balance_and_ties():
    y = np.repeat(np.arange(5), [15, 5, 5, 5, 5])
    ids, _ = vs.roster(y)
    sample = vs.draw(np.random.default_rng(123), ids, 0, n=10)
    mat = (y[:, None] != y[None, :]).astype(float)
    np.fill_diagonal(mat, np.inf)
    values = vs.measure(mat[:, :, None], sample)
    assert np.allclose(values.mean(1)[:, 0], [0, 75 / 105, 90 / 105])
    assert np.all(values[:, :, 1] == 0)
    u = vs.compare(values)
    assert np.all(u[:, 0, :] == 1) and np.allclose(u[:, 1, :], [0.5, 0.5, 0.5, 0])


def test_equal_dates_then_equal_colonies():
    path = vs.HERE / "results.json"
    if not path.exists():
        return
    f = json.loads(path.read_text())
    for group, sites in [("rooks", ["a", "b"]), ("jackdaws", ["contact"])]:
        for name, v in f[group].items():
            means = []
            for s in sites:
                raw = json.loads((vs.HERE / (s + ".json")).read_text())[name]["groups"]
                means.append(np.mean([np.mean(r["by_focal"], 0) for r in raw], 0))
            assert np.allclose(v["scores"]["first"], np.mean(means, 0))
