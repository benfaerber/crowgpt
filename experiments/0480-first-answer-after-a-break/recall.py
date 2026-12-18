import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0479-one-voice-two-sounds"))
import two_sounds as ts  # isort: skip

from collections import defaultdict

import numpy as np

TIMES = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)


def coding(seq):
    return np.array([int(r.target) for r in seq])


def prediction(seq, t=None):
    return np.array([int(r.wait or (t is not None and r.rt > t)) for r in seq])


def acc(y, t):
    return {
        "n": len(y),
        "right": int((y == t).sum()),
        "targets": int(y.sum()),
        "waits": int(t.sum()),
        "hits": int((y * t).sum()),
        "correct_foils": int(((1 - y) * (1 - t)).sum()),
    }


def summarize(seq):
    y = coding(seq)
    p = prediction(seq)
    # Order as a diagnostic, using the known numbers of targets within type.
    order = np.zeros_like(y)
    result = acc(y, p)
    when = np.array([r.when for r in seq])
    for call in ("SO", "DC"):
        ix = np.array([i for i, w in enumerate(seq) if w.call == call])
        order[ix[np.argsort(when[ix])[len(ix) - y[ix].sum() :]]] = 1
        result[call] = acc(y[ix], p[ix])
    result["order_only"] = acc(y, order)
    result["timeline"] = [acc(y, prediction(seq, h))["right"] for h in TIMES]
    return result


def pairtest(y, a, b, c, draws=99999):
    assert y.shape == a.shape == b.shape == c.shape
    rng = np.random.default_rng(480)
    groups = [np.flatnonzero(c == t) for t in np.unique(c)]
    true = int((y == a).sum() + (y == b).sum())
    dist = []
    for j in range(0, draws, 1000):
        z = np.empty((min(1000, draws - j), len(y)), int)
        for ix in groups:
            z[:, ix] = y[ix][rng.random((len(z), len(ix))).argsort(axis=1)]
        dist.extend(((z == a).sum(1) + (z == b).sum(1)).tolist())
    return {
        "right": true,
        "n": 2 * len(y),
        "null_avg": float(np.mean(dist)),
        "at_least": 1 + sum(n >= true for n in dist),
        "draws_plus_one": 1 + draws,
        "both_wrong": int(((a != y) & (b != y)).sum()),
        "both_right": int(((a == y) & (b == y)).sum()),
        "expected_both_wrong": float(
            sum((a[ix] != y[ix]).sum() * (b[ix] != y[ix]).mean() for ix in groups)
        ),
    }


def extract(rows):
    members = sorted({s.listener for s in rows if s.task == "AllvsAll_28v28"})
    retest = sorted({s.listener for s in rows if s.condition == "MonthLater"})
    reverse = sorted(set(members) - set(retest))
    assert len(retest) == len(reverse) == 2
    groups = defaultdict(list)
    for x in rows:
        if x.listener in members:
            groups[x.listener].append(x)
    assignments = {}
    refresh = {}

    def label(v):
        return v.call, v.speaker

    def check(b):
        y = {}
        for r in groups[b]:
            k = label(r)
            if k in y:
                assert y[k] == r.target
            y[k] = r.target
        return y

    for b in members:
        assignments[b] = check(b)
        refresh[b] = {label(r) for r in groups[b] if r.task == "AllvsAll_4v4"}
    shared = refresh[retest[0]]
    ref = assignments[retest[0]]
    assert len(shared) == 8 and len(ref) == 56
    for b in members:
        assert refresh[b] == shared and assignments[b].keys() == ref.keys()
        assert all((v == ref[k]) == (b in retest) for k, v in assignments[b].items())
    included = sorted(ref.keys() - shared)
    unrestricted = {s for c, s in shared}
    samples = defaultdict(list)
    gaps = []
    for b in retest + reverse:
        first = {}
        last = {}
        fresh = {}
        merged = {}
        seen = set()
        for r in groups[b]:
            k = label(r)
            if r.condition == "None":
                if k not in first:
                    first[k] = r
                if k not in merged and r.task == "AllvsAll_28v28":
                    merged[k] = r
                last[k] = r
                seen.add(r.filename)
            else:
                assert r.filename in seen and r.condition == "MonthLater"
                if k not in fresh:
                    fresh[k] = r
        assert set(first) == set(merged) == set(ref)
        for tag, s in [("initial", first), ("first_mix", merged), ("last", last)]:
            samples[tag].append([s[k] for k in included])
        if b in retest:
            assert set(fresh) == set(ref)
            assert {k for k, v in fresh.items() if v.task == "AllvsAll_4v4"} == shared
            samples["return"].append([fresh[k] for k in included])
            samples["no_shared_voice"].append([fresh[k] for k in included if k[1] not in unrestricted])
            gaps.append(min((fresh[k].when - last[k].when).total_seconds() for k in included) / 86400)
    return samples, gaps


def matches(seq):
    labels = coding(seq)
    p = prediction(seq)
    t = np.array([s.when for s in seq])
    total = np.argsort(np.argsort(t))
    typ = np.array([s.call for s in seq])
    out = {k: [0, 0, 0] for k in ("near", "far", "adjacent")}
    for c in np.unique(typ):
        ix = np.flatnonzero(typ == c)
        ix = ix[np.argsort(t[ix])]
        for i, j in zip(ix[labels[ix] == 1], ix[labels[ix] == 0], strict=True):
            z = "near" if abs(total[i] - total[j]) <= 4 else "far"
            out[z][p[i] - p[j] + 1] += 1
        for i, j in ix.reshape(-1, 2):
            if labels[i] != labels[j]:
                out["adjacent"][1 + (p[i] - p[j]) * (labels[i] - labels[j])] += 1
    return out


def matched_shuffle(a, b, k):
    y = coding(a)
    c = np.array([int(r.call == "SO") for r in a])
    strata = c.copy()
    for seq in (a, b):
        t = np.array([r.when for r in seq])
        for j in [0, 1]:
            ix = np.flatnonzero(c == j)
            segment = k * np.argsort(np.argsort(t[ix])) // len(ix)
            strata[ix] = k * strata[ix] + segment
    stats = pairtest(y, prediction(a), prediction(b), strata)
    stats["movable"] = sum(len(u) for q in np.unique(strata) if len(np.unique(u := y[strata == q])) == 2)
    return stats


def main():
    rows = ts.trials()
    complete, _ = ts.control(rows)
    sets, gaps = extract(rows)
    out = {
        "times": TIMES,
        "shortest_interval_days": gaps,
        "all_in_full_sample": all(s[0].listener in complete for s in sets["initial"]),
    }
    for name, items in sets.items():
        out[name] = [summarize(r) for r in items]
    for name in ("return", "initial", "no_shared_voice", "first_mix", "last"):
        a, b = sets[name][:2]
        y = coding(a)
        assert np.array_equal(y, coding(b))
        out[name + "_comparison"] = pairtest(
            y, prediction(a), prediction(b), np.array([e.call for e in a])
        )
    out["near"] = [matches(seq) for seq in sets["return"]]
    out["strata"] = [matched_shuffle(*sets["return"], k) for k in (2, 3, 4)]
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
