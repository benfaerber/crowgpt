"""Estimate acoustic heterogeneity within apparently single and paired calls."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0187-quiet-partner"))
from detect import candidates, train_gate
from exchange import F, both
from extra import candidates as extra_solos
from identity import pair, save
from validation import rule, series

__all__ = ["experiment", "pair", "save"]


def pairs(first):
    names = {r["bird"]: r["sex"] for r in first}
    skip = {
        int(k)
        for d in json.loads(
            (HERE.parent / "0150-when-does-the-partner-enter/cases.json").read_text()
        ).values()
        for k in d
    }
    for r in F.corpus():
        if r["id"] in skip or r["sex"] != "female, male":
            continue
        text = " ".join(r["text"].split(": ")[-1].split())
        birds = sorted(set(re.findall(r'"([^"]+)"', text)))
        if len(birds) != 2 or {names.get(b) for b in birds} != {"male", "female"}:
            continue
        if re.search(
            r"\?|others?|son\b|daughter|chick|offspring|fledgl|juvenile|young|perhaps|probably|family|families|uncertain|neighboring|another|third|background|two pairs|distant",
            text,
            re.IGNORECASE,
        ):
            continue
        if not re.search(
            r"\bduet+\b|^A pair of Hooded crows .*?\) (call|calls|caw|caws)\b|^A (fe)?male Hooded crow .*? and .*?\)? call\b",
            text,
            re.IGNORECASE,
        ):
            continue
        yield r | {"birds": birds}


def setup(other=False, reverse=False):
    first, extra, features = series()
    mixed = [
        r
        for r in pairs(first)
        if (
            set(r["birds"]).isdisjoint(F.PAIR)
            if other
            else set(r["birds"]) == set(F.PAIR)
        )
    ]
    names = {b for r in mixed for b in r["birds"]}
    solo = [r for r in (first + extra if other else extra) if r["bird"] in names]
    days = {r["date"] for r in solo + mixed}
    train = [
        r
        for r in (first + extra if reverse else first)
        if r["date"] not in days
        and (r["bird"] not in F.PAIR if reverse else r["bird"] in F.PAIR)
    ]
    return mixed, solo, train, features


def extract(mixed, solo, train, feat):
    rows = {r["id"]: r for r in list(F.solo()) + list(extra_solos()) + mixed}
    seen = {r["sha"] for r in train}
    model = train_gate(train, feat)
    records = []
    with F.Run("Solo or duet", ["events"]).stage("events") as stage:
        for i, r in enumerate(mixed + solo):
            if (i + 1) % 20 == 0 or i + 1 == len(mixed + solo):
                stage.update(i + 1, len(mixed + solo))
            y = F.load(rows[r["id"]])
            sha = hashlib.sha256(y.tobytes()).hexdigest()
            assert sha not in seen
            seen.add(sha)
            env = F.detect(F.power(y))[0]
            spans = [q for q in candidates(env) if q[1] - q[0] >= 9]
            if len(spans) < 2:
                continue
            x = np.array(both(y, [[s] for s in spans]))
            select = model.predict(x).astype(bool)
            if select.sum() < 2:
                continue
            levels = np.array([env[a:b].max() for a, b in spans])[select]
            times = np.array([a for a, b in spans])[select]
            records.append(
                {
                    "id": r["id"],
                    "date": r["date"],
                    "site": r["site"],
                    "device": r["device"],
                    "duet": "birds" in r,
                    "n": len(levels),
                    "duration": len(y) / 16000,
                    "x": x[select],
                    "times": times,
                    "levels": levels,
                    "birds": r.get("birds", [r.get("bird")]),
                }
            )
    return records


def summarize(data, train, feat):
    samples = []
    f = feat.copy()
    for r in data:
        for i, x in enumerate(r["x"]):
            key = (r["id"], i)
            f[key] = {"spectrum": x}
            samples.append({"id": key})
    scores = rule(train, samples, f, "spectrum")
    pos = 0
    for r in data:
        n = r["n"]
        s = scores[pos : pos + n]
        r["s"] = s
        pos += n
        r["values"] = {
            "voice": s.std(),
            "range": np.ptp(s),
            "ends": abs(s[0] - s[-1]),
            "split": int(s.min() < 0 < s.max()),
            "level": r["levels"].std(),
            "length": r["duration"],
            "spread": np.linalg.norm(r["x"].std(0)),
        }


def metrics(data, fields):
    d = [i for i, r in enumerate(data) if r["duet"]]
    s = [i for i, r in enumerate(data) if not r["duet"]]
    cases = [
        (i, j) for i in d for j in s if all(data[i][k] == data[j][k] for k in fields)
    ]
    if not cases:
        return {"comparisons": 0}
    a, b = np.array(cases).T
    days, idx = np.unique([r["date"] for r in data], return_inverse=True)
    w = np.random.default_rng(188).exponential(size=(2000, len(days)))
    # Every duet has one vote, distributed over the matched solo recordings.
    ids, ix = np.unique(a, return_inverse=True)
    vals = np.array([list(r["values"].values()) for r in data])
    z = 0.5 + 0.5 * np.sign(vals[a] - vals[b])
    num = np.zeros((len(w), z.shape[1]))
    den = np.zeros(len(w))
    for j, i in enumerate(ids):
        select = ix == j
        weight = w[:, idx[b[select]]]
        num += w[:, idx[i], None] * (weight @ z[select] / weight.sum(1, keepdims=True))
        den += w[:, idx[i]]
    points = np.mean([z[ix == j].mean(0) for j in range(len(ids))], 0)
    ci = np.quantile(num / den[:, None], [0.025, 0.975], 0)
    return {
        "comparisons": len(cases),
        "duets": len(ids),
        "duet_days": len(set(idx[a])),
        "solos": len(set(b)),
        "solo_days": len(set(idx[b])),
        "scores": {k: [m, l, h] for k, m, l, h in zip(data[0]["values"], points, *ci)},
    }


def experiment(other=False, reverse=False):
    mixed, solo, train, feat = setup(other, reverse)
    print(
        "series",
        len(mixed),
        len(solo),
        len(train),
        Counter(tuple(r["birds"]) for r in mixed),
        flush=True,
    )
    data = extract(mixed, solo, train, feat)
    summarize(data, train, feat)
    result = {
        "duets": len(mixed),
        "solo": len(solo),
        "train": len(train),
        "pairs": len({tuple(r["birds"]) for r in mixed}),
    }
    for name, cols in [
        ("all", []),
        ("matched", ["n", "site", "device"]),
        ("day", ["n", "site", "device", "date"]),
    ]:
        result[name] = metrics(data, cols)
        print(
            name,
            {k: v for k, v in result[name].items() if k != "scores"},
            {
                k: np.round(v, 3).tolist()
                for k, v in result[name].get("scores", {}).items()
                if k in ("voice", "spread", "level", "length")
            },
        )
    return result
