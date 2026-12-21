"""A transfer audit, then model development on the first silent-video deck."""

from reviewed import HERE, B, data
from voice_transfer import (
    feature_check,
    hand_models,
    predict,
    primary_input,
    source_models,
    unit,
    video_rows,
)

# isort: split
import numpy as np
from audit import matches
from contacts import analyze
from marked import by, save
from paired import bootstrap, contrasts, units
from scores import base, rank
from seasons import read
from sklearn.metrics import average_precision_score, roc_auc_score


def score(g, models, field="x"):
    x = np.stack([r[field] for r in g])
    pred = {k: m.decision_function(x) for k, m in models.items()}
    return [r | {k: v[i] for k, v in pred.items()} for i, r in enumerate(g)]


def within(g, names, fields, level=False):
    estimates = []
    for h in by(g, *fields).values():
        a = np.array([[r[k] for k in names] for r in h if r["beg"]])
        b = np.array([[r[k] for k in names] for r in h if not r["beg"]])
        if not len(a) or not len(b):
            continue
        diff = a[:, None, :] - b[None, :, :]
        if level:
            diff = diff[np.abs(diff[:, :, names.index("level")]) <= 1]
        else:
            diff = diff.reshape(-1, len(names))
        if not len(diff):
            continue
        estimates.append(
            {
                "who": h[0][fields[0]],
                "n": len(diff),
                "v": np.mean(0.5 + 0.5 * np.sign(diff), 0),
            }
        )
    if not estimates:
        return {"groups": 0}
    x = np.stack(
        [np.mean([r["v"] for r in h], 0) for h in by(estimates, "who").values()]
    )
    return {
        "groups": len(x),
        "cells": len(estimates),
        "pairs": sum(r["n"] for r in estimates),
        "models": {
            k: {"rank": v.mean(), "ci": bootstrap(v), "wins": sum(v > 0.5)}
            for k, v in zip(names, x.T, strict=True)
        },
    }


def segment_test(g, models):
    names = [*models, "level"]
    z = score(g, models)
    calls = [r for r in z if r["crow"]]
    y = [r["beg"] for r in calls]
    return {
        "files": len(by(z, "id")),
        "recordists": len(by(z, "rec")),
        "distinct_patches": len(by(z, "sha")),
        "begs": sum(y),
        "other": len(y) - sum(y),
        "no_crow": len(g) - len(y),
        "beg_files": len(by([r for r in calls if r["beg"]], "id")),
        "within": within(calls, names, ["rec", "id"]),
        "within_1db": within(calls, names, ["rec", "id"], True),
        "same_recordist": within(calls, names, ["rec"]),
        "singles": within(
            [r for r in calls if r["flags"]["crowCount"] == 1], names, ["rec", "id"]
        ),
        "pooled": {
            k: {
                "rank": roc_auc_score(y, [r[k] for r in calls]),
                "ap": average_precision_score(y, [r[k] for r in calls]),
                "rank_vs_background": rank(
                    [r[k] for r in calls if r["beg"]],
                    [r[k] for r in z if not r["crow"]],
                ),
            }
            for k in names
        },
    }


def marked_test(models):
    z = score(base(), models, "loud")
    names = [*models, "level"]
    young = [r for r in z if r["age"] == "juvenile"]
    for t, h in by(z, "territory").items():
        dates = set(by(h, "date"))
        other = [r for r in young if r["territory"] != t and r["date"] not in dates]
        if len(by(other, "beg")) < 2:
            continue
        vals = unit(other).decision_function(np.stack([r["loud"] for r in h]))
        for r, value in zip(h, vals, strict=True):
            r["unit_holdout"] = value
    hold = [r for r in young if "unit_holdout" in r]
    return {
        "day": within(hold, [*names, "unit_holdout"], ["territory", "bird", "date"]),
        "bird": within(hold, [*names, "unit_holdout"], ["territory", "bird"]),
        "adults": within(
            [r for r in z if r["beg"] or r["age"] == "adult"], names, ["territory"]
        ),
    }


def hooded(models):
    z = score(B.features(), models, "loud")
    pairs = matches(z, "beg")
    return {
        "pairs": len(pairs),
        "wins": {
            k: sum(
                np.mean([r[k] for r in a]) > np.mean([r[k] for r in b])
                for a, b in pairs
            )
            for k in [*models, "level"]
        },
    }


def seasonal(models):
    z = score(read(), models)
    y = [r["summer"] for r in z]
    return {
        "summer": sum(y),
        "winter": len(y) - sum(y),
        "models": {
            k: {
                "season_rank": roc_auc_score(y, [r[k] for r in z]),
                "winter_above_zero": np.mean([r[k] > 0 for r in z if not r["summer"]]),
                "summer_above_zero": np.mean([r[k] > 0 for r in z if r["summer"]]),
            }
            for k in models
        },
    }


def explore(z, name):
    v = primary_input(z, name)
    out = {}
    for k, h, m in [
        ("D", [r for r in v if r["kind"] == "D"], False),
        ("D_matched", [r for r in v if r["kind"] == "D"], True),
        ("P", [r for r in v if r["kind"] == "P"], False),
    ]:
        c = contrasts(h, matched=m)
        x = units(c)
        d = x[:, 2, 1]
        auc = x[:, 3, 1]
        out[k] = {
            "wins": np.sum(d > 0),
            "groups": len(x),
            "difference": d.mean(),
            "rank": auc.mean(),
            "ci": bootstrap(auc),
        }
    if name in ("ablated", "reviewed", "display", "equal_display", "young"):
        out["contact"] = {k: v["new"] for k, v in analyze(v).items() if "new" in v}
    return out


def main():
    ref = source_models()
    hand = hand_models()
    models = ref | hand
    g, meta = data()
    h = segment_test(g, ref)
    print(meta, h["within"])
    z = predict(video_rows(), models)
    out = {
        "reviewed": meta,
        "segments": h,
        "transfer_to_marked": marked_test(hand),
        "hooded": hooded(models),
        "seasons": seasonal(models),
        "diagnostic": feature_check(z, ref["new"]),
        "video": {},
    }
    for k in z[0]["pred"]:
        item = explore(z, k)
        print(
            k,
            *[
                (v["wins"], round(v["rank"], 3))
                for key, v in item.items()
                if key != "contact"
            ],
        )
        out["video"][k] = item
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
