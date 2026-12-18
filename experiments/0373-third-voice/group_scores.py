"""Keep trials on the same date together for both uncertainty calculations."""

from larger import hits, qualified, winners  # isort: skip

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

import numpy as np
from rooks import SECOND

N_SHUFFLE = 19999
N_BOOT = 20000


def calendar(rng, dates, n=N_BOOT):
    """Columns index dates in the order supplied. Resample separately by colony."""
    rows = np.zeros((n, len(dates)), dtype=int)
    group = np.array([s[:4] for s in dates])
    for value in sorted(set(group)):
        keep = group == value
        size = int(keep.sum())
        rows[:, keep] = rng.multinomial(size, np.ones(size) / size, size=n)
    return rows


def ci(a):
    return np.quantile(a, [0.025, 0.975]).tolist()


def tail(value, null):
    return float((1 + (null >= value - 1e-12).sum()) / (len(null) + 1))


def matches(data, index):
    """Rows of predictions × columns of three-bird marks in a single day."""
    ref = data["names"][index]
    idx = winners(data["mixed"][index], 3)
    assert np.all(ref.sum(1) == 3)
    return ref[:, idx].all(axis=-1).T


def permute(a, rng, n=N_SHUFFLE):
    size = len(a)
    result = np.empty(n)
    for start in range(0, n, 1000):
        end = min(n, start + 1000)
        perm = rng.random((end - start, size)).argsort(1)
        result[start:end] = a[np.arange(size), perm].mean(1)
    return result


def tally(values):
    """Reported for every size present using the true count, without date weighting."""
    counts = defaultdict(list)
    for data in values:
        size = data["names"].sum(1)
        for k in sorted(set(size)):
            counts[int(k)].append(
                np.stack([hits(data, mode, k)[size == k] for mode in ("mixed", "alone")])
            )
    out = {}
    for k, parts in counts.items():
        seen = np.concatenate(parts, axis=1)
        out[k] = {"events": seen.shape[1]}
        for mode, a in zip(("mixed", "alone"), seen, strict=True):
            out[k][mode] = {"all_correct": int((a == k).sum()), "mean_recall": float(a.mean() / k)}
    return out


def identify(values, rng, subset="all", simulations=True):
    days, rows, lengths, nulls = [], [], [], []
    for data in values:
        size = data["names"].sum(1)
        eligible = size == 3
        if subset == "guard":
            eligible &= data["margin"] >= 50000
        elif subset == "qualified":
            eligible &= qualified(data)
        dates = np.array([s[:8] for s in data["stem"]])
        mixed = hits(data, "mixed", 3)
        alone = hits(data, "alone", 3)
        for day in sorted(set(dates[eligible])):
            take = np.flatnonzero((dates == day) & eligible)
            a = matches(data, take)
            np.testing.assert_array_equal(a.diagonal(), mixed[take] == 3)
            days.append(day)
            lengths.append(len(take))
            rows.append(
                [a.diagonal().mean(), a.mean(), (alone[take] == 3).mean(), (mixed[take] >= 2).mean()]
            )
            if simulations:
                nulls.append(permute(a, rng))
    if not days:
        return {"events": 0, "dates": 0}
    assert len(days) == len(set(days))
    t = np.asarray(rows)
    weights = np.array(lengths)
    exact, ref, single, two = t.mean(axis=0).tolist()
    result = {
        "events": sum(lengths),
        "dates": len(days),
        "exact": exact,
        "shuffle": ref,
        "excess": exact - ref,
        "solo": single,
        "at_least_two": two,
        "exact_count": round(weights @ t[:, 0]),
        "solo_count": round(weights @ t[:, 2]),
        "two_count": round(weights @ t[:, 3]),
        "informative_dates": int((t[:, 1] != t[:, 0]).sum()),
    }
    if simulations:
        draws = calendar(rng, days) / len(days)
        result.update(
            p=tail(exact, np.mean(nulls, axis=0)),
            ci=ci(draws @ t[:, 0]),
            excess_ci=ci(draws @ (t[:, 0] - t[:, 1])),
        )
    return result


@dataclass(frozen=True)
class Contrast:
    stem: str
    pair: tuple
    first: int
    second: int
    metrics: tuple
    guarded: bool
    separated: bool


def win(x, y):
    return float(x > y) + float(x == y) / 2


