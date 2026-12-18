import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hidden_switch as hs  # isort: skip


def test_check_whole_chosen_sequence():
    mapping = [(0, True), (2, True), (4, True)]
    assert hs.fixed(["repeat"] * 2, 0, 2, {1: "partner", 3: "unknown"}, mapping) == [
        "partner",
        "unknown",
    ]
    mapping[1] = (2, False)
    assert hs.fixed(["repeat"] * 2, 0, 2, {}, mapping) is None
    assert hs.fixed(["other"], 0, 1, {}, mapping) is None
    assert hs.fixed([], 0, 0, {}, mapping) is None


def test_group_can_bridge():
    s = hs.ro.SECOND
    t = [hs.ro.Mark(i * s, i * s + 1, v, False) for i, v in [(0, "a"), (1, "Inc"), (3, "b"), (4, "c")]]
    g = hs.ro.Group(("a", "b", "c"), ("Female", "Male", "Female"), ((0, 1),))
    z = hs.windows(t, [0], g)[0][1]
    assert z == ["unknown", "partner", "other"]
    assert not hs.windows(t, [0], g, True)[0][1]
    r = hs.tally([z, [], ["repeat"]])
    assert r["switch"] == r["partner"] == 1
    assert r["anchors"] == 3 and r["purity"] == 1 / 3
