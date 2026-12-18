import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_log as rl  # isort: skip

import pytest


def row(day, stem="DC_Stim_2_X_100", target=True):
    return {
        "time": f"2024-01-{day:02d} 12:00:00.012000",
        "stimulus_name": f"confusing/box/{'reward' if target else 'nonreward'}/{stem}.wav",
        "response": "False",
        "condition_name": "Rewarded" if target else "Unrewarded",
        "max_wait": "6.0",
        "correct": str(target),
        "reward": "False",
        "rt": "nan",
    }


def test_flag_distinct_from_rule():
    t = rl.parse(row(2), "TE")
    assert t.changed and t.target and not t.food and not t.old_rule
    q = rl.parse(row(2, target=False), "TE")
    assert not q.changed and not q.target and not q.food
    bad = row(3, target=False)
    bad["reward"] = "True"
    with pytest.raises(AssertionError):
        rl.parse(bad, "DC")


def test_newness_across_call_types():
    t = [
        rl.parse(row(1, "Te_Stim_3_X_220", False), "TE"),
        rl.parse(row(2), "TE"),
        rl.parse(row(5), "TE"),
    ]
    r = rl.Record(1, "DC", "TE", t, {"learning": t[:1], "confusing": t[2:]}, {("TE", "X")})
    assert rl.exposure(r, "confusing", False)["files"] == [1, 1]
    assert r.new(t[1]) and not r.new(t[0])
    from dataclasses import replace

    r.all[0] = replace(t[0], phase="4v4")
    earlier = rl.exposure(r, "confusing", True)
    assert earlier["files"] == earlier["pairs"] == [1, 0]
    assert earlier["voices"] == [1, 1]
