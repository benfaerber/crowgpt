import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import near_cases as n  # isort: skip
from dataclasses import replace


def call(t):
    return n.se.AdultCall(t, t + 1100, t + 1100, 0, 1, 800, None, None)


case = replace(call(100000), onset=100300, finish=101500)


def test_counting_the_case():
    left = call(95000)
    right = call(125000)
    starts = [95000, 100000, 125000]
    assert n.returned(case, left, starts) == (1, 1, 1, 1, 0)
    assert n.returned(case, left, [95000, 100000, 101000]) == (1, 1, 1, 0, 1)
    assert n.returned(case, call(88500), [88500, 100000]) == (0, 1, 0, 0, 0)
    a = dict(zip(n.LABELS, n.analyze(case, [left, right], starts)))
    assert a["all_diff"] == -0.5 and a["near_diff"] == -1 and a["omit_diff"] == 0
    b = dict(zip(n.LABELS, n.analyze(case, [left, right], starts, guard=20000)))
    assert b["all_diff"] == b["near_diff"] == 0
    assert n.analyze(case, [left, right], starts, guard=20000, balanced=True) is None


def test_fake_is_uninterrupted_and_rematched():
    a, b, c = call(80000), call(105000), call(398000)
    f, p = n.artificial(case, a, [a, b, c])
    assert f.start == a.start and f.finish == a.start + 1500 and p == [b]
    assert a.onset is None and a.finish is None
    assert n.artificial(case, call(36000), [b]) is None


def test_balanced_requires_each_side():
    a, b, c = call(80000), call(98000), call(140000)
    assert n.analyze(case, [a, b], [80000, 98000, 100000], balanced=True) is None
    z = n.analyze(case, [a, b, c], [80000, 98000, 100000, 140000], balanced=True)
    assert z[2] == 0.5 and z[3] == 0.5 and z[5] == 0.5
