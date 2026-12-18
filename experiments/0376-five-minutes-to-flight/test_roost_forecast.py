import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from roost import Session, Tick, ticks
from roost_forecast import alarms, comparison, performance, sign_test, threshold


def test_power_windows_stop_at_tick():
    x = np.arange(1.0, 3601.0)
    day = Session("d", "r", False, 0, -8, -8.5, x)
    f = list(ticks(day))
    q = f[-1]
    assert q.lead == 2 and q.clock == -10
    assert q.level == 2940.5 and q.previous == 2400.5
    x[3000:] = -5
    assert list(ticks(day)) == f
    x[2999] = np.nan
    assert list(ticks(day)) == f[:-1]


def tick(d, s, k, a, clock=-15, wet=False):
    return Tick(str(d), s, s[0], k, clock, wet, True, a, a, a, a)


def test_matching_and_cluster():
    arr = [
        tick(0, "A", 2, 10),
        tick(1, "A", 15, 10),
        tick(2, "A", 30, 5),
        tick(3, "A", 3, 0),
        tick(4, "B", 2, 9),
        tick(5, "B", 14, 5),
        tick(6, "B", 30, 22, clock=-10),
    ]
    q = comparison(arr, 2, 12, "level", np.random.default_rng(3))
    assert q["cases"] == 3 and q["comparisons"] == 5 and q["wins"] == 2 and q["ties"] == 1
    assert q["rate"] == ((0.75 + 0) / 2 + 1) / 2 and q["sites"] == 2
    assert sign_test([0.6, 0.9, 0.7])["p"] == 0.125


def test_transfer_and_first_alert():
    a = [
        tick(0, "A", 2, 50),
        tick(0, "A", 7, 40, -20),
        tick(1, "B", 3, 20),
        tick(1, "B", 8, 10, -20),
        tick(2, "A", 4, 60),
        tick(2, "A", 9, 40, -20),
    ]
    q = alarms(a, "level")
    assert q["by_site"]["A"]["threshold"] == 20 and q["by_site"]["B"]["threshold"] == 50
    f = q["pooled"]["first_alert"]
    assert f["too_early"] == 2 and f["no_alarm"] == 1
    assert performance(a, np.array([1, 0, 1, 0, 1, 0], bool))["balanced"] == 1
    assert threshold(np.array([1.0, 2.0]), np.array([True, False])) > 2
