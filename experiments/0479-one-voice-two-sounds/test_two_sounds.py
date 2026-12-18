import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import two_sounds as ts  # isort: skip

from itertools import product
from types import SimpleNamespace


def test_feedback_includes_first_outcome():
    seq = [SimpleNamespace(wait=j) for j in (0, 0, 1, 0)]
    assert ts.before_feedback(seq) == seq[:3]
    assert ts.before_feedback(seq[:2]) == seq[:2]


def test_keeps_classes_separate():
    pairs = []
    for i, j in product(range(2), repeat=2):
        for _ in range(1 + 3 * (i == j)):
            pairs.append(ts.Pair("1", "a", "SO", bool(i), bool(j), (), (SimpleNamespace(wait=i),)))
    v = ts.effects(pairs, lambda p: p.later)
    assert v["old"]["mean"] == 1 and v["new"]["mean"] == 0


def test_exact_signs_count_ties():
    v = ts.flips([1, 0, 1])
    assert v["at_least"] == 2 and v["upper"] == 0.25
