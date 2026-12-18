import numpy as np
from entries import Change, Contrast, changes
from rooks import SECOND, Group, Mark

G = Group(tuple("ABCD"), tuple("MFMF"), ((0, 1), (2, 3)))


def note(x, y, name, song=False):
    return Mark(round(x * SECOND), round(y * SECOND), name, song)


def test_immediate_boundaries_and_overlap():
    labels = [
        note(0, 3, "B", True),
        note(5, 6, "A"),
        note(6.5, 7, "B"),
        note(12, 13, "A"),
        note(15, 16, "B"),
        note(21, 22, "C"),
        note(22, 22.2, "Inc"),
        note(22.4, 23, "B"),
        note(27, 29, "D"),
        note(28, 29, "C"),
        note(29.1, 29.2, "A"),
    ]
    entries = list(changes(G, "20200102", labels))
    assert [(m.a, m.b, m.gap, m.quiet) for m in entries] == [
        (0, 1, 500000, 2000000),
        (0, 1, 2000000, 5000000),
    ]
    main = Contrast(G, entries, ["20200102"])
    assert main.describe()["raw"] == {"entries": [0, 1], "mates": [0, 1]}
    assert main.describe()["diff"] is None


def test_date_and_permutation():
    def item(date, x, y, delay):
        return Change(date, x, y, delay, 6 * SECOND, 0, True)

    rows = [
        item("20200102", 0, 1, 300000),
        item("20200102", 0, 3, 600000),
        item("20200102", 0, 2, 600000),
        item("20200103", 0, 1, 300000),
        item("20200103", 0, 1, 700000),
        item("20200103", 1, 2, 200000),
        item("20200103", 1, 0, 700000),
    ]
    s = Contrast(G, rows, ["20200102", "20200103"])
    assert s.describe()["diff"] == -0.25
    assert s.describe()["strata"] == 3
    orders = G.relabel(np.random.default_rng(33), 10)
    total, n = s.shuffled(orders)
    for row, pred in zip(orders, total / n):
        moved = [
            Change(m.file, row[m.a], row[m.b], m.gap, m.quiet, m.everyone, m.no_notes) for m in rows
        ]
        other = Contrast(G, moved, ["20200102", "20200103"])
        assert pred == other.describe()["diff"]
