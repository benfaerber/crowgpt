import itertools

import pytest
from alternation import (
    Weights,
    blocks,
    cumulative,
    has_four,
    order,
    placements,
    shuffle,
    tails,
)
from rooks import Mark


def test_interval_counts_include_both_endpoints():
    for x, y in itertools.product(range(8), repeat=2):
        for d in range(-12, 13):
            assert cumulative(x, y, d) == sum(j - i <= d for i in range(x + 1) for j in range(y + 1))


def test_whole_train_integration_equals_every_small_placement():
    for width in range(4, 10):
        for gap in [0, 1]:
            trains = [
                [(0, d), (e, e + f)]
                for d in (1, 2)
                for e in range(d + gap, width)
                for f in (1, 2)
                if e + f <= width
            ]
            trains += [[(0, 1), (2, 3), (4, 5)]] if width >= 5 else []
            for a, b in itertools.product(trains, repeat=2):
                ok = four = both = n = 0
                for x in range(1 + width - a[-1][1]):
                    for y in range(1 + width - b[-1][1]):
                        alternating, clear = order(a, b, y - x, gap)
                        n += 1
                        ok += clear
                        four += alternating
                        both += clear and alternating
                assert placements(a, b, width, gap) == Weights(n, ok, four, both)


def test_regular_independent_calls_can_force_alternation():
    a = [(0, 2), (4, 6)]
    w = placements(a, a, 8)
    assert w == Weights(9, 2, 9, 2)
    assert w.p == 1 and shuffle(2, 2) == pytest.approx(1 / 3)
    assert tails([w.p] * 8, 8)["p_high"] == 1


def test_shuffle_exact_against_enumeration():
    for a, b in itertools.product(range(2, 7), repeat=2):
        words = [
            "".join("A" if k in js else "B" for k in range(a + b))
            for js in itertools.combinations(range(a + b), a)
        ]
        assert shuffle(a, b) == sum(map(has_four, words)) / len(words)


def test_no_straddling_unknowns_or_song():
    good = [Mark(i, i + 1, n, False) for i, n in zip((2, 4, 6, 8), "ABAB")]
    last = Mark(10, 15, "Inc", False)
    assert blocks({"file": good + [last]}, width=10)[0].hit
    assert not blocks({"file": good}, width=10)
    for item in [
        Mark(9, 11, "C", False),
        Mark(9, 10, "Ignore", False),
        Mark(9, 10, "B", True),
        Mark(9, 9, "B", False),
    ]:
        assert not blocks({"file": good + [item, last]}, width=10)
    assert not blocks({"file": good + [last]}, width=10, gap=2)
    shifted = [Mark(0, 2, "Inc", False), *good, last]
    assert not blocks({"file": shifted}, width=10, phase=1)


def test_probabilities_sum_to_1_with_at_least_and_at_most():
    t = tails([0, 0.7, 1, 0.4], 2)
    assert t["expected"] == 2.1
    assert t["p_high"] == pytest.approx(0.82)
    assert t["p_low"] == pytest.approx(0.72)
