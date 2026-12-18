import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortcuts as sc  # isort: skip

from itertools import permutations

import numpy as np


def test_walk_matches_definition():
    rng = np.random.default_rng(478)
    for n in range(3, 7):
        r = rng.random((n, n))
        x = sc.residual(r)
        p, score, ties, k = sc.walk(x)
        opts = list(permutations(range(n)))
        s = [
            sum(x[path[i], path[j]] * 0.5 ** (i - j - 1) for i in range(n) for j in range(i))
            for path in opts
        ]
        assert (
            ties == 1 and k == len(opts) and np.isclose(score, max(s)) and tuple(p) == opts[np.argmax(s)]
        )


def test_missing_ignored():
    a = np.array([[0, np.nan, 5], [1, 0, 3], [np.nan, np.nan, 0]])
    assert sc.residual(a).tolist() == [[0, 0, 0], [-1, 0, 1], [0, 0, 0]]


def test_clean_exact_boundaries_and_wait():
    events = [sc.Event(i, 1, "s", True, 1, 0) for i in (0, 499999, 999999, 7000000, 13000001, 19000002)]
    assert sc.clean(events) == events[1:]
    events = [sc.Event(i, 1, "s", True, 1, 0) for i in (0, 6001000, 12002000, 18003000)]
    assert sc.clean(events) == events[-1:]
