import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_voice as fv  # isort: skip

from datetime import datetime, timedelta


def trial(d, t, name, kind="TE"):
    time = datetime(2023, 1, d) + timedelta(seconds=t)
    return fv.rl.Row(
        time,
        "box",
        "confusing" if d > 1 else "4v4",
        kind,
        name,
        name + str(t),
        1,
        kind == "DC",
        False,
        1500000,
        kind == "TE",
    )


def test_voice_guard():
    rows = [
        trial(1, 1, "x"),
        trial(2, 1, "x", "DC"),
        trial(2, 2, "z"),
        trial(2, 3, "z", "DC"),
        trial(2, 5, "w"),
        trial(2, 6, "Unknown7"),
    ]
    rec = fv.rl.Record(1, "DC", "TE", rows, {"confusing": rows[1:]}, {("TE", "x")})
    assert fv.select(rec) == [rows[2], rows[4]]
    assert fv.select(rec, kind="unique") == [rows[4]]
    assert fv.select(rec, kind="pair") == rows[1:5]


def test_exact_counts():
    row = {"stay": [2, 2], "interrupt": [1, 1]}
    assert fv.conditional([row, row]) == [1, 9]
    assert fv.flips([0.5, 0.5, 0]) == [2, 8]
    assert fv.conditional([{"stay": [1, 2], "interrupt": [0, 1]}]) == [3, 3]
