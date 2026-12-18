from dataclasses import replace

import listeners as w
import numpy as np


def trial(i, who, to, date, sec, voiced):
    return w.Trial(
        i,
        who,
        to,
        17,
        1,
        f"2013-01-{date:02d} 12:00:{sec:02d}",
        "folder",
        str(i),
        0,
        90000,
        ((10, 10 + voiced), (62500, 70000)),
        3,
        3,
    )


def example():
    rows = [
        trial(d * 10 + u * 2 + v, u, 10 + v, d, v, 100 + u * 100 - v * 20)
        for d in range(1, 14)
        for u in range(3)
        for v in range(2)
    ]
    return w.setup(w.select(rows, 17))


def test_clip_and_tie():
    a = trial(2, 1, 2, 1, 2, 900)
    b = trial(3, 1, 3, 1, 4, 800)
    c = replace(a, number=1)
    assert w.select([b, a, c], 17) == [w.Match(c, b)]
    assert w.select([b, a, c], 17, gap=1) == []
    assert a.short == [(0, 900), (62490, 62500)]


def test_leave_caller_and_block():
    t = example()
    parts = w.folds(t)
    assert len(parts) == 15
    for f in parts:
        assert f.caller not in t["callers"][f.tr]
        assert f.block not in t["block"][f.tr]
    d = w.difference(t, w.measurements(t))
    y = w.duration(t, parts, d)[0]
    assert w.scores(t, y)["mean"] == 1 and (y == 1).all()
    assert np.all(w.duration(t, parts, d * 0) == 0.5)
    d[t["callers"] == 0] *= -1
    y = w.duration(t, parts, d)[0]
    assert np.all(y[t["callers"] == 0] == 0)
    assert np.all(y[t["callers"] != 0] == 0.5)


def test_permutes_only_inside_a_day_and_caller():
    t = example()
    idx = w.reassigned(t, np.random.default_rng(123), 9)
    for perm in idx:
        assert np.array_equal(np.sort(perm), np.arange(len(t["files"])))
        assert all(
            (q.caller, w.day(q)) == (t["files"][j].caller, w.day(t["files"][j]))
            for q, j in zip(t["files"], perm, strict=True)
        )
    parts = w.folds(t)
    d = w.difference(t, w.measurements(t))
    wts = np.ones((2, len(d)))
    wts[1, t["callers"] > 0] = 0
    a = w.duration(t, parts, d, wts)
    val, missing = w.weighted(a, wts, w.weight_matrix(t, parts))
    np.testing.assert_allclose(val, [1, 0.5])
    assert not missing.any()
