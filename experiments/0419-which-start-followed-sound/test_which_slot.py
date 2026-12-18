import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import which_slot as w  # isort: skip
import empty_slots as e  # isort: skip
import numpy as np
import pytest


def toy():
    v = {
        "when": np.arange(12) * 10_000_000,
        "age": np.repeat(5_000_000, 12),
        "day": np.repeat([0, 1], [8, 4]),
        "sound": np.array([0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1], bool),
        "delay": np.array([120, 150, 210, 310, 120, 240, 800, 230, 140, 270, 200, 140]) * 1000,
    }
    return v


def test_analytic_equals_all_pair_comparisons():
    v = toy()
    ref = [
        {"main": np.arange(100, 800, 73) * 1000},
        {"main": np.array([110, 120, 200, 190, 450, 510]) * 1000},
    ]
    rule = w.scoring(ref)
    row, scores, base = w.compare(v, rule)
    assert row["n"] == [4, 8] and row["blocks"] == 2 and row["comparisons"] == 16
    weights = []
    fast = []
    direct = []
    for x, y in w.trials(v):
        weights.append(len(x) * len(y) / (len(x) + len(y)))
        fast.append(np.mean([int(a < b) + 0.5 * (a == b) for a in x for b in y]))
        direct.append(
            np.mean(
                [
                    rule[:, :, min(13, (a - 100000) // 50000), min(13, (b - 100000) // 50000)]
                    for a in x
                    for b in y
                ],
                axis=0,
            )
        )
    assert base == pytest.approx(np.average(fast, weights=weights))
    np.testing.assert_allclose(scores, np.average(direct, axis=0, weights=weights))


def test_coin_replicates_literal_one_draw():
    v = toy()
    v["coin"] = np.zeros(len(v["day"]), bool)
    ref = [{"main": np.array([150000])}, {"main": np.array([310000])}]
    rule = w.scoring(ref)

    class Flip:
        def binomial(self, n, p, size):
            assert size == (1, 14)
            return ((n > 0) & (np.arange(14) % 2 == 0)).astype(int)[None]

    for d in (0, 1):
        seen = set()
        for i in np.flatnonzero((~v["sound"]) & (v["day"] == d)):
            j = min(13, (v["delay"][i] - 100000) // 50000)
            v["coin"][i] = j % 2 == 0 and j not in seen
            seen.add(j)
    value = e.one(v, 0, rule, Flip(), 1)
    _, direct, _ = w.compare(v, rule, coin=True)
    np.testing.assert_allclose(value[0], direct[:, 0])


def test_choice_boundaries():
    v = toy()
    v["age"][0] = 1_999_999
    a, b = next(w.trials(v, low=210))
    assert a.tolist() == [210000]
    assert b.tolist() == [310000, 240000, 800000, 230000]
    assert w.faster(np.array([1, 3]), np.array([2, 3])) == 0.625
