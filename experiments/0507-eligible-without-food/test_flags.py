import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flags as f  # isort: skip

from datetime import datetime, timedelta


def row(i, flag=True, stim="DC_Stim_1_Bird_01", phase="test"):
    return {
        "condition_name": "Rewarded",
        "correct": "True",
        "response": "False",
        "reward": str(flag),
        "stimulus_name": f"/{phase}/box/side/{stim}.wav",
    }


def test_flag_off_does_not_mean_incorrect():
    assert f.code(row(0, False)) == "no_flag"
    assert f.code(row(0)) == "flag"


def test_pairs_are_within_session_after_gaps():
    t = datetime(2026, 1, 1)
    rows = {
        t + timedelta(seconds=10 * i): row(i, flag=i in (0, 4), phase="two" if i >= 4 else "one")
        for i in range(6)
    }
    v, n = f.waits({1: rows})
    assert n == 2 and v[3].interval is None and v[4].previous == "start"
    assert len(f.pairs(v, "file")) == 2
    assert f.pairs(v, "voice", True) == [(v[1], v[0])]


def test_no_matching_between_dates_or_subjects():
    t = datetime(2026, 1, 1, 23, 59, 30)

    def session(flag):
        return {t + timedelta(seconds=i * 20): row(i, flag if i < 2 else not flag) for i in range(4)}

    v, ns = f.waits({1: session(False), 2: session(True)})
    assert ns == 4 and not f.pairs(v, "voice")
