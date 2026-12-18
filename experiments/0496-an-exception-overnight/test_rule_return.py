import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_return as ex  # isort: skip

from dataclasses import replace
from datetime import datetime


def fake(i, name, voice, trained, old):
    return ex.rl.Row(
        datetime(2023, 1, 1, 0, i),
        "b",
        "p",
        "DC",
        voice,
        name,
        int(trained != old),
        trained,
        False,
        0,
        trained,
    )


def test_direction_and_matching():
    a = fake(0, "a", "x", False, False)
    b = fake(1, "b", "y", False, True)
    c = fake(2, "c", "z", True, False)
    d = fake(3, "d", "k", True, True)
    pos = {"a", "c"}
    order = [a, b, c, d, replace(a, time=datetime(2023, 1, 2))]
    assert ex.first(order) == order[:4] and ex.repeats(order) == order[4:]
    assert ex.matched(order[:4], order, pos, 1) == order[:4]
    assert ex.table(order[:4], pos)["delta"] == 1
    assert ex.table([a, b, c], pos)["delta"] is None
    assert ex.matched([a, d], order, pos) == []


def test_comparison_holds_voice():
    a = fake(0, "a", "x", False, False)
    b = fake(1, "b", "x", False, True)
    c = fake(2, "c", "z", False, False)
    assert ex.memory([a, b, c], {"a": a, "b": b, "c": c})["stable"]["delta"] == 1
    assert ex.memory([a, c], {"a": a, "c": c})["stable"]["delta"] is None
