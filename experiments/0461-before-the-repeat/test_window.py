import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alarm_window as aw  # isort: skip

import json


def test_cutoff_censors_late_events():
    assert aw.decide(100, None, 99) == 0
    assert aw.decide(100, None, 100) == 1
    assert aw.decide(600, 620, 500) == 0
    assert aw.decide(None, 400, 500) < 0
    assert aw.decide(120, 140, 300, 20) == 0
    assert aw.decide(160, 140, 300) == -20


def test_deadline_cannot_move_a_flight():
    earlier = aw.decide(80, 220, 100)
    later = aw.decide(80, 220, 240)
    assert earlier > 0 and later > 0
    assert aw.decide(200, 220, 190) == 0


def test_main_scores_against_saved_examples():
    r = json.loads((aw.HERE / "results.json").read_text())
    assert len(r["examples"]) == 24
    for k, j in [("500", 0), ("50", 2)]:
        x = r[k]
        for t in x["deadlines"]:
            d = t["deadline"]
            q = [aw.decide(y[j][1], y[j + 1][1], d) for y in r["examples"]]
            assert sum(y > 0 for y in q) == t["flight"]["wins"]
            assert q.count(0) == t["flight"]["ties"]
        assert x["all"]["flight"] == x["deadlines"][-1]["flight"]
