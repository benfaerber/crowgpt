import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hidden_count as hc  # isort: skip

import pytest


def test_grid_rejects_rounded_guess():
    assert hc.possible(10.0, 1000, 3) == [1, 2, 3]
    assert hc.possible(round(2000 / 197, 9), 1000, 5) == [2, 4]
    assert hc.possible(round(2000 / 197, 9), 100, 5) == []
    with pytest.raises(ValueError):
        hc.possible(0, 100, 1)


def test_one_count_per_event_even_when_reused():
    # Both opponents meet a single reference event. They can each tie
    # a different candidate, but a joint tie is impossible.
    r = hc.pair_bounds([[1], [2]], [[1, 2]])
    assert r["ways"] == 2 and not r["all_same"] and not r["all_more"] and not r["all_less"]
    assert r["range"] == [0.25, 0.75]
    assert hc.pair_bounds([[]], [[1]]) is None


def test_duration_margin_strict():
    assert hc.duration_guard(5, 4, 1.25) == 0
    assert hc.duration_guard(5, 4, 1.24) == 1
    assert hc.duration_guard(4, 5, 1.24) == -1
    with pytest.raises(ValueError):
        hc.duration_guard(4, 5, 0)
