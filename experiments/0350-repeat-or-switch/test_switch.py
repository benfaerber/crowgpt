import numpy as np
from switch import cues, evaluate


def test_input_swap_gap_and_labels():
    data = {
        "channels": np.array([2, 2, 4, 4]),
        "mic": np.array([1, 0, 3, 1]),
        "db": np.array([[-50, -49, 0, 0], [-42, -54, 0, 0], [-52, -54, -43, -44], [-56, -47, -55, -51]]),
        "gcc": np.array([[3, 0.5, 0, 0], [1, 0.01, 0, 0], [5, 0.3, 4, 0.2], [-4, 0.3, -4, 0.1]]),
        "spectrum": np.arange(100).reshape(4, 25),
        "ear": np.arange(64).reshape(4, 16),
        "start": np.array([0, 500000, 10, 600000]),
        "end": np.array([160000, 630000, 170000, 800000]),
    }
    a, b = np.array([0, 2]), np.array([1, 3])
    base = cues(data, a, b)
    data["start"][b] += 200000
    data["end"][b] += 200000
    data["name"] = np.array(list("ABBA"))
    other = cues(data, b, a)
    for k in base:
        assert np.isfinite(base[k]).all()
        np.testing.assert_allclose(base[k], other[k])
    assert base["spatial"][0, 0] == 6.5


def test_thresholds():
    result = evaluate(np.array([True, True, True, False, False]), np.array([0.4, 0.5, 0.9, 0.55, 0.1]))
    assert result["0.5"] == {"tp": 2, "fp": 1, "precision": 2 / 3, "recall": 2 / 3}
    assert result["0.8"] == {"tp": 1, "fp": 0, "precision": 1, "recall": 1 / 3}
    none = evaluate(np.zeros(2, dtype=bool), np.zeros(2))
    assert "auc" not in none and none["0.5"]["recall"] is None
