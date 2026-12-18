import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chaffinch_audience as aud  # isort: skip

from collections import Counter
from itertools import product
from types import SimpleNamespace

import numpy as np


def test_conditional_equal_to_all_binary_tables():
    rng = np.random.default_rng(488)
    labels = np.array([0, 0, 0, 1, 1, 2, 2, 2, 2])
    tables = np.array(list(product((0, 1), repeat=len(labels))))
    for n in range(4):
        for _ in range(6):
            controls = list((rng.random((n, len(labels))) > 0.5).astype(int))
            y, x = (rng.random((2, len(labels))) > 0.5).astype(int)
            k = np.stack([*(labels == s for s in range(3)), *controls])
            a = tables[(tables @ k.T == k @ y).all(1)]
            r = aud.conditional(labels, y, x, controls)
            assert r["hist"] == dict(Counter(a @ x))
            assert r["tail"] == np.mean(a @ x >= x @ y)


def test_constant_exposure():
    r = aud.conditional([1, 1, 2, 2], [1, 0, 0, 1], [1, 1, 1, 1])
    assert r["tail"] == 1 and r["hist"] == {2: 4}
    assert r["odds"] is None and r["hi"] is None


def test_visibility_switches():
    v = SimpleNamespace(
        female=np.array([[0, 1], [1, 0], [1, 1], [1, 0]]),
        latency=np.array([[360, 331], [22, 360], [0, 0], [12, 18]]),
    )
    assert aud.switch(v, 360)["wins"] == [1, 1]
    r = aud.switch(v, 300)
    assert r["n"] == 3 and r["wins"] == [1, 0] and r["both"] == [1, 0]
