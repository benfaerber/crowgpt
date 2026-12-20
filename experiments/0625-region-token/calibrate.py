"""Fit and validate 0349's judges using only the reserved real recordings."""

import json
import pickle
import sys

import joblib
import numpy as np

from crowgpt.progress import Run
from crowgpt.region import REGIONS, region
from hear import load
from study import EAST, HERE, SPLIT, WEST, WORK, digest, split_info, write

sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))
from fingerprints import Fingerprint  # noqa: E402
from guessing import Scored  # noqa: E402
from hexvoices import Recordings  # noqa: E402
from measure import EMBEDDED, stored  # noqa: E402

JUDGES = WORK / "judges.joblib"
CODEC = WORK.parent / "0624-can-the-codec-carry-a-region" / "parts"
SIDES = ("West", "East")


def targets(names, classes):
    if classes == SIDES:
        return np.array([0 if v in WEST else 1 if v in EAST else -1 for v in names])
    return np.array([REGIONS.index(v) for v in names])


def fit(x, names, classes):
    y = targets(names, classes)
    assert np.isfinite(x).all() and set(y[y >= 0]) == set(range(len(classes)))
    return Fingerprint().fit(x[y >= 0], y[y >= 0])


def chances(model, matrix):
    mask = np.isfinite(matrix).all(1)
    result = np.full((len(matrix), len(model.model.classes_)), np.nan)
    if mask.any():
        result[mask] = model.chances(matrix[mask])
    return result


def metrics(model, matrix, names, people, classes):
    y = targets(names, classes)
    mask = (y >= 0) & np.isfinite(matrix).all(1)
    truth, person = y[mask], people[mask]
    pred = model.chances(matrix[mask]).argmax(1)
    scorer = Scored(truth, person, classes)
    return {
        "n": int(mask.sum()), "people": len(set(person)),
        "balanced": scorer.balanced(pred),
        "confusion_counts": np.bincount(
            truth * len(classes) + pred, minlength=len(classes)**2
        ).reshape(len(classes), len(classes)).tolist(),
    }


def gates(binary, six):
    real, lo, _ = binary["original"]["balanced"]
    return {
        "west_east": (real >= .70 and lo > .60 and binary["five"]["balanced"][0] >= .65
                      and binary["envelope"]["balanced"][0] < .60
                      and binary["redetected"]["balanced"][0] >= .60),
        "six": (six["original"]["balanced"][0] >= .30
                and six["redetected"]["balanced"][0] > 1 / 6),
    }


def main():
    run = Run("0625 judge check", ["split", "fit", "real controls"])
    with run.stage("split") as stage:
        table = Recordings()
        split, features = split_info(), stored(EMBEDDED)
        teach, check = (np.asarray(split[a]) for a in ("teach", "check"))
        raw = load("real")
        assert set(raw["ids"]) <= set(check)
        people = dict(zip(table.ids, table.person))
        names = {i: region(a, b) for i, a, b in zip(table.ids, table.lat, table.lng)}
        assert not {people[i] for i in teach} & {people[i] for i in check}

        def info(ids):
            return np.array([names[i] for i in ids]), np.array([people[i] for i in ids])

        def matrix(ids, name):
            return np.stack([features[i][name] for i in ids])

        versions = {r["id"]: r for p in sorted(CODEC.glob("*.pkl"))
                    for r in pickle.loads(p.read_bytes()) if not r["refused"]}
        cached = np.array([i for i in check if i in versions])
        assert np.array_equal(matrix(cached, "calls"), np.stack([versions[i]["again"] for i in cached]))
        stage.say(f"{len(teach)} training, {len(check)} check, {len(cached)} matched codec controls")
    with run.stage("fit") as stage:
        teachers = info(teach)[0]
        calls = matrix(teach, "calls")
        models = {
            "west_east": fit(calls, teachers, SIDES), "six": fit(calls, teachers, REGIONS),
            "gaps": fit(matrix(teach, "gaps"), teachers, SIDES),
        }
        joblib.dump(models, JUDGES)
        stage.say("Frozen call, six-region and gap judges")
    with run.stage("real controls") as stage:
        result = {
            "split_sha256": digest(SPLIT), "judges_sha256": digest(JUDGES),
            "side_order": SIDES, "region_order": REGIONS,
            "real_bouts": len(raw["ids"]), "real_recordings": len(set(raw["ids"])),
            "with_calls": int((raw["isolated"] > 0).sum()),
            "with_confident_calls": int((raw["crow"] >= .5).sum()),
            "with_gaps": int(np.isfinite(raw["gap_crow"]).sum()),
        }
        versions_to_score = {
            "original": (check, matrix(check, "calls")), "original_gaps": (check, matrix(check, "gaps")),
            "redetected": (raw["ids"], raw["voice"]), "redetected_gaps": (raw["ids"], raw["gap"]),
        }
        for name in ("again", "codec", "five", "envelope"):
            versions_to_score[name] = (cached, np.stack([versions[i][name] for i in cached]))
        for key, classes in (("west_east", SIDES), ("six", REGIONS), ("gaps", SIDES)):
            result[key] = {name: metrics(models[key], mat, *info(ids), classes)
                           for name, (ids, mat) in versions_to_score.items()
                           if key != "gaps" or "gaps" in name}
        result["judge_pass"] = gates(result["west_east"], result["six"])
        write(HERE / "judge.json", result)
        stage.say(str(result["judge_pass"]))
        print(json.dumps({k: {name: v["balanced"] for name, v in result[k].items()}
                          for k in models}, indent=2))
        print(result["judge_pass"])


if __name__ == "__main__":
    main()
