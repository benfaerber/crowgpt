"""Make blind time-and-name proposals. During evaluation match once per reference."""

from scenes import OUT, STEP, SECOND  # isort: skip

from bisect import bisect_left, bisect_right, insort
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from candidates import archive, dest, read_single
from choruses import participants
from scipy.ndimage import maximum_filter1d
from scipy.signal import find_peaks

RADIUS = 150000
SUPPRESS = 250000
HOPS = SECOND // STEP
FLOOR = 0.05


@dataclass(frozen=True)
class Item:
    when: int
    names: tuple
    score: float = 0.0
    kind: str = ""


def actual(g, marks):
    """Two mark types. No ordering of voices inside an overlap."""
    individual = []
    joined = []
    for m in marks:
        if m.call and m.name in g.names:
            individual.append(Item(m.start, (g.names.index(m.name),), kind="separate"))
        if m.end - m.start <= SECOND and len(ids := participants(g, m)) == 2:
            joined.append(Item(m.start, ids, kind="overlap"))
    both = list(joined)
    for k, a in enumerate(individual):
        for j in range(k + 1, len(individual)):
            b = individual[j]
            if b.when - a.when > SECOND:
                break
            if a.names != b.names:
                both.append(Item(a.when, tuple(sorted(a.names + b.names)), kind="separate"))
    one = list(individual)
    one.extend(Item(m.when, (n,), kind="overlap") for m in joined for n in m.names)
    return one, both


def peaks(track, floor=FLOOR):
    hit = np.zeros_like(track)
    for j, v in enumerate(track.T):
        ids = find_peaks(np.r_[0.0, v, 0.0], height=floor, distance=6)[0] - 1
        hit[ids, j] = v[ids]
    return hit


def suppress(proposals, delay=SUPPRESS):
    chosen = []
    when = []
    for raw in sorted(proposals, key=lambda e: (-e.score, e.when, e.names)):
        a = bisect_left(when, raw.when - delay)
        if a < len(when) and when[a] <= raw.when + delay:
            continue
        insort(when, raw.when)
        chosen.append(raw)
    return chosen


def dyads(hit):
    """Every combination within 1 s. Only the best can survive at one start."""
    assert HOPS % 2 == 0 and HOPS * STEP == SECOND
    future = maximum_filter1d(hit, size=HOPS + 1, axis=0, origin=-(HOPS // 2), mode="constant", cval=0.0)
    idx, names = np.nonzero(hit)
    if not len(idx):
        return []
    usable = future[idx]
    rows = np.arange(len(names))
    usable[rows, names] = 0
    other = np.argmax(usable, axis=1)
    v = hit[idx, names].astype(float) * usable[rows, other].astype(float)
    return [
        Item(int(i) * STEP + STEP // 2, tuple(sorted((int(a), int(b)))), float(weight))
        for i, a, b, weight in zip(idx, names, other, v, strict=True)
        if weight > 0
    ]


def read_track(batch, method, stem):
    return np.load(OUT / batch.dest.name / method / (stem + ".npy"), allow_pickle=False)


def predict(track):
    hit = peaks(track)
    i, j = np.nonzero(hit)
    one = [
        Item(int(a) * STEP + STEP // 2, (int(b),), float(hit[a, b])) for a, b in zip(i, j, strict=True)
    ]
    return one, suppress(dyads(hit))


def baseline(batch, year):
    """Use unchanged 0374 weights for the permitted names and groups."""
    one = defaultdict(dict)
    both = defaultdict(list)
    solo = read_single(batch, year)
    group = archive(batch.dest / f"blind-{year}.npz")
    first, second = solo["pairs"][:2].astype(int)
    for branch in ("single", "change", "overlap"):
        table = archive(dest(batch) / f"{branch}-{year}.npz")
        if branch == "single":
            time = solo["start"]
        elif branch == "change":
            time = np.minimum(solo["start"][first], solo["start"][second])
        else:
            time = group["start"]
        for i, event in enumerate(table["event"]):
            a = int(table["first"][i])
            stem = str(table["stem"][i])
            weight = float(table["weight"][i])
            start = int(time[event])
            if branch == "single":
                names = (a,)
            else:
                names = tuple(sorted((a, int(table["second"][i]))))
                assert names[0] != names[1]
                both[stem].append(Item(start, names, weight))
            if branch != "change":
                for who in names:
                    key = branch, event, who
                    if key not in one[stem] or weight > one[stem][key].score:
                        one[stem][key] = Item(start, (who,), weight)
    return {
        s: (list(one[s].values()), suppress(both[s])) for s in batch.stems if s.startswith(str(year))
    }


def match(guesses, ref, ignore_names=False):
    lookup = defaultdict(list)
    for i, item in enumerate(ref):
        lookup[() if ignore_names else item.names].append((item.when, i))
    for bucket in lookup.values():
        bucket.sort()
    result = []
    used = set()
    for g in guesses:
        bucket = lookup[() if ignore_names else g.names]
        a = bisect_left(bucket, (g.when - RADIUS, -1))
        b = bisect_right(bucket, (g.when + RADIUS, len(ref)))
        options = [(abs(t - g.when), t, k) for t, k in bucket[a:b] if k not in used]
        if options:
            k = min(options)[-1]
            used.add(k)
            result.append(ref[k].kind)
        else:
            result.append("")
    return result


def audit(proposals, ref, g):
    z = sorted(proposals, key=lambda e: (-e.score, e.when, e.names))
    which = match(z, ref)
    timing = match(z, ref, ignore_names=True)
    partners = g.partners
    return {
        "when": np.array([r.when for r in z], np.int64),
        "names": np.array([r.names for r in z], np.int16),
        "score": np.array([r.score for r in z], float),
        "right": np.array([bool(s) for s in which], bool),
        "group": np.array([s == "overlap" for s in which], bool),
        "time": np.array([bool(v) for v in timing], bool),
        "mate": np.array(
            [len(r.names) == 2 and r.names[1] in partners.get(r.names[0], ()) for r in z], bool
        ),
    }
