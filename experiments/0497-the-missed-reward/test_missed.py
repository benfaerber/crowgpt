import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import missed as ms  # isort: skip

from datetime import datetime


def sample(i, stem, interrupt=0, food=True):
    return ms.rl.Row(
        datetime(2023, 1, 1, 1, i),
        "b",
        "test",
        "DC",
        "x",
        stem,
        interrupt,
        True,
        food,
        1100000 if interrupt else -1,
        True,
    )


def test_overnight_switches_paired_by_file():
    a, b, c, d = sample(1, "a"), sample(2, "b"), sample(3, "a", 1, False), sample(4, "b", 1, False)
    assert ms.paired({"a": a, "b": d}, {"b": b, "a": c}) == {
        "wait_interrupt": [[0, 1], [1, 0]],
        "delta": 0,
    }


def test_next_encounter_excludes_same_name_for_voice():
    r = ms.feedback([sample(1, "a"), sample(2, "a", 1, False), sample(3, "b"), sample(4, "a", 0, False)])
    assert r["ever_rewarded"] == 2 and r["rewarded_positions"] == [1, 3]
    assert r["next_same_file"]["n"] == r["next_same_file"]["interrupt"] == 1
    assert (
        r["next_same_voice_different_file"]["n"] == 2
        and r["next_same_voice_different_file"]["interrupt"] == 0
    )
