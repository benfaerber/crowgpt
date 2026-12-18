"""Compare two listeners whose playback schedules share slots."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0417-one-call-two-answers"),
    str(HERE.parent / "0414-already-calling"),
]
import two_answers as ta  # isort: skip
import prior as pr  # isort: skip

import json
from dataclasses import dataclass
from itertools import combinations, permutations

import numpy as np

pm = pr.d.pm
S = 1_000_000


@dataclass
class Tape:
    sound: np.ndarray
    delay: np.ndarray
    confirm: np.ndarray


def allocate(runs):
    return [
        Tape(
            np.full(len(v.slots), -1, np.int8),
            np.full(len(v.slots), -1, np.int64),
            np.zeros(len(v.slots), bool),
        )
        for v in runs
    ]


def eligible(x, step):
    """Return positions with covered slots, no other sound and no crossing."""
    before, after = int(2 / step), int(0.8 / step)
    i = np.arange(before, len(x["time"]) - after)
    a, b = i - before, i + after
    ok = (x["piece"][a] == x["piece"][b]) & (x["time"][a] // (90 * S) == x["time"][b] // (90 * S))
    confirmed = np.ones(len(i), bool)
    for k in range(-before, after + 1):
        z = i + k
        ok &= x["score"][z] & (x["support"][z] > 0)
        p = x["pred"][z]
        if k:
            ok &= ~p
        confirmed &= (x["detections"][z] == p.astype(int)) & ((x["error"][z] <= pm.MAX_ERROR) == p)
    return i[ok], confirmed[ok]


def format_tape(k, runs, t, s, g):
    x = pm.load(k)
    pos, confirmed = eligible(x, pm.period(k))
    tapes = allocate(runs)
    for r, d in zip(runs, tapes):
        take = x["stripe"][pos] == r.index
        i = pos[take]
        assert np.all(x["segment"][i] == r.segment)
        when = x["time"][i]
        a, b = pm.calibrate(r.time, r.step, r.time.mean())
        origin = pm.marks(r.time, a, b)[0][0]
        slot, error = pm.marks(when / S, a, b)
        z = slot - origin
        m = g == r.segment
        y = t[m & s]
        age = pr.age(y, when)
        response = np.r_[y, 10**15][np.searchsorted(y, when)] - when
        use = (z >= 0) & (z < len(d.sound)) & (error <= pm.MAX_ERROR)
        use &= (age >= 2 * S) & (when >= t[m].min() + 2 * S) & (when + 800000 <= t[m].max())
        j = z[use]
        assert len(np.unique(j)) == len(j)
        d.sound[j] = x["pred"][i[use]]
        d.delay[j] = np.where((response[use] >= 100_000) & (response[use] <= 800_000), response[use], -1)
        d.confirm[j] = confirmed[take][use]
    return tapes


def alignment(a, b):
    """Index matched slots before checking either bird's voice."""
    fits = []
    for left in a:
        for right in b:
            assert left.step == right.step
            fit = pm.candidate(left.slots, np.ones(len(left.slots), bool), right.slots)
            if fit is not None and fit[1] >= 50:
                f, h, lag, start, end, _ = fit
                fits.append((h, f, left.index, right.index, start, end, lag))
    x = [np.ones(len(r.slots), bool) for r in a]
    y = [np.ones(len(r.slots), bool) for r in b]
    out = []
    for _, _, i, j, start, end, lag in sorted(fits, reverse=True):
        k = np.arange(start, end)
        u = k[x[i][k] & y[j][k - lag]]
        v = u - lag
        if len(u):
            x[i][u] = False
            y[j][v] = False
            out.append((i, j, u, v))
    return out


@dataclass
class Pair:
    keys: tuple
    birds: tuple
    total: int
    common: int
    agreement: int
    first: np.ndarray
    second: np.ndarray
    sound: np.ndarray
    confirmed: np.ndarray

    @property
    def joint(self):
        return (self.first >= 0) & (self.second >= 0)


def combine(keys, birds, parts, left, right):
    total = common = agree = 0
    pieces = [np.zeros((4, 0), np.int64)]
    for i, j, u, v in parts:
        a, b = left[i], right[j]
        x, y = a.sound[u], b.sound[v]
        available = (x >= 0) & (y >= 0)
        keep = available & (x == y)
        total += len(u)
        common += int(available.sum())
        agree += int(keep.sum())
        pieces.append(np.stack([a.delay[u], b.delay[v], x, a.confirm[u] & b.confirm[v]])[:, keep])
    data = np.concatenate(pieces, axis=1)
    return Pair(
        keys, birds, total, common, agree, data[0], data[1], data[2].astype(bool), data[3].astype(bool)
    )


