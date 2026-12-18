import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reply_summary as r  # isort: skip


def fixture():
    design = {27 + i: ("live", (str(i), str(i + 10))) for i in range(8)}
    design.update({3000 + i: ("yoked", (str(i),)) for i in range(8)})
    design[3008] = ("yoked", ("0",))
    positive = {"matched": 30, "excess": 0.2, "actual": 0.3}
    negative = {"matched": 30, "excess": -0.1, "actual": 0.05}
    who = {k: k % 2 for k in design if k >= 3000}
    v = {
        k: ([positive, positive] if k < 3000 else [positive, negative][:: 1 - 2 * who[k]])
        for k in design
    }
    return design, v, who, {k: [100, 50] for k in design}


def test_balanced_over_subjects_and_reused_birds():
    result = r.scores(*fixture(), 25)
    assert result["identify"] and result["two_way"]
    g = result["groups"]["yoked"]
    assert g["sessions"]["adjusted"]["positive"] == 9
    assert g["subjects"]["adjusted"]["positive"] == 8
    assert g["subjects"]["activity"]["positive"] == 4
    assert g["subjects"]["adjusted"]["p"] == 1 / 256
    assert r.scores(*fixture(), 50)["identify"] is False


def test_swapped_ground_truth_does_not_inform_reply_score():
    design, v, who, counts = fixture()
    opposite = {k: 1 - j for k, j in who.items()}
    x = r.scores(design, v, opposite, counts, 25)
    assert not x["identify"] and not x["two_way"]
    assert x["groups"]["late"]["above_five"] == 8
    assert x["groups"]["yoked"]["subjects"]["adjusted"]["positive"] == 0
