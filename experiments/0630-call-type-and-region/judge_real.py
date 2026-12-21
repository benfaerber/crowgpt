"""Real checks and a frozen human-label type judge, before hearing any draws."""

import json
from collections import Counter, defaultdict

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from crowgpt.calltype import LABELS, human_labels, label_bouts
from crowgpt.progress import Run
from joint import (BASE, BOUTS, FEATURES, HERE, SPLIT, TYPES, WORK,
                   checked_split, digest, human_type, write)
from prepare import BUFFER_KM, Catalogue, Exclusions, Recordings, reserve

HUMAN = TYPES[:4]
JUDGE = WORK / "type.joblib"


def panel(index, split):
    people = Recordings()
    teach, check = reserve(people)
    assert split["teach"] == people.ids[teach].tolist()
    assert split["check"] == people.ids[check].tolist()
    held = np.r_[teach, check]
    reserved = set(people.person[held])
    blocked = Exclusions(people, held)
    owners = defaultdict(set)
    for row in Catalogue().recordings:
        owners[blocked.lookup[row.id]].add(row.person)

    # Account joins extend across dates and other recordings by these people.
    # Require a known buffered site too, and discard ambiguous references.
    keep = set(split["train"]) | set(split["val"])
    used = set()
    for row in index:
        if row["group_key"] in keep:
            rid = row["recording_id"]
            assert not blocked.reasons(row)
            assert not (owners.get(rid, set()) & reserved)
            used.add(rid)
    panel = []
    for i, label in label_bouts(index, human_labels()).items():
        row = index[i]
        rid = row["recording_id"]
        if len(owners[rid]) != 1 or blocked.nearest.get(rid, np.inf) > BUFFER_KM:
            continue
        person, = owners[rid]
        if person not in reserved:
            continue
        assert row["group_key"] not in keep and rid not in used
        assert {"joined_person", "site"} <= blocked.reasons(row)
        panel.append((i, human_type(label), person))
    return panel


def classifier():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced"))


def main():
    run = Run("0630 real judges", ["reserve", "features", "group folds", "freeze"])
    with run.stage("reserve") as stage:
        split = checked_split()
        region = json.loads((BASE / "judge.json").read_text())
        assert region["split_sha256"] == digest(SPLIT)
        assert region["judges_sha256"] == digest(SPLIT.parent / "judges.joblib")
        assert all(region["judge_pass"].values())
        index = [json.loads(s) for s in (BOUTS / "index.jsonl").read_text().splitlines() if s]
        labels = panel(index, split)
        ids, y, owners = map(np.asarray, zip(*labels))
        assert set(y) == set(HUMAN)
        print(len(labels), len(set(owners)), Counter(y), flush=True)
        stage.say(f"{len(labels)} human labels on {len(set(owners))} people")
    with run.stage("features"):
        with np.load(FEATURES) as data:
            assert data["index_hash"] == digest(BOUTS / "index.jsonl")
            loc = np.searchsorted(data["ids"], ids)
            assert np.array_equal(data["ids"][loc], ids)
            x = data["x"][loc]
            teacher = data["labels"][loc]
            assert np.isfinite(x).all()
    with run.stage("group folds") as stage:
        pred = np.empty_like(y)
        hit = np.zeros(len(y), int)
        cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=630)
        folds = []
        for n, (train, test) in enumerate(cv.split(x, y, owners)):
            assert not set(owners[train]) & set(owners[test])
            assert set(y[train]) == set(HUMAN)
            model = classifier().fit(x[train], y[train])
            pred[test] = model.predict(x[test])
            hit[test] += 1
            folds.append({"n": len(test), "people": len(set(owners[test])),
                          "human": dict(Counter(y[test].tolist()))})
            stage.update(n + 1, 4)
        assert (hit == 1).all()
        caw = balanced_accuracy_score(y == HUMAN[0], pred == HUMAN[0])
        four = balanced_accuracy_score(y, pred)
        print("OOF", caw, four)
    with run.stage("freeze") as stage:
        joblib.dump(classifier().fit(x, y), JUDGE)
        report = {
            "split_sha256": digest(SPLIT), "region_judges_sha256": region["judges_sha256"],
            "labels_sha256": digest(LABELS), "features_sha256": digest(FEATURES),
            "type_judge_sha256": digest(JUDGE), "type_order": HUMAN, "n": len(y),
            "people": len(set(owners)), "human": dict(Counter(y.tolist())),
            "people_per_class": {t: len(set(owners[y == t])) for t in HUMAN},
            "folds": folds, "oof_confusion": confusion_matrix(y, pred, labels=HUMAN).tolist(),
            "teacher_order": TYPES,
            "teacher_on_same_bouts": confusion_matrix(y, teacher, labels=TYPES)[:4].tolist(),
            "balanced_caw": float(caw), "balanced_four": float(four),
            "judge_pass": {**region["judge_pass"], "caw": bool(caw >= .65),
                           "four": bool(four >= .40)},
        }
        write(HERE / "judges.json", report)
        stage.say(f"Caw {caw:.1%}, four-way {four:.1%}")


if __name__ == "__main__":
    main()
