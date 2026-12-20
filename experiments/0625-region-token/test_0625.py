"""Small tests with known answers, independent of any trained model or archive."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from crowgpt.judge import NgramIndex
from crowgpt.model import Config, CrowGPT, LegalMask
from crowgpt.region import REGIONS
from crowgpt.tokens import Vocabulary
from draw import BATCH, batches, render
from examples import REQUESTS, selected
from memorisation import K, exact_hits, per_set
from run import grid, report, yield_for_four
from region_contrasts import E, W, Experiment, verdict
from study import ARMS, N_PER_PIN, N_PINS, ORIGINAL, REPLICATION
from hear import HOP, gap  # isort: skip (adds 0326 and its own run.py to sys.path)
from teacher import AudioBits, summary

PINS = list("abcd")
JUDGES = {"west_east": True, "six": True}


@torch.inference_mode()
def test_teacher_matches_full_mask_and_excludes_all_prefix_targets_and_eos():
    vocab = Vocabulary(8, ["american-crow"], channels=["mic"], regions=ARMS, n_unit_buckets=5)
    model = CrowGPT(Config(vocab.size, 8, block_size=64, n_layer=1, n_head=2, n_embd=16,
                           prefix_len=vocab.prefix_len)).eval()
    legal = LegalMask(vocab, 64)
    sampler = SimpleNamespace(vocabulary=vocab, model=model, device="cpu", legal=legal)
    p = [vocab.species_token("american-crow"), vocab.channel_token("mic"),
         vocab.region_token("Northeast"), vocab.unit_token(2), vocab.duration_token(1)]
    seq = np.array([*p, *(1024 * (i % 8) + i for i in range(40)), vocab.eos])
    scored = AudioBits(sampler)(seq)
    for index, name in enumerate(ARMS):
        ids = torch.tensor(seq)[None, :]
        ids[0, 2] = vocab.region_token(name)
        x = ids[:, :-1]
        logits, _ = model(x, legal=legal.for_batch(x.shape[1]))
        bits = -logits.log_softmax(-1).gather(-1, ids[:, 1:, None])[0, :, 0] / np.log(2)
        full = bits[len(p)-1:-1].reshape(-1, 8)[:, :5].sum(1)
        assert np.allclose(scored[index], full.numpy(), rtol=1e-6)


def test_teacher_cancels_fixed_label_preference_and_balances_people():
    # Group sizes differ by region and there are many repeated bouts per person.
    rows = [(person, label, np.arange(7, dtype=float))
            for label in range(6) for person in range(10 + label) for _ in range(person + 1)]
    result = summary(rows, draws=100)
    assert np.allclose(result["same_side_vs_opposite"], 0)
    assert np.allclose(result["true_vs_other_named"], 0)
    for _, label, bits in rows:
        bits[label] -= 1
    assert np.allclose(summary(rows, draws=100)["true_vs_other_named"], 1)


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


@pytest.mark.parametrize("trial", [ORIGINAL, REPLICATION])
def test_seed_pairs_and_ids_are_complete(trial):
    arms = {}
    ids = []
    for _, pin, seed, request, rows in batches(PINS, trial):
        ids.extend(rows)
        assert (rows // len(ARMS) // trial.per_pin == PINS.index(pin)).all()
        assert (rows % len(ARMS) == ARMS.index(request)).all()
        arms.setdefault((pin, seed), []).append(request)
    assert sorted(ids) == list(range(trial.per_pin * N_PINS * len(ARMS)))
    assert len(arms) == N_PINS * trial.per_pin // BATCH
    assert all(tuple(a) == ARMS for a in arms.values())
    expected = range(6_250_000, 6_250_032) if trial == ORIGINAL else range(6_260_000, 6_260_128)
    assert sorted({seed for _, seed in arms}) == list(expected)


def test_five_codebooks_keep_the_original_draw_and_pair_the_comparison():
    from five import compare
    from crowgpt.codec import HOP as CODEC_HOP

    codec = SimpleNamespace(unflatten=lambda flat: flat.reshape(-1, 8).T,
                            decode=lambda codes: np.full((1, codes.shape[1] * CODEC_HOP), len(codes)))
    sampler = SimpleNamespace(codec=codec)
    for keep, expected in ((None, 8), (5, 5)):
        empty, sound = render(sampler, [np.array([]), np.arange(8 * 20)], keep)
        assert not len(empty) and np.all(sound == expected)

    values = np.zeros((4, 30, 7))
    values[:, :, W] = 1.
    full = dict(samples=np.ones_like(values), west=values)
    other = dict(full, west=np.zeros_like(values), six=values, crow=np.ones_like(values))
    other["west"][:, :4, W] = np.nan
    result = compare(full, other, Experiment(PINS, 30, 20))
    assert result["both_scored"] == values.size - 4 * 4 * len(W)
    assert result["both_balanced_eight_minus_five"] == [.5, .5, .5]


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


def test_replication_yield_uses_disjoint_groups_and_only_interior_west():
    blank = np.ones((4, 8, 7))
    raw = {"samples": blank * 24000, "crow": blank * .5, "isolated": blank.copy()}
    j = ARMS.index("Interior West")
    raw["samples"][0, :4, j] = 23999
    raw["crow"][1, :, j] = np.nan
    raw["isolated"][2, [0, 1, 2, 4, 5, 6], j] = 0
    raw["crow"][3, :, -1] = 0
    result = yield_for_four(raw, {"pins": PINS})
    assert [(v["eligible"], v["sets_with_one_or_more"]) for v in result.values()] == [
        (4, 1), (0, 0), (2, 2), (8, 2)]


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


def test_fingerprint_import_fit_and_vote_order(tmp_path, monkeypatch):
    # Importing 0349 also loads 0331's scoring.py. Keep that name unambiguous.
    from pathlib import Path
    import joblib
    from study import ROOT, digest

    # 0326 reads this local catalogue configuration at import, even when
    # every feature is synthetic. No archive or database is needed here.
    config = ROOT / "data" / "experiments" / "0326-do-neighbours-sound-alike" / "archives.json"
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == config:
            return json.dumps({"letters": {}, "details": "absent.db"})
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    import run
    import calibrate
    import hear
    from refits import estimates

    y = np.tile(REGIONS, 25)
    train = np.random.default_rng(13).standard_normal((len(y), 80))
    binary = calibrate.fit(train, y, calibrate.SIDES)
    six = calibrate.fit(train, y, REGIONS)
    models = tmp_path / "teachers.joblib"
    joblib.dump({"west_east": binary, "six": six, "gaps": binary}, models)
    token = tmp_path / "split.json"
    token.write_text("{}")
    monkeypatch.setattr(run, "SPLIT", token)
    monkeypatch.setattr(calibrate, "JUDGES", models)
    ids = np.arange(N_PINS * 4 * len(ARMS))[::-1]
    values = train[ids]
    data = dict(ids=ids, lengths=ids * 320, isolated=ids * 0 + 1, crow=ids * 0. + .8,
                gap_crow=ids * 0., voice=values, gap=values)
    monkeypatch.setattr(hear, "load", lambda kind: data)
    judge = {"split_sha256": digest(token), "judges_sha256": digest(models)}
    table = run.predict(judge, {"split_hash": digest(token), "per_pin": 4})
    path = tmp_path / "decisions.csv.gz"
    run.save_decisions(table, path)
    assert np.array_equal(table, np.loadtxt(path, delimiter=",", skiprows=1))
    assert np.allclose(table[:, 4], binary.chances(values)[::-1, 0])
    assert np.array_equal(table[:, 5], six.chances(values)[::-1].argmax(1))
    votes = run.votes(table[:, 4]).reshape(N_PINS, 4, -1)
    weights = np.ones((N_PINS, 4))
    ref = Experiment(PINS, 4, 16).binary(votes)
    assert estimates(votes, weights) == pytest.approx((ref["balanced"][0], ref["interior_minus_east"][0]))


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
