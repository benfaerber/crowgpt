import frequency as f
import numpy as np


def event(day, to, caller, context=11):
    return f.Event(
        day * 10000 + to * 100 + caller,
        caller,
        to,
        9,
        3,
        f"2012-11-{day:02d} 12:05:00",
        "",
        "",
        0,
        100000,
        ((5, to * 500),),
        3,
        3,
        context,
    )


def make():
    return f.w.setup([f.w.Match(event(day, 4, 1), event(day, 5, 1)) for day in range(1, 16)])


def test_cannot_use_caller_recipient_or_block():
    t = make()
    events = [event(3, 4, 2), event(2, 4, 5), event(5, 4, 1), event(4, 4, 2, 12), event(6, 5, 3)]
    n = f.tallies(t, events)[0].sum(0)
    np.testing.assert_array_equal(n[:3], [[0, 1]] * 3)
    np.testing.assert_array_equal(n[3:6], [[1, 0]] * 3)
    np.testing.assert_array_equal(n[6:], [[1, 1]] * 9)
    earlier = f.tallies(t, events, True)[0].sum(0)
    assert (earlier[:3] == 0).all()
    assert f.predict(t, n)["mean"] == 0.5


def test_time_ignores_receiver_labels():
    t = make()
    for idx in f.shuffled(t, np.random.default_rng(1), 4):
        assert sorted(idx) == list(range(len(t["files"])))
        assert all(
            t["files"][j].recorded == row.recorded for j, row in zip(idx, t["files"], strict=True)
        )
