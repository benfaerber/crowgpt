import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sibling_match as s  # isort: skip
from collections import Counter
from types import SimpleNamespace

import numpy as np

k = s.kt


def test_duplicates_and_invalid_second_pulses():
    x = SimpleNamespace(
        DateNum=[1, 2],
        Astarts=[0, 0, 100, 2400],
        Afinish=[0.3, 0.5, 101, 2401],
        Astarts2=[np.nan, np.nan, 99, 2401.1],
        Afinish2=[np.nan, np.nan, 100, 2402],
        Atypes=[1, 1, 2, 1],
    )
    c = Counter()
    events = k.channel(x, "A", 1, c)
    assert [z.valid for z in events] == [False, False, False, True]
    assert c["duplicate_rows"] == 2 and c["malformed"] == 1
    assert events[-1].end == 2402000 and events[-1].first == 2401000


def test_blocked_not_removed():
    rows = (
        k.Event(0, 1000, 0, True, 600),
        k.Event(2000, 2500, 0, False, 2500),
        k.Event(3100, 3800, 2, True, 3500),
        k.Event(3900, 4200, 0, True, 4000, False),
    )
    v = k.Session(0, 0, 0, (0,), rows)
    assert list(k.replies(v)) == [(2, 0, 100)]
    assert list(k.replies(v, first=True)) == [(2, 0, 400)]
    assert not list(k.replies(v, tag=True))


def test_joint_null():
    assert s.exact([1] * 5) == 1 / 32
    assert s.exact([0.5, 0.5, 1, 1, 1]) == 1 / 8
    assert s.exact([1, 0, 0, 1, 0]) == 26 / 32


def test_hist_and_swap():
    x = [np.array([0, 7000] * 14), np.array([4000] * 30)]
    h = s.hist(x, 7000)
    np.testing.assert_allclose(h.sum(1), 1)
    a = s.match((x, [1, 3]), (x[::-1], [3, 1]), 7000)
    assert all(a[k] == 0 for k in ("profile", "rate", "median", "one"))
    b = s.match((x, [1, 3]), (x, [1, 3]), 7000)
    assert all(b[k] == 1 for k in ("profile", "rate", "median", "one"))