def recordings(stage):
    design, ids, paths, _ = pm.sd.load()
    names = sorted({b for _, p in design.values() for b in p})
    success = json.loads((pm.HERE / "results.json").read_text())["sessions"]
    runs = {}
    person = {}
    tapes = {}
    valid = [k for k, v in design.items() if v[0] == "random" and success[str(k)]["pass"]]
    for index, k in enumerate(valid):
        person[k] = names.index(design[k][1][0])
        with np.load(paths[k], allow_pickle=False) as f:
            t, s, g = f["t"], f["side"] == ids[k], f["segment"]
            runs[k] = pm.split(k, t[~s] / S, g[~s])
            tapes[k] = format_tape(k, runs[k], t, s, g)
        stage.update(index + 1, len(valid))
    out = []
    for k, j in combinations(valid, 2):
        if person[k] == person[j] or pm.period(k) != pm.period(j) or k not in pm.donors(j):
            continue
        slots = alignment(runs[k], runs[j])
        out.append(combine((k, j), (person[k], person[j]), slots, tapes[k], tapes[j]))
    return out


def evaluate(pair, ref, p, minimum=10, confirmed=False):
    y = np.stack([pair.first, pair.second])
    m = pair.joint
    if confirmed:
        m &= pair.confirmed
    values = []
    stats = []
    for kind in (False, True):
        use = m & (pair.sound == kind)
        n = int(use.sum())
        if n < minimum:
            return None
        x, z = y[:, use]
        joint, a, b = ta.choose(x, z, p)
        ix = pair.birds
        assigned = ta.paired(x, z, ref)
        score = joint[ix]
        values.append(joint.mean(-1))
        stats.append(
            {
                "n": n,
                "correct": int((score == 1).sum()),
                "ties": int((score == 0.5).sum()),
                "mean": float(score.mean()),
                "one": float(0.5 * (a[ix] + b[ix]).mean()),
                "profile": float(assigned[ix]),
            }
        )
    return np.stack(values), stats


def shuffle(y, ids, orders, exact=False):
    actual = y[np.arange(len(ids)), ids[:, 0], ids[:, 1]].mean()
    scores = np.mean([v[orders[:, i], orders[:, j]] for (i, j), v in zip(ids, y)], axis=0)
    wins = int((scores >= actual - 1e-12).sum())
    return {
        "n": len(orders),
        "value": float(actual),
        "mean": float(scores.mean()),
        "high": wins,
        "p": (wins + int(not exact)) / (len(orders) + int(not exact)),
    }


def strata(pairs):
    # Preserve every period and nominal rate in which each bird appeared.
    profiles = {}
    for pair in pairs:
        for k, bird in zip(pair.keys, pair.birds):
            profiles.setdefault(bird, set()).add((pm.period(k), pm.donors(k)))
    sets = sorted({tuple(sorted(v)) for v in profiles.values()})
    return [sorted(b for b, v in profiles.items() if v == set(k)) for k in sets]


def restricted(groups, n):
    draws = [np.asarray(list(permutations(v))) for v in groups]
    size = int(np.prod([len(t) for t in draws]))
    assert size <= 1_000_000
    out = np.tile(np.arange(n), (size, 1))
    step = 1
    for v, x in zip(groups, draws):
        out[:, v] = x[np.arange(size) // step % len(x)]
        step *= len(x)
    return out


def summary(ref, pairs, width=50, minimum=10, confirmed=False, full=False):
    p = ta.response_table(ref, width)
    records = []
    for trial in pairs:
        w = evaluate(trial, ref, p, minimum, confirmed)
        if w:
            records.append((trial, *w))
    if not records:
        return {"comparisons": 0}
    kept, v, z = zip(*records)
    ids = np.array([x.birds for x in kept])
    y = np.stack(v)
    ix = np.arange(len(y))
    scores = y[ix, :, ids[:, 0], ids[:, 1]]
    people = np.unique(ids)
    out = {
        "comparisons": len(v),
        "birds": len(people),
        "difference": float((scores[:, 1] - scores[:, 0]).mean()),
        "higher": int((scores[:, 1] > scores[:, 0] + 1e-12).sum()),
    }
    for j, key in enumerate(("silence", "sound")):
        n = [r[j]["n"] for r in z]
        out[key] = {
            "n": sum(n),
            "mean": float(scores[:, j].mean()),
            "weighted": float(np.average(scores[:, j], weights=n)),
            "one": float(np.mean([r[j]["one"] for r in z])),
            "profile": sum(r[j]["profile"] for r in z),
        }
    if full:
        rng = np.random.default_rng(418)
        order = np.tile(np.arange(len(ref)), (99999, 1))
        order[:, people] = people[rng.random((len(order), len(people))).argsort(1)]
        groups = strata(kept)
        held = restricted(groups, len(ref))
        out["strata"] = list(map(len, groups))
        out["tests"] = {}
        for label, w in (("difference", y[:, 1] - y[:, 0]), ("sound", y[:, 1]), ("silence", y[:, 0])):
            out["tests"][label] = {
                "all": shuffle(w, ids, order),
                "conditional": shuffle(w, ids, held, True),
            }
        out["omit_bird"] = [
            (scores[~(ids == k).any(1)] @ np.array([-1.0, 1.0])).mean().item() for k in people
        ]
        out["trials"] = [
            {"recordings": x.keys, "listeners": x.birds, "silence": r[0], "sound": r[1]}
            for x, r in zip(kept, z)
        ]
    return out
