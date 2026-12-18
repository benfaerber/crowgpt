"""Count exact identifications per proposed group, matched without reference names."""

from twotimes import SECOND, is_pair  # isort: skip

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from choruses import participants
from match_calls import failure


def mates(g, names):
    i, j = names
    return bool(j in g.partners.get(i, ()))


@dataclass(frozen=True)
class Truth:
    stem: str
    start: int
    end: int
    names: tuple
    protected: bool
    mate: bool

    @property
    def day(self):
        return self.stem[:8]


@dataclass(frozen=True)
class Proposal:
    stem: str
    start: int
    end: int
    names: tuple
    mate: bool
    score: float
    kept: bool

    @property
    def day(self):
        return self.stem[:8]


@dataclass(frozen=True)
class Hit:
    guess: Proposal
    matched: bool
    right: int
    protected: bool
    error: str | None = None

    @property
    def day(self):
        return self.guess.day


def reference(stem, events, g, length):
    prior = 0
    for k, m in enumerate(events):
        following = events[k + 1].start if k + 1 < len(events) else length
        guarded = min(m.start - prior, following - m.end) >= 50000
        prior = max(prior, m.end)
        if is_pair(g, m):
            names = participants(g, m)
            yield Truth(stem, m.start, m.end, names, guarded, mates(g, names))


def propose(g, d, rank, voice, duration):
    n = math.ceil(4 * duration / (3600 * SECOND))
    scores = d["peak"].astype(float).copy()
    if rank != "detection":
        scores *= np.prod(np.sort(d[rank], axis=1)[:, -2:], axis=1)
    names = np.sort(np.argsort(-d[voice], axis=1, kind="stable")[:, :2], axis=1)
    events = []
    for j, k in enumerate(np.argsort(-scores, kind="stable")):
        chosen = tuple(map(int, names[k]))
        events.append(
            Proposal(
                str(d["stem"][k]),
                int(d["start"][k]),
                int(d["end"][k]),
                chosen,
                mates(g, chosen),
                float(scores[k]),
                j < n,
            )
        )
    return events


def compare(events, ref, files):
    lookup = {s: [] for s in files}
    for k, m in enumerate(ref):
        lookup[m.stem].append((k, m))
    taken = set()
    out = []
    for v in sorted(events, key=lambda z: -z.score):
        possible = []
        for k, m in lookup[v.stem]:
            if k in taken or abs(v.start - m.start) > 150000:
                continue
            overlap = min(v.end, m.end) - max(v.start, m.start)
            union = max(v.end, m.end) - min(v.start, m.start)
            if overlap * 2 >= union:
                possible.append((-overlap / union, m.start, k))
        if possible:
            _, _, k = min(possible)
            m = ref[k]
            taken.add(k)
            right = len(set(v.names) & set(m.names))
            out.append(Hit(v, True, right, m.protected))
        else:
            err = failure(v.start, v.end, files[v.stem])
            out.append(Hit(v, False, 0, False, err))
    assert len(taken) == sum(r.matched for r in out)
    return out


def ratio(n, d):
    return n / d if d else None


def totals(calls, ref):
    n = len(calls)
    good = np.array([r.right == 2 for r in calls], bool)
    both = int(good.sum())
    acc = good.cumsum() / np.arange(1, n + 1)
    mates = [r for r in calls if r.guess.mate]
    return {
        "reference": len(ref),
        "n": n,
        "time_match": sum(r.matched for r in calls),
        "both_right": both,
        "one_right_only": sum(r.right == 1 for r in calls),
        "precision": ratio(both, n),
        "recall": ratio(both, len(ref)),
        "average_precision": ratio(float(acc[good].sum()), len(ref)),
        "matched_no_name": sum(r.matched and r.right == 0 for r in calls),
        "mate_ref": sum(t.mate for t in ref),
        "mate_nominated": len(mates),
        "mate_both": sum(r.right == 2 for r in mates),
        "protected_ref": sum(t.protected for t in ref),
        "protected_time": sum(v.protected for v in calls),
        "protected_both": sum(v.protected and v.right == 2 for v in calls),
        "unmatched": dict(Counter(v.error for v in calls if not v.matched)),
    }


def days(ref, calls, dates):
    out = []
    for d in dates:
        t = [m for m in ref if m.day == d]
        s = [k for k in calls if k.guess.kept and k.day == d]
        out.append([len(t), len(s), sum(r.right == 2 for r in s), sum(r.matched for r in s)])
    assert sum(a[0] for a in out) == len(ref)
    assert sum(a[1] for a in out) == sum(r.guess.kept for r in calls)
    return out


def interval(a, b):
    ok = b > 0
    if not ok.any():
        return None
    return {"bounds": np.quantile(a[ok] / b[ok], [0.025, 0.975]).tolist(), "nonempty": int(ok.sum())}


def combine(parts, seed=369):
    ref = [r for truth, _, _ in parts for r in truth]
    calls = sorted([r for _, v, _ in parts for r in v], key=lambda t: -t.guess.score)
    selected = [r for r in calls if r.guess.kept]
    rng = np.random.default_rng(seed)
    draws = np.zeros((20000, 4), dtype=int)
    table = []
    for truth, birds, dates in parts:
        daily = days(truth, birds, dates)
        table.extend(daily)
        n = len(dates)
        draws += rng.multinomial(len(dates), np.full(n, 1 / n), len(draws)) @ np.array(daily)
    d = draws.T
    best = totals(selected, ref)
    best.pop("average_precision")
    return {
        "all": totals(calls, ref),
        "retained": best,
        "date_rows": table,
        "precision_interval": interval(d[2], d[1]),
        "recall_interval": interval(d[2], d[0]),
    }
