import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comparison as c  # isort: skip
from collections import defaultdict
from dataclasses import replace

import numpy as np

se = c.se
kt = se.pw.kt
case = se.AdultCall(100000, 100500, 101000, 2, 1, 500, 100500, 101800)
other = se.AdultCall(200000, 200500, 201100, 2, 1, 3000, None, None)


def test_first_only_and_valid():
    def call(a, b, who=2, valid=True):
        return kt.Event(se.SLOT + a, se.SLOT + b, who, valid, se.SLOT + b)

    vals = [
        call(30000, 32000),
        call(31900, 32100),
        call(98000, 100100, 0),
        call(100000, 101000),
        call(150000, 152000),
        call(151000, 151200, 0),
        call(151300, 151500, 0),
        call(160000, 162000),
        call(161000, 161100, 0, False),
        call(170000, 171000),
        call(170000, 170300, 0),
    ]
    s = kt.Session(0, 1, 0, (0,), tuple(vals))
    calls, starts = se.select(s)
    assert len(calls) == 1 and calls[0].case
    assert calls[0].onset == 151000 and calls[0].recent == 0
    assert starts[-1] == 170000


def test_use_final_end_and_no_peeking():
    assert se.placed(case, other) == (200600, 201900)
    assert se.placed(case, other, True) == (200500, 201800)
    next_c = replace(other, onset=200700, finish=201100)
    items = [case, other, next_c, replace(other, start=200501), replace(other, end=other.first)]
    assert next(se.matches(items))[1] == [other]
    assert next(se.matches(items, until=True))[1] == [other, next_c]
    assert next(se.matches(items, match_y=True))[1] == []
    assert next(se.matches(items, match_a=True))[1] == [other]
    assert next(se.matches([case, replace(other, start=200600)], tolerance=600))[1] == []


def test_time_boundaries_and_reuse():
    d = c.outcomes(case, other, [200000, 206900, 211900])
    assert d[:4].tolist() == [1, 0, 1, 1]
    assert c.outcomes(case, case, [101800])[1] == 1
    assert c.outcomes(case, case, [111800])[0] == 0
    repeat = replace(case, start=101000, end=102000, first=101500, onset=101500, finish=102800)
    pairs = list(se.matches([case, repeat, other], unique=True))
    assert pairs[0][1] == [other] and pairs[1][1] == []


def test_average_every_match_then_child_then_cohort():
    table = defaultdict(list)
    table[0, 0] = [(np.array([1]), np.array([[1], [0]]))] * 3
    table[0, 1] = [(np.array([0]), np.array([[0]]))]
    table[1, 0] = [(np.array([0]), np.array([[1]]))]
    ans = c.aggregate(table, 0)
    assert ans["delta"] == -0.375 and ans["cases"] == 5
    assert c.flip(np.full(5, -1)) == 1 / 32
