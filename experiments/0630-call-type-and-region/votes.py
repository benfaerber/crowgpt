"""Turn blind embeddings into a small replayable table of synthetic decisions."""

import gzip
import io
import json

import numpy as np

from grid import N, TOTAL
from joint import HERE, PLACES_ALL, TYPES, digest

TABLE = HERE / "decisions.csv.gz"
COLUMNS = ("id", "samples", "isolated", "crow", "west", "six", "gap_crow",
           "west_gap", "gap_model", "bout_crow", "human_vote", "caw_probability",
           "teacher_vote", "teacher_caw", "teacher_begging", "teacher_rattle", "teacher_song",
           "teacher_flight")


def classify(x, model, teacher):
    from cawdex import single

    keep = np.isfinite(x).all(1)
    vote = np.full(len(x), np.nan)
    pr = np.full(len(x), np.nan)
    votes = np.full(len(x), np.nan)
    scores = np.full((len(x), len(TYPES) - 1), np.nan)
    assert set(model.classes_) == set(TYPES[:4])
    if keep.any():
        pred = model.predict_proba(x[keep])
        mapping = [TYPES.index(label) for label in model.classes_]
        vote[keep] = np.take(mapping, pred.argmax(1))
        pr[keep] = pred[:, mapping.index(0)]
        scores[keep] = teacher.predict_proba(x[keep])
        votes[keep] = [TYPES.index(name) for name in single(scores[keep])]
    return vote, pr, votes, *scores.T


def predict(judges):
    import joblib
    from cawdex import head
    from calibrate import JUDGES, chances
    from hear_joint import load
    from joint import HEAD, WORK

    labels = json.loads((HERE / "labels.json").read_text())
    assert digest(HEAD) == labels["head_sha256"]
    assert labels["features_sha256"] == judges["features_sha256"]
    assert labels["labels_sha256"] == judges["labels_sha256"]
    assert digest(JUDGES) == judges["region_judges_sha256"]
    assert digest(WORK / "type.joblib") == judges["type_judge_sha256"]
    region = joblib.load(JUDGES)
    human = joblib.load(WORK / "type.joblib")
    raw = load()
    six = chances(region["six"], raw["voice"])
    return np.stack([
        raw["ids"], raw["samples"], raw["isolated"], raw["crow"],
        chances(region["west_east"], raw["voice"])[:, 0],
        np.where(np.isfinite(six[:, 0]), six.argmax(1), np.nan),
        raw["gap_crow"], chances(region["west_east"], raw["gap"])[:, 0],
        chances(region["gaps"], raw["gap"])[:, 0], raw["bout_crow"],
        *classify(raw["whole"], human, head()),
    ], axis=1)[np.argsort(raw["ids"])]


def write_table(rows, path=TABLE):
    out = io.StringIO()
    np.savetxt(out, rows, delimiter=",", fmt="%.17g", header=",".join(COLUMNS), comments="")
    path.write_bytes(gzip.compress(out.getvalue().encode(), mtime=0))


def read_table(path=TABLE):
    with gzip.open(path, "rt") as f:
        assert f.readline().rstrip().split(",") == list(COLUMNS)
        rows = np.loadtxt(f, delimiter=",")
    assert rows.shape == (TOTAL, len(COLUMNS))
    assert np.array_equal(rows[:, 0], np.arange(TOTAL))
    data = {k: rows[:, i].reshape(N, len(TYPES), len(PLACES_ALL)) for i, k in enumerate(COLUMNS)}
    assert np.array_equal(data["isolated"] > 0, np.isfinite(data["west"]))
    assert np.array_equal(data["isolated"] > 0, np.isfinite(data["six"]))
    assert np.array_equal(np.isfinite(data["gap_model"]), np.isfinite(data["west_gap"]))
    for k in ("human_vote", "teacher_vote", "bout_crow"):
        assert np.array_equal(data["samples"] > 0, np.isfinite(data[k]))
    return data
