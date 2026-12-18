import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_turns as ct  # isort: skip
import numpy as np

e = ct.edge


def session(*items):
    def event(t, who=2, width=1500, valid=True):
        a = e.se.SLOT + t
        return e.kt.Event(a, a + width, who, valid, a + width)

    return e.kt.Session(0, 3, 0, (0,), tuple(sorted(event(*x) for x in items)))


def test_two_seconds_survival_and_no_ties():
    base = [
        (70000,),
        (73500, 0),
        (100000,),
        (103500, 2, 600),
        (125000,),
        (128500, 0),
        (156000,),
        (159501, 0),
    ]
    a = next(e.rows(session(*base)))
    assert a.case.lag == 2000 and len(a.controls) == 1
    assert a.controls[0].v.start == 156000
    assert len(a.indices("extra")) == 0
    assert ct.tabulate([a], 2000, 5000)["cases"] == 1 and ct.tabulate([a], 0, 2000)["eligible"] == 0


def test_interrupt_and_next_returns():
    rec = session((90000,), (90300, 0), (92300,), (121000,), (122400, 0), (122500,), (123400, 0))
    case = next(e.rows(rec))
    assert case.case.lag == -1200 and case.indices("uninterrupted") == []
    assert case.real[:4].tolist() == [1, 1, 1, 0]
    assert case.other[0, :4].tolist() == [0, 0, 0, 1]


def test_malformed_or_intervening_start_blocks():
    assert not list(e.rows(session((90000,), (92500, 0, 1100, False), (94200, 0))))
    assert not list(e.rows(session((90000,), (92500, 2, 1100, False), (94200, 0))))
    assert not list(e.rows(session((90000,), (92500,), (92500, 0))))


def test_empty_cells_and_half_open_intervals():
    rec = session((80000,), (81500, 0), (88000,), (160000,), (166499, 2, 600))
    a = next(e.rows(rec))
    assert a.case.lag == 0
    m = ct.tabulate([a], 0, 2000)
    np.testing.assert_equal(m["per_young"], [1] + [0] * 9)
    assert m["five"]["real"] == 0 and m["five"]["control"] == 1
    assert m["five"]["cohorts"] == [-1, None, None, None, None]
