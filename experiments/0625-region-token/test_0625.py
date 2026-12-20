"""Small tests with known answers, independent of any trained model or archive."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from crowgpt.judge import NgramIndex
from crowgpt.region import REGIONS
from draw import BATCH, batches
from examples import REQUESTS, selected
from memorisation import K, exact_hits, per_set
from run import grid, report
from scoring import E, W, Experiment, verdict
from study import ARMS, N_PER_PIN, N_PINS
from hear import HOP, gap  # isort: skip (adds 0326 and its own run.py to sys.path)

PINS = list("abcd")
JUDGES = {"west_east": True, "six": True}


def test_examples_are_the_first_eligible_matched_triples():
    ids = np.arange(len(ARMS) * 4 * 3)
    rows = np.rec.fromarrays([ids, np.full(ids.shape, 24000), np.ones_like(ids), ids * 0. + .5],
                             names="id,samples,isolated,crow")
    which = np.array([ARMS.index(a) for a in REQUESTS])
    grid = rows.reshape(4, 3, -1)
    grid[0, 0, which[1]]["samples"] -= 1
    grid[0, 1, which[0]]["crow"] = np.nan
    grid[1, 0, which[2]]["isolated"] = 0
    ledger = {"arms": list(ARMS), "pins": PINS, "per_pin": 3}
    pairs = list(selected(rows, ledger))
    assert [(pin, i) for pin, i, _ in pairs] == [("a", 2), ("b", 1)]
    assert np.array_equal(pairs[0][2]["id"], 2 * len(ARMS) + which)
    assert np.array_equal(pairs[1][2]["id"], 4 * len(ARMS) + which)


def test_seed_pairs_and_ids_are_complete():
    arms = {}
    ids = []
    for _, pin, seed, request, rows in batches(PINS):
        ids.extend(rows)
        assert (rows // len(ARMS) // N_PER_PIN == PINS.index(pin)).all()
        assert (rows % len(ARMS) == ARMS.index(request)).all()
        arms.setdefault((pin, seed), []).append(request)
    assert sorted(ids) == list(range(N_PER_PIN * N_PINS * len(ARMS)))
    assert len(arms) == N_PINS * N_PER_PIN // BATCH
    assert all(tuple(a) == ARMS for a in arms.values())


def test_unbalanced_dropouts_and_microphones_cannot_move_the_null():
    experiment = Experiment(PINS, 300, 200)
    x = np.zeros((4, 300, 7))
    x[:2] = 1
    x[:2, :190, E] = np.nan
    x[2:, :190, W] = np.nan
    # West appears more often on pins that always say West.
    assert np.nanmean(x[..., W]) > np.nanmean(x[..., E])
    result = experiment.binary(x)
    assert result["balanced"] == [.5, .5, .5]
    assert result["west_minus_east"] == [0, 0, 0]
    assert verdict(result, {"balanced": [.17, .15, .19]}, JUDGES, False)["west_east"] == "null"


def test_pairing_is_retained_even_in_confidence_intervals():
    experiment = Experiment(PINS, 300, 500)
    shared = np.random.default_rng(5).integers(0, 2, size=(4, 300, 1))
    result = experiment.binary(np.repeat(shared, len(ARMS), axis=-1).astype(float))
    assert np.allclose(result["west_minus_east"], 0)
    assert result["west"][1] < result["west"][2]


def test_strong_control_missing_and_unknown_have_the_prespecified_meanings():
    exp = Experiment(PINS, 300, 100)
    x = np.zeros((4, 300, 7))
    x[:, :, W] = 1
    x[:, :150, -1] = 1
    x[:, 150:, :-1] = np.nan
    result = exp.binary(x)
    assert result["balanced"] == [1, 1, 1]
    assert result["interior_minus_unknown"][0] == .5
    assert exp.binary(np.nan_to_num(x, nan=.5))["balanced"][0] == .75
    assert exp.compare(x, x) == [0, 0, 0]
    labels = np.broadcast_to(np.arange(7) % 6, x.shape).astype(float)
    six = exp.six(labels)
    assert six["balanced"] == [1, 1, 1]
    assert six["unknown_as_each_target"][0] == pytest.approx(1 / 6)
    assert len(six["confusion_counts"]) == len(ARMS)
    assert len(six["per_region"]) == len(REGIONS)
    assert verdict(result, six, JUDGES, False)["west_east"] == "usable control"
    assert verdict(result, six, JUDGES, True)["west_east"] != "usable control"
    assert verdict(result, six, dict(JUDGES, six=False), False)["six_regions"] == "inconclusive judge"
    x[2, :100, 0] = np.nan
    assert verdict(exp.binary(x), six, JUDGES, False)["west_east"] == "insufficient coverage"


def test_end_to_end_decisions_and_readback():
    n = N_PINS * N_PER_PIN * len(ARMS)
    ids = np.arange(n)
    col = ids % len(ARMS)
    probs = np.where(np.isin(col, W), .91, .08)
    table = np.stack([ids, ids * 0 + 48000, np.ones(n), np.full(n, .7), probs,
                      col % 6, np.full(n, .01), np.full(n, .1), np.full(n, .6)], axis=1)
    ledger = dict(pins=PINS, arms=list(ARMS), per_pin=N_PER_PIN, batch=BATCH,
                  model_hash="model", split_hash="split")
    answer = report(grid(table, ledger), ledger, {"judge_pass": JUDGES, "judges_sha256": "judges"},
                    {"flag": False}, draws=50)
    assert answer["verdict"]["positive_pins"] == 4
    assert answer["calls"]["balanced"] == [1, 1, 1]
    assert answer["background"]["difference_of_separations"] == [1, 1, 1]
    assert answer["six"]["balanced"] == [1, 1, 1]
    json.dumps(answer, allow_nan=False)
    with pytest.raises(AssertionError):
        grid(table[::-1], ledger)


def test_quiet_cut_avoids_burst_shoulders_and_short_gaps():
    y = np.repeat(np.arange(100), HOP)
    loudness = SimpleNamespace(db=np.zeros(100), floor=0)
    piece = gap(y, loudness, [SimpleNamespace(start=25, stop=50)])
    assert len(piece) == 30 * HOP and min(piece) == 70
    assert gap(y, loudness, [SimpleNamespace(start=15, stop=78)]) is None


def test_all_eight_stages_are_checked_after_hash_lookup():
    first = np.arange(40 * K, dtype=np.uint16)
    changed = first.copy()
    changed[7::K] += 1
    index = NgramIndex(K)
    index.build([first])
    assert exact_hits(index, [first], [changed, first, first[:10]], 16) == {1}
    row = per_set(index, [first], [changed, first, first[:10]])["16"]
    assert row["eligible"] == 2 and row["hits"] == 1 and row["rate"] == .5
