from dataclasses import replace

import numpy as np
import timely as t
from timely import c


def series(v, start):
    return tuple(c.Call(x, 0.6, v, (0.3, 0.3)) for x in start)


def test_forecast_at_landmark():
    a = series(1, [0, 4, 8, 12])
    b = series(2, [0.5, 4.5, 8.5, 12.5])
    bout = c.Bout(1, "S", 0, {1: a, 2: b})
    x = t.start(bout, a, 2)
    assert x.lag == 0.5 and x.gap == 4 and x.history == (4, 4, 1, 2)
    assert x.other == (-3.5, 4, 1)
    more = replace(bout, voices={1: a, 2: b[:-1], 3: series(3, [12])})
    y = t.start(more, a, 2)
    np.testing.assert_allclose(t.table([x]), t.table([y]))
    assert len(t.extract([bout])[0]) == 4


def test_use_only_complete_sound():
    a = series(1, [0, 4, 8])
    a = (a[0], replace(a[1], duration=1.8), a[2])
    b = series(2, [0.5, 4.5])
    x = t.start(c.Bout(1, "S", 0, {1: a, 2: b}), a, 1)
    assert x.sound == (3, 0.6, 0, 0, 0)


def test_never_train_on_other_day():
    a = c.Bout(1, "S", 0, {1: series(1, [0, 4, 8]), 2: series(2, [0.5, 4.5])})
    x = t.extract([a])[0][0]
    data = [x, replace(x, day=2), replace(x, day=0, gap=6)]
    y, p, s = t.forecast(data)
    assert y[-1] == 6
    assert (p == 4).all() and set(s) == {0, 1, 2}
