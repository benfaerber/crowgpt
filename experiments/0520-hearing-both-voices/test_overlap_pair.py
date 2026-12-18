import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weaker as wk  # isort: skip

import numpy as np


def test_union():
    v = [
        (50, 90, 0),
        (100, 200, 0),
        (180, 210, 1),
        (210, 300, 0),
        (400, 440, 1),
        (410, 425, 0),
        (439, 451, 0),
        (925, 975, 1),
    ]
    a, b = wk.singles_and_doubles(v, 50, 1000)
    assert a == [(50, 90, 0), (210, 300, 0)]
    assert b == [(100, 210, 2)]


def test_closest():
    x = {"name": "a", "length": 100, "start": 100}
    a = x | {"name": "b"}
    b = x | {"length": 122}
    c = x | {"length": 80}
    assert wk.tm.closest(x, [a, b]) == b
    assert wk.tm.closest(x, [a, b, c]) == c


def test_room():
    rng = np.random.default_rng(520)
    z = rng.normal(size=(2400, 6))
    z[600:1200, 2:] = z[600:1200, :1] + z[600:1200, 1:2]
    v = wk.metrics(z, 600, 1200, 8000)
    assert 0.55 < v["weaker"] < 0.8 and v["shift"] < 0.3


def test_order():
    a = {"weaker": 0.3}
    b = {"weaker": 0.1}
    s = wk.summary([(a, b, 0, 10, 1.1, True, "f"), (b, b, 1, 0.0, 1.0, False, "g")])
    assert s["weaker"]["hits"] == 1.5 and s["shared"] == 1 and s["files"] == 2