def extra(data, i, j, common, visitor):
    """i is the triple. j is the pair. Exclude just the common two names."""
    length = data["end"] - data["start"]
    if max(length[i], length[j]) * 4 > min(length[i], length[j]) * 5:
        return None
    x, y = data["mixed"][[i, j]].copy()
    third = win(np.sort(x)[-3], np.sort(y)[-3])
    x[list(common)] = y[list(common)] = -np.inf
    return win(x.max(), y.max()), win(length[i], length[j]), third, float(x.argmax() == visitor)


def contrasts(data, swap=False):
    sets = [frozenset(np.flatnonzero(r)) for r in data["names"]]
    for stem in sorted(set(data["stem"])):
        ids = np.flatnonzero(data["stem"] == stem)
        for i, j in combinations(ids, 2):
            if len(sets[i]) < len(sets[j]):
                i, j = j, i
            if len(sets[i]) != 3 or len(sets[j]) != (3 if swap else 2):
                continue
            common = tuple(sorted(sets[i] & sets[j]))
            if len(common) != 2:
                continue
            (a,) = sets[i] - sets[j]
            if swap:
                (b,) = sets[j] - sets[i]
                x, y = data["mixed"][[i, j]].astype(float)
                metrics = (win(x[a] - x[b], y[a] - y[b]),)
            else:
                metrics = extra(data, i, j, common, a)
                if metrics is None:
                    continue
            margin = min(data["margin"][i], data["margin"][j])
            gap = max(data["start"][i], data["start"][j]) - min(data["end"][i], data["end"][j])
            yield Contrast(
                str(stem), common, int(i), int(j), metrics, margin >= 50000, gap >= 5 * SECOND
            )


def reduce_files(rows):
    """Equal contrasts per file and common pair, then equal files per pair."""
    parts = defaultdict(list)
    for r in rows:
        parts[(r.stem, r.pair)].append(r.metrics)
    dates = sorted({s[:8] for s, _ in parts})
    pairs = sorted({(s[:4], ps) for s, ps in parts})
    count = np.zeros((len(dates), len(pairs)))
    totals = np.zeros((*count.shape, len(rows[0].metrics)))
    for (s, ps), scores in parts.items():
        pos = dates.index(s[:8]), pairs.index((s[:4], ps))
        count[pos] += 1
        totals[pos] += np.mean(scores, axis=0)
    return dates, count, totals


def rescore(count, total, draws):
    """A pair absent in a bootstrap has zero weight in that bootstrap."""
    present = draws @ count
    sums = draws @ total
    means = np.divide(sums, present, out=np.zeros_like(sums), where=present > 0)
    return means.sum(axis=1) / (present > 0).sum(axis=1)


def score(rows, rng, simulations=True):
    if not rows:
        return {"contrasts": 0, "dates": 0}
    dates, count, total = reduce_files(rows)
    per = total.sum(0) / count.sum(0)[:, None]
    seen = per.mean(0)
    result = {
        "contrasts": len(rows),
        "dates": len(dates),
        "pairs": count.shape[1],
        "files": len({r.stem for r in rows}),
        "distinct_events": len({(r.stem, k) for r in rows for k in [r.first, r.second]}),
        "wins": sum(r.metrics[0] == 1 for r in rows),
        "ties": sum(r.metrics[0] == 0.5 for r in rows),
        "above_half": int((per[:, 0] > 0.5).sum()),
        "rate": float(seen[0]),
    }
    if len(seen) > 1:
        result.update(duration=float(seen[1]), unconditional=float(seen[2]), visitor=float(seen[3]))
    if simulations:
        contribution = ((total[:, :, 0] - 0.5 * count) / count.sum(0)).mean(axis=1)
        np.testing.assert_allclose(contribution.sum(), seen[0] - 0.5, atol=1e-12)
        null = rng.choice([-1, 1], size=(N_SHUFFLE, len(dates))) @ contribution
        draws = calendar(rng, dates)
        result.update(p=tail(seen[0] - 0.5, null), ci=ci(rescore(count, total[:, :, 0], draws)))
    return result


def holm(p):
    order = np.argsort(p)
    adjusted = np.maximum.accumulate(np.asarray(p)[order] * np.arange(len(p), 0, -1))
    return np.minimum(1, adjusted)[np.argsort(order)].tolist()
