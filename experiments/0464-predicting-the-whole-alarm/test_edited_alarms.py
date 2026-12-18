import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edited_alarms as ea  # isort: skip

import math


def test_discount_baseline():
    x = ea.combine(0.2, 0.5, 0.2)
    assert math.isclose(x["second_chance"], 0.5)
    assert x["union"] > 0.5
    assert ea.combine(0.7, 0.1, 0.15)["second_chance"] == 0.7
    assert math.isclose(ea.combine(0.7, 0.2, 0.2)["odds"], 0.7)


def test_both_members_removed_even_when_not_in_same_group():
    def row(j, who, code):
        return [ea.Trial(j, who, "M", code, k, i, 0) for i, k in enumerate(ea.LENGTHS)]

    data = {
        1: row(1, "AAA", "BBB1") + row(1, "CCC", "BBB1") + row(1, "DDD", "EEE1"),
        2: row(2, "CCC", "FFF1") + row(2, "GGG", "BBB2") + row(2, "DDD", "AAA1") + row(2, "XXX", "YYY2"),
    }
    _, main = ea.split(data, "BBB1", "main", None)
    assert {z.bird for z in main[2]} == {"DDD", "XXX"}
    for mode in ("unseen", "strict"):
        _, other = ea.split(data, "BBB1", mode, None)
        assert {z.bird for z in other[2]} == {"XXX"}
    assert ea.rate(main[2], 3) == 0.5 / 3
