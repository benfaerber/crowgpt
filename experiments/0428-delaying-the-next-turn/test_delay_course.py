import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import delay_course as d  # isort: skip
import interval_check as ck  # isort: skip

import numpy as np


def record():
    a = d.op.events([(701, 721), (811, 812), (1200, 1219), (1305, 1345)], 10)
    b = d.op.events([(751, 761), (1250, 1260)], 10)
    return d.op.Record(1, 2, 3, d.op.session(a, b), {70100: 1, 120000: 2})


def test_half_open_clock():
    a = d.Trial(1, 2, 5, 5000, 2200, 5000, (0, 4999, 5000, 10000))
    y = a.curve()
    assert y[:, 9].tolist() == [0, 0.5] and y[:, -1].tolist() == [1, 0.75]
    x = d.stats([a] * 10 + [d.Trial(3, 4, 6, 8000, 2500, 1, (10000,))] * 2)
    assert x["subjects"] == 1 and x["five"] == -0.5 and x["ten"] == 0.25


def test_different_sources_and_pulse_restriction():
    r = record()
    data = d.collect([r], {"full": {}, "same": {"pulses": True}})
    assert len(data["full"]) == 1 and data["same"] == []
    v = data["full"][0]
    assert v.own == 6000 and v.alternatives == (5600,)
    raw = [(1 if c.who == 2 else 2, c.start, c.end) for c in r.session.calls]
    assert list(ck.count(raw, 3)) == [
        (3, 1, 70100, 3000, 6000, (5600,)),
        (3, 2, 125000, 4500, 10000, (10000,)),
    ]


def test_independent_sessions_and_day():
    a = d.op.events([(1, 5), (1, 6), (200, 300)], 10)
    assert [x.valid for x in a] == [False, False, True]
    rows = [(0, 4, a), (0, 5, a), (1, 4, a)]
    assert len(list(d.op.make_solo(rows))) == 2
    moved = d.op.reassign(record(), -100000)
    assert [e.start for e in moved.session.calls if e.who != 2] == [25000]


def test_subjects_use_cases_not_controls():
    a = d.Trial(1, 2, 3, 100, 2200, 4000, (6000,))
    b = d.Trial(2, 1, 3, 200, 2300, 10000, (10,) * 5)
    out = d.stats([a] * 10 + [b] * 40, full=True)
    assert out["five"] == 0 and out["lower"] == 1 and out["higher"] == 1
    assert np.isclose(out["episodes"]["five"], -0.6)
