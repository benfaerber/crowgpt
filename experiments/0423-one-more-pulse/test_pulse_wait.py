import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pulse_wait as p  # isort: skip

k = p.kt


def test_wait_from_first_even_when_another_pulse():
    v = [
        k.Event(0, 2900, 2, True, 1300),
        k.Event(2200, 2700, 1, True, 2700),
        k.Event(7000, 8000, 2, True, 8000),
        k.Event(7500, 7600, 1, True, 7600),
    ]
    s = k.Session(0, 3, 1, (1,), tuple(v))
    q = p.openings(s)
    assert [(x.extra, x.wait) for x in q] == [(1600, 900)]
    a = p.outputs(q)
    assert a[1] == 1 and a[6] == 0 and a[7] == 1 and a[8] == 1


def test_matching_limits_tie_and_reuse():
    x = [
        p.Opening(t * 1000, d, e, 0, True)
        for t, d, e in [(10, 1100, 0), (12, 1000, 1400), (14, 990, 0), (18, 990, 800), (320, 990, 700)]
    ]
    assert [(a.time, b.time) for a, b in p.pairs(x)] == [(12000, 14000), (18000, 14000)]
    assert len(list(p.pairs(x, unique=True))) == 1
    assert len(list(p.pairs(x, tolerance=5))) == 1


def test_no_offspring_call_scores_full_wait():
    s = k.Session(
        0,
        3,
        0,
        (0,),
        (k.Event(0, 1900, 2, True, 1900), k.Event(1_795_000, 1_797_000, 2, True, 1_797_000)),
    )
    r = p.openings(s)
    assert len(r) == 1 and p.outputs(r)[5] == 7000
