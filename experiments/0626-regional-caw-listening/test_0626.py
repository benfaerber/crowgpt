"""Check presentation, draw policy and analysis without using anyone's answers."""

import hashlib
import json
import re
from collections import Counter

import numpy as np
import pytest

from draw import BASE, PRIMARY, RATE, REGIONS, SLOTS, draw
from references import N_REALS, choose
from schedule import TOTAL, filename, schedule, validate


@pytest.fixture
def examples():
    def row(i):
        return {"seed": i, "samples": RATE + i * 131 % (4 * RATE),
                "sha256": hashlib.sha256(str(i).encode()).hexdigest()}

    draws = {arm: [row(seed + i) for i in range(SLOTS)] for arm, seed in BASE.items()}
    for i, item in enumerate(draws["candidate"]):
        item["region"] = REGIONS[i % 6]
    return draws, [row(i) for i in range(N_REALS)]


@pytest.fixture
def trials(examples):
    return schedule(*examples)


def test_draws_are_not_screened_for_quality():
    class Fake:
        def __init__(self):
            self.args = []

        def audio(self, species, seed, **kwargs):
            self.args.append(kwargs)
            return np.full(RATE if len(self.args) == 5 else RATE - 1, 0.01)

    mock = Fake()
    audio, meta = draw(mock, "candidate", 1, {}, lambda: None)
    assert len(audio) == RATE
    assert [a["seed"] for a in meta["attempts"]] == list(range(62610100, 62610105))
    assert mock.args == [{"region": "Interior West", "channel": "channel-015"}] * 5
    assert meta["failed_requests"] == 1
    mock = Fake()
    draw(mock, "crowgpt2", 0, {}, lambda: None)
    assert mock.args == [{}] * 5


def test_one_fresh_day_per_reference():
    rows = [{"group_key": str(i), "species": "american-crow", "n_samples": 2 * RATE}
            for i in range(6)]
    rows[0]["species"] = "common-raven"
    rows[1]["n_samples"] -= 1
    rows.append(dict(rows[-1]))
    allowed = {"0", "1", "3", "4", "5"}
    used = choose(rows, list(range(len(rows))), allowed, 3)
    assert {rows[i]["group_key"] for i in used} == {"3", "4", "5"}
    with pytest.raises(ValueError, match="Too few"):
        choose(rows, list(range(len(rows))), allowed, 4)


def test_balanced_sitting(examples, trials):
    draws, reals = examples
    assert trials == schedule(draws, reals)
    files = validate(json.loads(json.dumps(trials)))
    assert len(files) == 66 and len(trials) == TOTAL
    assert all(re.fullmatch(r"[0-9a-f]{24}\.wav", f) for f in files)
    assert files == {filename(r) for r in reals + draws["candidate"] + draws["crowgpt2"]}
    primary = [t for t in trials if t["kind"] == "compare"]
    assert Counter(t["facts"]["region"] for t in primary) == dict.fromkeys(REGIONS, 3)
    assert Counter(t["first_arm"] for t in primary) == {"candidate": 9, "crowgpt2": 9}
    for arm, rows in draws.items():
        ordered = sorted(primary, key=lambda t: t["facts"]["pair"])
        assert [t["facts"][arm]["seed"] for t in ordered] == [
            r["seed"] for r in sorted(rows[:PRIMARY], key=lambda r: r["samples"])]
    for i, t in enumerate(trials):
        if t["kind"] == "repeat":
            original = next(o for o in primary if o["anchor_clip"] == t["anchor_clip"])
            assert i - trials.index(original) >= 9
            assert t["first_clip"] == original["second_clip"]
            assert t["second_clip"] == original["first_clip"]


def test_invalid_schedule_rejected(trials):
    next(t for t in trials if t["kind"] == "repeat")["first_clip"] = "changed.wav"
    with pytest.raises(ValueError, match="repeat"):
        validate(trials)
