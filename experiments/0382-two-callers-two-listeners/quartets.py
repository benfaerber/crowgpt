"""Crossed caller and recipient contrasts for wild elephant rumbles."""

import csv
import hashlib
import io
import os
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-elephant-address"
DIGEST = {
    "spectral": "21c95f9237794cdfbb9eee8e2c470fe19b2934cfe1d52555181151a3640d521c",
    "cepstral": "4d652703ebd50ecc827bb7307deb6af7b8f2ee70372c559a854f87cc7779d930",
    "observational": "4a1210130d1b32ba9146e22ebf37951a83f7715e499cdb83617c3a8b46e82951",
}


@dataclass(frozen=True)
class Call:
    ix: int
    caller: str
    receiver: str
    date: str
    context: str
    recorded: str
    certain: bool
    known_context: bool


def table(key):
    (file,) = SOURCE.glob("*" + key + "*.csv")
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST[key]:
        raise ValueError("Unexpected input")
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    index = {v["soundID"]: v for v in rows}
    assert len(rows) == len(index) == 469
    return index


def inputs():
    raw = table("observational")
    ids = sorted(raw)
    calls = []
    for i, k in enumerate(ids):
        r = raw[k]
        assert r["Call_Type"] == "RUM"
        assert r["CallerID"] != r["Elicitor1_ID"] and r["Cert_ID_Elic1_Bin"] == "1"
        calls.append(
            Call(
                i,
                r["CallerID"],
                r["Elicitor1_ID"],
                r["date"],
                r["Context2"],
                r["sound.files"],
                r["Cert_ID_Bin"] == "1",
                r["Cert_Con_Bin"] == "1",
            )
        )
    ok = np.array([v.certain for v in calls])
    assert ok.sum() == 437
    data = {}
    for key, n in [("cepstral", 12), ("spectral", 74)]:
        rows = table(key)
        assert rows.keys() == raw.keys()
        for k in ids:
            for field in ("CallerID", "Elicitor1_ID", "date", "Context2", "Cert_ID_Bin"):
                if rows[k][field] != raw[k][field]:
                    raise ValueError("Misaligned record")
        x = np.array([[float(rows[k][f"V{i + 1}"]) for i in range(n)] for k in ids])
        sd = x[ok].std(0)
        assert (sd > 0).all() and np.isfinite(x).all()
        data[key] = x / sd
    time = np.array([float(raw[k]["end"]) - float(raw[k]["start"]) for k in ids])
    assert (time > 0).all()
    data["duration"] = np.log(time[:, None])
    return calls, data


def crossed(calls, match=True, disjoint=True, same_context=False, within_day=False):
    edges = defaultdict(lambda: defaultdict(list))
    for z in calls:
        edges[z.caller][z.receiver].append(z)
    result = {}
    for a, b in combinations(sorted(edges), 2):
        for x, y in combinations(sorted(edges[a].keys() & edges[b].keys()), 2):
            if len({a, b, x, y}) != 4:
                continue
            trials = []
            for i, j, k, l in product(edges[a][x], edges[a][y], edges[b][x], edges[b][y]):
                if match and (i.context != j.context or k.context != l.context):
                    continue
                if same_context and len({i.context, j.context, k.context, l.context}) != 1:
                    continue
                if disjoint and {i.date, j.date} & {k.date, l.date}:
                    continue
                if within_day and (i.date != j.date or k.date != l.date):
                    continue
                trials.append((i, j, k, l))
            if trials:
                result[a, b, x, y] = trials
    return result


def maximum(keys):
    """Exact maximum number of quartets sharing no animal in either role."""

    def solve(left):
        if not left:
            return 0
        item = left[0]
        return max(1 + solve([v for v in left[1:] if not v & item]), solve(left[1:]))

    return solve(list(map(frozenset, keys)))


def support(groups):
    rows = {z for sets in groups.values() for tr in sets for z in tr}
    return {
        "quartets": len(groups),
        "disjoint_animals": maximum(groups),
        "animals": len({v for key in groups for v in key}),
        "sets": sum(map(len, groups.values())),
        "calls": len(rows),
        "links": len({(z.caller, z.receiver) for z in rows}),
        "dates": len({z.date for z in rows}),
        "contexts": len({z.context for z in rows}),
        "file_labels": len({z.recorded for z in rows}),
    }


def cosine(a, b):
    den = np.linalg.norm(a) * np.linalg.norm(b)
    if den == 0:
        return 0.0
    return float(np.dot(a, b) / den)


def compare(i, j, k, l):
    v = cosine(i - j, k - l)
    return 0.5 + 0.5 * np.sign(v), v


def score(calls, features):
    return {
        k: np.mean([compare(*(x[z.ix] for z in row)) for row in calls], axis=0).tolist()
        for k, x in features.items()
    }


def repeated(calls, match=True):
    pool = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in calls:
        pool[r.caller, r.context if match else "*"][r.receiver][r.date].append(r.ix)
    out = {}
    for key, group in sorted(pool.items()):
        for a, b in combinations(sorted(group), 2):
            aligned = []
            for x, y in product(combinations(sorted(group[a]), 2), combinations(sorted(group[b]), 2)):
                if len(set(x + y)) < 4:
                    continue
                for i, j in [y, y[::-1]]:
                    aligned.append((group[a][x[0]], group[b][i], group[a][x[1]], group[b][j]))
            if aligned:
                out[(*key, a, b)] = aligned
    return out


def repeat_scores(sets, features):
    return {
        k: np.mean([compare(*(x[indices].mean(0) for indices in r)) for r in sets], axis=0).tolist()
        for k, x in features.items()
    }


def summary(rows):
    return {k: np.mean([v[k] for v in rows], axis=0).tolist() for k in rows[0]}
