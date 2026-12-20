"""Check presentation, draw policy and analysis without using anyone's answers."""

import hashlib
import json
import re
import subprocess
from collections import Counter

import numpy as np
import pytest

import check_reveal
from fieldserver.stores.listening import ListeningStore
from regional_sitting import registration
from regional_sitting.draw import BASE, CHANNEL, PRIMARY, RATE, REGIONS, SLOTS, digest, draw, save, wav
from regional_sitting.references import N_REALS, choose
from regional_sitting.schedule import TOTAL, filename, schedule, validate
from regional_sitting.score import analyse, read_results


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


def test_grades_hidden_even_at_23():
    class Incomplete:
        def pool_by_name(self, name):
            return dict(trials=24, reveal_at=24, answered=23, can_reveal=False)

        def rows(self, pool_id):
            raise AssertionError("Partial grades must never be read")

    assert read_results(Incomplete())["status"] == "pending"
    assert check_reveal.check(Incomplete())["status"] == "pending"


def fake_answers(trials, grade=1):
    for t in trials:
        control = t["kind"] == "catch"
        arm = "real" if control else "candidate"
        t["grade_for_first"] = (1 if t["first_arm"] == arm else -1) * (1 if control else grade)
        t["defects"] = []
    return trials


@pytest.mark.parametrize("grade,verdict", [(2, "supports"), (-1, "hold"), (0, "supports")])
def test_score_reverses_second_and_excludes_controls_and_repeats(trials, grade, verdict):
    report = analyse(fake_answers(trials, grade))
    assert report["mean"] == grade and report["interval_95"] == [grade, grade]
    assert report["signed_counts"][str(grade)] == 18
    assert report["repeats"]["exact_grade"] == 2
    assert report["controls"]["real_wins"] == 4
    assert report["verdict"].startswith(verdict)


@pytest.mark.parametrize("kind", ["catch", "repeat"])
def test_failed_listening_checks_are_inconclusive(trials, kind):
    answers = fake_answers(trials)
    for t in answers:
        if t["kind"] == kind:
            t["grade_for_first"] *= -1
    assert analyse(answers)["verdict"] == "inconclusive"


def test_scratch_registration_and_readback(tmp_path, monkeypatch, examples):
    """The only test database lives under pytest's temporary directory."""
    if not registration.PYTHON.is_file():
        pytest.skip("Needs the field server environment")
    monkeypatch.setattr(registration, "WORK", tmp_path)
    monkeypatch.setattr(registration, "CLIPS", tmp_path / "pool/clips")
    monkeypatch.setattr(registration, "PAYLOAD", tmp_path / "pool.json")
    monkeypatch.setenv("PROGRESS_DIR", str(tmp_path / "progress"))
    db = tmp_path / "test.db"
    monkeypatch.setenv("FIELD_DB", str(db))
    subprocess.run([registration.PYTHON, "-c",
                    "from fieldserver.core import schema, paths; schema.upgrade(paths.database_path())"],
                   check=True, capture_output=True)
    store = ListeningStore(db)
    draws, refs = examples
    for arm, rows in draws.items():
        for i, r in enumerate(rows):
            seed = BASE[arm] + i * 100
            r.update(slot=i, seed=seed, attempts=[{"seed": seed, "samples": r["samples"]}])
            if arm == "candidate":
                r["channel"] = CHANNEL
    for i, r in enumerate(refs):
        r.update(group=str(i), index=i, recording=str(i), samples=2 * RATE + i)
    for i, r in enumerate(refs + draws["candidate"] + draws["crowgpt2"]):
        path = tmp_path / f"{i}.wav"
        wav(path, np.cos(np.arange(r["samples"]) / (i + 1)))
        r.update(file=path.name, sha256=digest(path))
    save(tmp_path / "references.json", {"prior_pools": [], "rows": refs})
    save(tmp_path / "draws.json", {"rows": draws, "recipe": {}})
    registration.register(db, store)
    assert read_results(store)["answered"] == 0
    dose = store.dose(store.pool_by_name(registration.NAME)["id"])
    assert len(dose) == 24
    with pytest.raises(ValueError, match="pool list changed"):
        registration.prepare(store)
    monkeypatch.setattr(check_reveal, "WORK", tmp_path)
    monkeypatch.setattr(check_reveal, "CLIPS", registration.CLIPS)
    for t in dose:
        grade = 1 if t["first_arm"] == "candidate" else -1
        store.answer(t["id"], -grade if t["kind"] == "repeat" else grade,
                     plays_first=1, plays_second=1)
    checks = check_reveal.check(store)
    assert checks["verified_wavs"] == 66 and checks["both_options_played"] == 24
    assert all(row["region"] == 3 for row in checks["by_request"].values())
    assert checks["using_last_answer_per_pair"] == {"region": 16, "crowgpt2": 2, "tie": 0}
