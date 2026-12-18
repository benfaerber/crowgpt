"""Cumulative incidence of a restart from a partner's first subsequent onset."""

from bisect import bisect_left
from dataclasses import dataclass

import numpy as np
import other_pairs as op

pe = op.pe
HALF_SECONDS = np.arange(500, 10001, 500, dtype=int)
SPECS = {
    "main": {},
    "earlier": {"early": True},
    "history": {"history": True},
    "tight": {"tol": 150},
    "wide": {"tol": 600},
    "pulses": {"pulses": True},
    "nominal": {"drop": True},
    "center": {"central": True},
}
SHIFTS = (-60000, -40000, -20000, 20000, 40000, 60000)


@dataclass(frozen=True)
class Trial:
    unit: int
    other: int
    key: int
    anchor: int
    lag: int
    own: int
    alternatives: tuple

    def curve(self):
        other = np.array(self.alternatives, dtype=int)
        return np.stack([self.own < HALF_SECONDS, (other[:, None] < HALF_SECONDS).mean(0)])


def possible(case, tracks, rec, history=False, tol=300, pulses=False, central=False):
    for x in tracks:
        if not (20000 <= abs(x.v.start - case.v.start) <= 300000):
            continue
        if x.v.pulses != case.v.pulses or abs(case.v.duration - x.v.duration) > tol:
            continue
        if history and pe.se.history(x.v) != pe.se.history(case.v):
            continue
        if pulses:
            p = rec.pulse_labels
            if p is None or p[x.v.start] <= 0 or p[x.v.start] != p[case.v.start]:
                continue
        t, e = pe.material(case, x)
        if central and (x.v.start < 90000 or e > 1730000):
            continue
        if t < min(x.next_adult, x.young) and e <= pe.END - 10000:
            yield x


def one(rec, tracks, starts, early=False, drop=False, central=False, **opts):
    if drop and rec.over:
        return

    def delay(c, lag):
        t = c.v.end + lag
        i = bisect_left(starts, t)
        return min(starts[i] - t, 10000) if i < len(starts) else 10000

    for case in tracks:
        if not (0 <= case.lag < 2000 if early else 2000 <= case.lag < 5000):
            continue
        if not case.eligible() or (central and case.v.start < 90000):
            continue
        refs = tuple(delay(x, case.lag) for x in possible(case, tracks, rec, central=central, **opts))
        if refs:
            yield Trial(
                rec.unit, rec.partner, rec.key, case.v.start, case.lag, delay(case, case.lag), refs
            )


def collect(records, specs, stage=None, total=None):
    data = {k: [] for k in specs}
    for j, r in enumerate(records):
        q = pe.risk(r.session)
        for key, opts in specs.items():
            data[key].extend(one(r, *q, **opts))
        if stage and (j % 10 == 0 or j + 1 == total):
            stage.update(j + 1, total)
    return data


def describe(tab):
    left, right = tab
    diff = left - right
    return {
        "observed_five": float(left[9]),
        "control_five": float(right[9]),
        "five": float(diff[9]),
        "observed_ten": float(left[-1]),
        "control_ten": float(right[-1]),
        "ten": float(diff[-1]),
    }


def pool(z, ids, min_n):
    keep = []
    sizes = []
    for k in np.unique(ids):
        who = ids == k
        if int(who.sum()) >= min_n:
            keep.append(z[who].mean(0))
            sizes.append(int(who.sum()))
    return np.array(keep), sizes


def stats(trials, n=10, full=False, omit=False):
    ids = np.array([v.unit for v in trials], int)
    y = np.stack([v.curve() for v in trials])
    blocks, sizes = pool(y, ids, n)
    use = np.isin(ids, [b for b in np.unique(ids) if (ids == b).sum() >= n])
    info = {
        "all_cases": len(y),
        "subjects": len(blocks),
        "included_cases": sum(sizes),
        "recordings": len({r.key for r, b in zip(trials, use) if b}),
        "comparisons": sum(len(t.alternatives) for t, b in zip(trials, use) if b),
    }
    if not sizes:
        return info
    mean = blocks.mean(0)
    values = blocks[:, 0, 9] - blocks[:, 1, 9]
    info.update(**describe(mean), lower=int((values < -1e-12).sum()), higher=int((values > 1e-12).sum()))
    if full:
        info["n"] = sizes
        info["observed"], info["control"] = mean.tolist()
        info["individual_five"] = values.tolist()
        info["individual_ten"] = (blocks[:, 0, -1] - blocks[:, 1, -1]).tolist()
        info["episodes"] = describe(y.mean(0))
        info["any"] = stats(trials, 1)
        info["twenty"] = stats(trials, 20)
    if omit:
        bounds = []
        other = np.array([t.other for t in trials])
        for k in np.union1d(ids, other):
            valid = (ids != k) & (other != k)
            part, _ = pool(y[valid], ids[valid], n)
            if len(part):
                r = describe(part.mean(0))
                bounds.append([r["five"], r["ten"]])
        info["omit_range"] = np.array([np.min(bounds, axis=0), np.max(bounds, axis=0)]).T.tolist()
    return info
