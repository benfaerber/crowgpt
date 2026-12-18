from types import SimpleNamespace

import bird_trains as bt
import numpy as np


def test_scaled_boundaries():
    g = SimpleNamespace(names=("A", "B"), size=2)
    marks = [
        SimpleNamespace(call=True, name=n, start=round(x * bt.S))
        for n, xs in zip(g.names, [[0, 2, 3], [0.5, 2.5, 3.5]], strict=True)
        for x in xs
    ]
    fixtures = {"file": marks}
    sample = bt.real(g, fixtures)
    assert len(sample) == 1
    np.testing.assert_allclose(sample["file", 0, 1][0], [1, 0, 1, 1])
    edges, w, m = bt.shuffle(g, marks, np.random.default_rng(1), 100)
    assert edges == [(0, 1)] and w[0, 0] == 1 and m[0, 0] == 1


def test_ordered_pair_sweep():
    rng = np.random.default_rng(50)
    seq = [
        bt.j.Train(int(rng.integers(4)), i * bt.S, rng.integers(bt.S, 4 * bt.S, size=3))
        for i in range(15)
    ]
    answer = {
        (i, k)
        for i in range(len(seq))
        for k in range(i + 1, len(seq))
        if bt.j.eligible(seq[i], seq[k], bt.S)
    }
    assert answer == {(i, k) for i, k, key in bt.candidates(seq)}
