import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parent_match as p  # isort: skip

k = p.sm.kt


def sample():
    ev = (k.Event(0, 1200, 2), k.Event(1400, 2400, 1), k.Event(2600, 3100, 2))
    return [k.Session(0, col, 0, (1,), ev) for col in range(10)]


def test_first_column_stays_excluded():
    x = sample()
    assert p.values(x, 1, True)[0][0].tolist() == [200] * 4
    assert p.values(x, 1, False)[0][0].tolist() == [200] * 5
    assert p.values(x, 1, True, alternate=True)[0][0].tolist() == [200] * 5
    assert p.values(x, 0, True)[0][0].size == 0


def test_time_measurements():
    x = sample()
    assert p.values(x, 1, True, mode="opening")[0][0].tolist() == [1200] * 4
    assert p.values(x, 1, True, mode="answer")[0][0].tolist() == [1000] * 4
    assert p.values(x, 1, True, mode="reverse")[0][0].tolist() == [200] * 4
    assert p.values(x, 1, True, mode="opening", limit=700)[0][0].tolist() == [700] * 4
