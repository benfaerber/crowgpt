import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import components as cc  # isort: skip


def test_chain():
    file = [
        (1, 90, "a", "a", 0),
        (95, 165, "b", "b", 1),
        (168, 213, "b", "c", 2),
        (233, 300, "a", "d", 3),
    ]
    g = cc.groups(file)
    assert [len(a) for a in g] == [3, 1]
    assert cc.select(g[0], "component") == cc.select(g[0], "direct") == [file[0]]
    assert cc.select(g[0], "greedy") == [file[0], file[2]]


def test_tie_break():
    v = [(0, 120, "a", "a", 0), (42, 162, "a", "b", 1)]
    for rule in ["component", "direct", "greedy"]:
        assert cc.select(v, rule, True) == [v[1]]
        assert cc.select(v, rule, False) == [v[0]]
