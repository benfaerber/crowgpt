import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import answer_time as tm  # isort: skip
import reply_clock as rc  # isort: skip
import numpy as np


def make(secs, sides):
    t = np.rint(np.asarray(secs) * 1e6).astype(int)
    return {
        "t": t,
        "end": t + 100_000,
        "side": np.array(sides),
        "day": np.zeros(len(t), int),
        "segment": np.zeros(len(t), int),
    }


def test_early_recipient_kept_and_repeat_removed():
    v = make([0, 3, 3.18, 6, 6.2, 6.3, 10, 10.5, 11.1], [1, 0, 1, 0, 0, 1, 0, 1, 0])
    idx = np.array([1, 3, 6])
    d = tm.opportunities(v, v, idx, idx)
    np.testing.assert_array_equal(d["lag"], [180_000])
    assert tm.time_ranges(d)["early"][0].all()
    assert not tm.time_ranges(d)["guarded"][1].any()


def test_source_quiet_and_source_length():
    v = make([0, 3, 3.18, 6, 6.35, 9], [1, 0, 1, 0, 1, 0])
    y = make([0, 3, 3.6, 6, 6.16, 9], [1, 0, 1, 0, 1, 0])
    y["end"] += 15000
    idx = np.array([1, 3])
    d = tm.opportunities(v, y, idx, idx)
    np.testing.assert_array_equal(d["lag"], [160_000])
    assert d["length"][0] == 100_000 and d["local"][0] == 115_000
    assert rc.choose(d, rc.Window()).shape[1] == 1
    assert rc.choose(d, rc.Window(local=True)).shape[1] == 0


def test_clock_conditioning_and_boundaries():
    for c in rc.WINDOWS.values():
        for d in (5, 11, 20):
            t = np.arange(max(d + c.end_guard, c.start_guard), c.last + 1)
            events = np.stack([np.full_like(t, d), t])
            for a in rc.FRACTIONS:
                y = rc.predict(events, c, a, np.linspace(1, 4, c.last + 1))
                assert np.isclose(np.exp2(y).sum(), 1)
                assert np.allclose(rc.predict(events, c, a, np.ones(c.last + 1)), -np.log2(len(t)))


def test_synthetic_clock_recovery():
    profiles = rc.validate()
    assert profiles["start"][-1] < -0.1
    assert profiles["finish"][-1] > 0.1
    assert np.max(np.abs(profiles["uniform"])) < 0.005


def test_gradient():
    rng = np.random.default_rng(1)
    c = rc.Window()
    b = rc.simulated(rng, 300, "start")
    w, mask = rc.support(c, 0.75)
    x, p = rc.design(c)
    params = rng.normal(size=x.shape[1])
    direction = rng.normal(size=x.shape[1])
    d, t = b
    args = x, p, mask, np.bincount(d, minlength=21), np.bincount(t - w[d], minlength=81)
    _, g = rc.objective(params, *args)
    eps = 1.0e-6
    delta = (
        rc.objective(params + eps * direction, *args)[0]
        - rc.objective(params - eps * direction, *args)[0]
    )
    assert np.isclose(g @ direction, delta / (2 * eps), atol=1.0e-5)
