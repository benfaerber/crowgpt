"""Small artificial cases for the social notebook."""

import json

import pytest
from ledger import RULES, assemble, pack
from rooks import Group, Mark

BIRDS = Group(("A", "B", "C", "D"), ("F", "M", "M", "F"), ((0, 1),))


def mark(t, name, text=""):
    return Mark(t, t + 10, name, False, comment=text)


def test_calendar_keeps_files_separate_and_counts_all_ties_as_misses():
    graph = pack(
        BIRDS,
        {
            "20220203a": [mark(0, "A"), mark(120, "B"), mark(200, "C")],
            "20220203b": [mark(100, "D")],
            "20220202a": [mark(500, "Pls", "A, B")],
        },
        {},
    )
    day1, day2 = graph["days"]
    assert day1["date"] == "20220202"
    assert day2["n"] == [1, 1, 1, 1]
    assert day2["starts"] == [1, 1, 0, 1, 0, 0]
    assert day1["p"] == [1, 1, 0, 0]
    assert day1["starts"] == [0] * 6
    assert day1["without"]["combined"] == [-1] * 4
    assert day2["without"]["combined"] == [1, 0, -1, -1]
    checks = graph["check"]
    assert tuple(checks) == RULES
    assert checks["individual"]["first"] == 0
    assert checks["combined"]["first"] == 2
    assert checks["combined"]["calls"] == 6
    assert checks["groups"]["pairs"] == 1
    json.dumps(graph, allow_nan=False)


def test_later_has_its_own_winner_and_excludes_two_seconds():
    item = pack(BIRDS, {"20220201": [mark(0, "A"), mark(2_000_000, "B"), mark(12_000_000, "C")]}, {})
    assert item["days"][0]["later"] == [0, 1, 0, 1, 0, 0]
    assert item["check"]["later"]["top"] == [2, 2, -1, -1]
    assert item["days"][0]["without"]["later"] == [-1] * 4


def test_page_encoding_and_credit_links():

    raw = "</script><b>literal name</b>"
    html = assemble({"credits": [[raw, "https://example.org"]]})
    assert raw not in html
    encoded = html.split('type="application/json">', 1)[1].split("</script>")[0]
    assert json.loads(encoded)["credits"][0][0] == raw
    with pytest.raises(ValueError):
        assemble({"credits": [["bad", "javascript:alert(1)"]]})
