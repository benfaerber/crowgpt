import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doublet as m  # isort: skip
import numpy as np


def schedule(pattern):
    p = np.array(list(map(int, pattern)), bool)
    n = len(p)
    return {
        "pred": p,
        "piece": np.zeros(n, int),
        "segment": np.zeros(n, int),
        "support": np.full(n, 3),
        "votes": p * 3,
        "score": np.ones(n, bool),
        "time": np.arange(n) * 500_000 + 10_000_000,
        "detections": p.astype(int),
        "error": np.where(p, 0.0, np.inf),
    }


def test_four_cells_and_forbidden_neighbors():
    for a in [0, 1]:
        for b in [0, 1]:
            d = schedule(f"0000{a}{b}0")
            z = m.exposure(d, 0.5)
            assert z["group"].tolist() == [2 * a + b]
            assert z["unanimous"][0] and z["confirmed"][0]
            d["score"][1] = False
            assert not len(m.exposure(d, 0.5)["group"])
    for s in ("1000110", "0000111"):
        assert not len(m.exposure(schedule(s), 0.5)["a"])


def test_observed_playback_does_not_gate_main_analysis():
    d = schedule("0000110")
    d["detections"][4] = 0
    d["error"][4] = np.inf
    d["votes"][5] = 2
    z = m.exposure(d, 0.5)
    assert not z["confirmed"][0] and not z["unanimous"][0] and z["group"][0] == 3


def test_listener_windows_and_coverage():
    d = m.exposure(schedule("0000110"), 0.5)
    times = d["b"][0] + np.array([-2600000, -1400000, -300000, 100000, 300000, 500000, 800000])
    a = np.zeros(len(times), int)
    s = m.responses(d, times, a, a == 0, a)
    assert not s["quiet"][0] and s["before_a"][0] == 1 and s["before_b"][0] == 1
    assert s["primary"][0] == 4 and s["from250"][0] == 3
    assert s["bin100"][0] == 1 and s["bin300"][0] == 1 and s["bin500"][0] == 2
    assert m.responses(d, times[:-1], a[:-1], a[:-1] == 0, a[:-1]) == {}


def test_harmonic_weights_and_no_marginal_score():
    d = {
        "group": np.tile(np.arange(4), 4),
        "day": np.repeat([0, 1, 2], [4, 8, 4]),
        "b": np.zeros(16, int),
        "primary": np.r_[0, 0, 0, 1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1],
    }
    # Third day lacks one cell and contributes nothing.
    d["group"][-1] = 2
    z = m.scores(d)
    assert z["blocks"] == 2 and z["n"] == [3] * 4
    assert np.isclose(z["difference"], -1 / 3)
