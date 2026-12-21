"""Calibration edges, ledger integrity and the two directions of the joint test."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from cawdex import single
from grid import BATCH, CELLS, N, SEEDS, TOTAL, batches, verify
from joint import PIN, PLACES_ALL, TYPES
from overlap import flagged
from votes import COLUMNS, read_table, write_table

# Older experiments import other directories with their own run.py.
spec = importlib.util.spec_from_file_location("run_0630", Path(__file__).with_name("run.py"))
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


def test_single_requires_one_confident_label():
    assert single(np.array([
        [.6, .49, 0, 0, 0], [.59, 0, 0, 0, 0], [.8, .5, 0, 0, 0],
        [0, .7, 0, 0, 0], [0, 0, 0, 0, .82], [0, 0, .85, .65, .8],
    ])).tolist() == ["alarm call", "unknown", "unknown", "begging", "flight call", "unknown"]


def test_order_and_unpaired_draw_rejected():
    jobs = list(batches())
    assert N == 768 and len(jobs) == len(CELLS) * 12 and TOTAL == 32256
    assert np.array_equal(np.sort(np.concatenate([j[-1] for j in jobs])), np.arange(TOTAL))
    for key, seed, name, place, ids in jobs:
        assert (ids // (len(CELLS) * BATCH) == SEEDS.index(seed)).all()
        assert (ids % len(CELLS) == CELLS.index((name, place))).all()
    job = jobs[0]
    manifest = dict(pin=PIN, split_hash="split", model_hash="model")
    batch = {k: np.array(v) for k, v in manifest.items()}
    batch.update(seed=np.array(job[1]), call=np.array(job[2]), region=np.array(job[3]),
                 ids=job[-1], lengths=np.zeros(BATCH, int), tokens=np.array([], int))
    verify(batch, manifest, job)
    with pytest.raises(AssertionError):
        verify(dict(batch, seed=np.array(SEEDS[1])), manifest, job)
    with pytest.raises(AssertionError):
        verify(dict(batch, ids=job[-1][::-1]), manifest, job)


def artificial(n=100):
    shape = (n, len(TYPES), len(PLACES_ALL))
    raw = {k: np.ones(shape) for k in COLUMNS}
    raw["samples"] *= 24000
    raw["id"] = np.arange(np.prod(shape)).reshape(shape)
    for i, p in enumerate(PLACES_ALL):
        raw["west"][:, :, i] = float(p in ("California", "Interior West"))
        raw["six"][:, :, i] = i if i < 6 else 5
    for i in range(len(TYPES)):
        raw["teacher_vote"][:, i, :] = i
        raw["human_vote"][:, i, :] = min(i, 3)
    return raw


def test_readable_ledger_requires_complete_coverage(tmp_path: Path):
    data = artificial(N)
    table = np.stack([data[k].ravel() for k in COLUMNS], axis=1)
    path = tmp_path / "decisions.csv.gz"
    write_table(table, path)
    assert np.array_equal(read_table(path)["six"], data["six"])
    write_table(table[:-1], path)
    with pytest.raises(AssertionError):
        read_table(path)


def outcome(raw, memo=False):
    return analysis.report(raw, {"judge_pass": {"caw": True}}, {"flag": memo}, draws=50)


def test_fixed_type_and_place_are_separate_gates():
    raw = artificial()
    passed = outcome(raw)
    assert passed["usable_california_caw"]
    assert passed["supplementary_joint_votes"]["hits"] == 100
    assert not outcome(raw, memo=True)["usable_california_caw"]
    raw["human_vote"][:, :, 0] = 0  # A judge always saying caw cannot show type control.
    result = outcome(raw)
    assert not result["usable_california_caw"] and not result["checks"]["caw_lift"]
    assert result["checks"]["california_lift"]
    raw = artificial()
    raw["six"][:, 0, 0] = 1  # The other five regions can carry six-way accuracy.
    result = outcome(raw)
    assert result["checks"]["six"] and not result["checks"]["california_lift"]
    assert not result["usable_california_caw"]


def test_lost_rows_count_against_coverage_even_if_judged_well():
    raw = artificial()
    raw["isolated"][:51, 0, 0] = 0
    raw["west"][:51, 0, 0] = raw["six"][:51, 0, 0] = np.nan
    raw["samples"][:11, 2, 0] = 0
    raw["human_vote"][:11, 2, 0] = raw["teacher_vote"][:11, 2, 0] = np.nan
    results = outcome(raw)
    assert not results["checks"]["type_coverage"]
    assert not results["checks"]["region_coverage"]
    assert results["supplementary_joint_votes"]["hits"] == 49
    json.dumps(results, allow_nan=False)


def test_worker_keeps_first_long_even_if_later_choices_would_score_better():
    raw = artificial(8)
    raw["samples"][[0, 1, 4, 5, 6, 7], 0, 0] = 12000
    raw["six"][2, 0, 0] = 3
    delivered = analysis.first_long(raw, 0, 0)
    assert delivered["groups"] == 2 and delivered["served"] == 1
    assert delivered["type_hits"] == 1 and delivered["both_hits"] == 0
    assert analysis.first_long(raw, 4, 0)["type_hits"] is None
    assert analysis.first_long(raw, 0, -1)["served"] == 2
    assert analysis.first_long(raw, 0, len(PLACES_ALL) - 1)["region_hits"] is None


def test_exact_copy_or_high_coarse_rate_flags_model():
    clean = {"all_codebooks": {"generated": {"16": {"hits": 0}}},
             "supplementary_all_codebooks_16": {"generated_hits": 0},
             "codebook_0": {"generated": {"16": {"rate": .109}},
                            "real": {"16": {"rate": .05}}}}
    assert not flagged(clean)
    clean["codebook_0"]["generated"]["16"]["rate"] = .11
    assert flagged(clean)
    clean["codebook_0"]["generated"]["16"]["rate"] = 0
    clean["supplementary_all_codebooks_16"]["generated_hits"] = 1
    assert flagged(clean)
    clean["supplementary_all_codebooks_16"]["generated_hits"] = 0
    clean["all_codebooks"]["generated"]["16"]["hits"] = 1
    assert flagged(clean)
