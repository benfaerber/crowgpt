import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nest_company as nc  # isort: skip

g = nc.ro.Group(("F", "M", "X"), ("Female", "Male", "Male"), ((0, 1),))


def call(ms, name):
    return nc.ro.Mark(ms * 1000, (ms + 200) * 1000, name, False)


def test_intervening_unknown_blocks_next_but_not_later():
    events = [call(0, "F"), call(6500, "M"), call(7200, "F"), call(7500, "Inc"), call(7800, "M")]
    last = list(nc.trials(events, "a", 2020, g, {("a", 2): 2}, set()))[-1]
    assert last.opening and last.recent and last.before
    assert last.kind == "nest" and not last.partner and last.later


def test_overlap_and_limit():
    assert not nc.reply(call(0, "F"), call(190, "M"))
    assert nc.reply(call(0, "F"), call(700, "M"))
    assert not nc.reply(call(0, "F"), call(701, "M"))
    assert not nc.reply(call(0, "F"), None)


def test_equal_female_weights_and_matching():
    def trial(i, case, partner, earlier=False):
        return nc.Trial(
            (2020, i),
            "a",
            "nest" if case else "control",
            earlier,
            False,
            partner,
            False,
            False,
            False,
            False,
        )

    rows = 3 * [trial(0, True, True), trial(0, False, False)] + [
        trial(1, True, False),
        trial(1, False, True, True),
    ]
    r = nc.contrast(rows)
    assert r["case"] == r["control"] == 0.5 and r["p"] == 0.75
    assert r["fractions"] == [3, 4, 1, 4]
    r = nc.contrast(rows, recent=True)
    assert r["birds"] == 1 and r["difference"] == 1
    assert nc.contrast(rows, opening=True) == {"birds": 0}
