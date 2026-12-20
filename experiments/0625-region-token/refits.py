"""How much do the same generated bouts depend on the choice of real teachers?"""

import argparse
import json

import joblib
import numpy as np

from crowgpt.progress import Run
from crowgpt.region import region
from region_contrasts import IW, Experiment, west_contrast
from study import ARMS, HERE, ORIGINAL, REPLICATION, SEED, SPLIT, WORK, digest, split_info, write

# Import 0349's classes through the same path used to calibrate the primary judge.
from calibrate import EMBEDDED, SIDES, Recordings, Scored, fit, stored, targets
from hear import load

N = 500
MODELS = WORK / "refits.joblib"
CHECK = HERE / "real_refits.json"


def spread(values):
    return np.percentile(values, [50, 2.5, 97.5], axis=0).tolist()


def teach():
    """Do not consult the generator or its draws here. Keep every fitted judge."""
    run = Run("0625 resample real teachers", ["people", "fit and check"])
    with run.stage("people") as stage:
        split, table = split_info(), Recordings()
        real = stored(EMBEDDED)
        people = dict(zip(table.ids, table.person))
        places = {i: region(a, b) for i, a, b in zip(table.ids, table.lat, table.lng)}

        def fields(key):
            ids = split[key]
            return (np.stack([real[i]["calls"] for i in ids]), np.array([places[i] for i in ids]),
                    np.array([people[i] for i in ids]))

        x, labels, trainers = fields("teach")
        y, names, checkers = fields("check")
        assert not set(trainers) & set(checkers)
        truth = targets(names, SIDES)
        ok = truth >= 0
        scorer = Scored(truth[ok], checkers[ok], SIDES)
        test = y[ok]
        distinct, index = np.unique(trainers, return_inverse=True)
        size = len(distinct)
        rng = np.random.default_rng(SEED + 1)  # independent of the paired row resamples
        repeats = rng.multinomial(size, np.full(size, 1 / size), size=N)
        stage.say(f"{size} people in the teaching set, {len(test)} real check recordings")
    with run.stage("fit and check") as stage:
        models, scores = [], []
        stage.update(0, N)
        for i, counts in enumerate(repeats, 1):
            rows = np.repeat(np.arange(len(x)), counts[index])
            model = fit(x[rows], labels[rows], SIDES)
            scores.append(scorer.balanced_values(model.chances(test).argmax(1))[0])
            models.append(model)
            if i % 5 == 0:
                stage.update(i, N)
        joblib.dump(models, MODELS)
        result = {"refits": N, "teachers": size, "real_recordings": len(test),
                  "real_balanced_median_and_range": spread(scores),
                  "split_sha256": digest(SPLIT), "models_sha256": digest(MODELS)}
        write(CHECK, result)
        print(result)


def estimates(votes, weights):
    """A different row draw on each pin, shared across requests."""
    hit = np.einsum("pr,pra->pa", weights, np.nan_to_num(votes))
    total = np.einsum("pr,pra->pa", weights, np.isfinite(votes))
    shares = (hit / total).mean(0)
    _, east, delta = west_contrast(shares)
    return .5 + delta / 2, shares[IW] - east


def score(trial=ORIGINAL):
    title = "0625 teacher sensitivity" if trial == ORIGINAL else "0625 replication teacher sensitivity"
    run = Run(title, ["load real refits", "predict"])
    with run.stage("load real refits") as stage:
        check = json.loads(CHECK.read_text())
        assert digest(MODELS) == check["models_sha256"]
        ledger = trial.ledger()
        assert digest(SPLIT) == check["split_sha256"] == ledger["split_hash"]
        models = joblib.load(MODELS)
        assert len(models) == N == check["refits"]
        data = load(trial.kind)
        x = data["voice"][np.argsort(data["ids"])]
        ok = np.isfinite(x).all(1)
        test = x[ok]
        a = Experiment(ledger["pins"], trial.per_pin, draws=N)
        votes = np.full((len(ledger["pins"]), trial.per_pin, len(ARMS)), np.nan)
        assert np.array_equal(np.sort(data["ids"]), np.arange(votes.size))
        stage.say(f"{len(test)} generated bouts, {N} locked refits")
    with run.stage("predict") as stage:
        fixed, paired = [], []
        for i, model in enumerate(models, 1):
            votes.reshape(-1)[ok] = model.chances(test)[:, 0] >= .5
            fixed.append(estimates(votes, a.weights[:, 0]))
            paired.append(estimates(votes, a.weights[:, i]))
            if i % 5 == 0:
                stage.update(i, N)
        result = {"model_sha256": ledger["model_hash"], **check, "scored": len(test),
                  "order": ["median", "p2.5", "p97.5"]}
        for name, scores in (("teachers", fixed), ("teachers_and_draws", paired)):
            balanced, interior = np.array(scores).T
            result[name] = {"balanced": spread(balanced), "interior_minus_east": spread(interior)}
            print(name, result[name])
        write(trial.folder / "refits.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--fit", action="store_true")
    action.add_argument("--replication", action="store_true")
    args = parser.parse_args()
    teach() if args.fit else score(REPLICATION if args.replication else ORIGINAL)
