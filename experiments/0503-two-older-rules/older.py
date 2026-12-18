import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0501-a-calendar-without-the-voices"))
import untrained_voices as uv  # isort: skip
from dataclasses import dataclass
from datetime import date

import numpy as np

sic = uv.sic
ov = uv.ov
tw = uv.tw
ll = uv.ll
Run = ll.Run


@dataclass
class History:
    lag: np.ndarray
    future: np.ndarray
    food: np.ndarray
    trials: np.ndarray
    boxes: np.ndarray
    day: np.ndarray


def histories(a, sw):
    """Signed distance in days is represented by two nonnegative arrays. Zero means absent."""
    z = np.flatnonzero(a["index"] == 0)
    assert np.array_equal(a["session"][z], np.arange(len(z)))
    b, days, eligible = (a[k][z] for k in ("bird", "day", "disputed"))
    eligible = ~eligible

    def table(q):
        return np.bincount((a["session"] * 11 + a["call"])[q], minlength=len(z) * 11).reshape(-1, 11)

    food = table(a["food"])
    starts = table(a["goal"] == a["call"])
    previous, next_days, earned, attempts = [np.zeros((len(sw.index), 11), int) for _ in range(4)]
    for i, s in enumerate(sw.index):
        same = (sw.bird[i] == b) & eligible
        past = same & (days < days[s])
        after = same & (days > days[s])
        for j in np.flatnonzero(past):
            previous[i, food[j] > 0] = days[s] - days[j]
        for j in np.flatnonzero(after)[::-1]:
            next_days[i, food[j] > 0] = days[j] - days[s]
        earned[i] = food[past].sum(0)
        attempts[i] = starts[past].sum(0)
    assert np.all(previous[np.arange(len(sw.old)), sw.old] == 1)
    assert (food <= starts).all()
    return History(previous, next_days, earned, attempts, a["box"][z[sw.index]], days[sw.index])


def verify(sw, h):
    """Check lag for every cell with a scheduled previous payment against all starts."""
    _, raw = sic.raw()
    audit = np.zeros_like(h.lag)
    for (b, d), trials in sorted(raw.items()):
        day = (d - date(2016, 1, 1)).days
        m = (sw.bird == b) & (h.day > day)
        for tr in trials:
            if not tr.food:
                continue
            assert tr.e.target
            t = tr.e.label
            if t < 0:
                name = tr.e.stem
                short = name.split("-")[-2] if "-" in name else name.split("_")[0].upper()
                t = ll.CLASSES.index("NE" if short == "NC" else short)
            audit[m, t] = h.day[m] - day
    return {
        "entries": int((h.lag > 0).sum()),
        "different": int(((h.lag > 0) & (h.lag != audit)).sum()),
        "additional": int(((h.lag == 0) & (audit > 0)).sum()),
    }, audit


@dataclass
class Contrast:
    i: np.ndarray
    j: np.ndarray
    x: np.ndarray
    y: np.ndarray
    left: np.ndarray
    right: np.ndarray
    dx: np.ndarray
    dy: np.ndarray
    nx: np.ndarray
    ny: np.ndarray

    @property
    def effect(self):
        return (self.left - self.right) / 2


def crossed(p):
    x, y = np.triu_indices(11, 1)
    row, k = np.where(np.isfinite(p.values[:, x]) & np.isfinite(p.values[:, y]))
    x, y = x[k], y[k]

    def read(c, f):
        return np.array([p.matched[h, t][f] for h, t in zip(row, c, strict=True)])

    out = Contrast(
        p.left[row],
        p.right[row],
        x,
        y,
        read(x, "left") - read(y, "left"),
        read(x, "right") - read(y, "right"),
        p.values[row, x],
        p.values[row, y],
        read(x, "n"),
        read(y, "n"),
    )
    assert np.allclose(out.effect, 0.5 * (out.dx - out.dy))
    return out


def four(c, v):
    return np.array([v[c.i, c.x], v[c.i, c.y], v[c.j, c.x], v[c.j, c.y]])


def compare(c, v, min_age=2):
    X, Y, U, V = four(c, v)
    ok = np.minimum.reduce([X, Y, U, V]) >= min_age
    one = np.sign(Y - X)
    two = np.sign(V - U)
    return ok, (one - two) * 0.5 * (one * two < 0)


def win(r):
    return (r > 1e-12).astype(float) + 0.5 * (np.abs(r) <= 1e-12)


def pair_means(dyad, mask, value):
    n = np.bincount(dyad[mask])
    return np.bincount(dyad[mask], weights=value[mask])[n > 0] / n[n > 0]


def summary(c, sw, ok, order):
    keep = ok & (order != 0)
    if not keep.any():
        return {"n": 0}
    i, j = sw.bird[c.i], sw.bird[c.j]
    dyad = np.minimum(i, j) * 12 + np.maximum(i, j)
    target = sw.today[c.i]
    value = order * c.effect
    out = {}
    for name, score in {
        "mean": value,
        "assignment": win(value),
        "both_prefer": (order * c.left > 1e-12) & (order * c.right < -1e-12),
        "both_differences": (order * c.dx > 1e-12) & (order * c.dy < -1e-12),
    }.items():
        vals = pair_means(dyad, keep, score)
        out[name] = float(vals.mean())
        if name == "mean":
            out["positive_pairs"] = int((vals > 1e-12).sum())
            out["pairs"] = len(vals)
    out.update(
        n=int(keep.sum()),
        matched_uses=int((c.nx[keep] + c.ny[keep]).sum()),
        birds=len(np.unique(np.r_[i[keep], j[keep]])),
        tasks=len(np.unique(target[keep])),
        wins=int((value[keep] > 1e-12).sum()),
        ties=int((np.abs(value[keep]) <= 1e-12).sum()),
        all_rows_mean=float(value[keep].mean()),
    )
    return out


def clauses(c, h, sw, audit):
    ok, direction = compare(c, h.lag)
    X, Y, U, V = four(c, h.lag)
    actual = four(c, audit)
    same = np.all(four(c, h.lag) == actual, axis=0)
    family = np.array(ll.FAMILY)
    fx, fy = family[c.x], family[c.y]
    unrelated = np.ones(len(c.x), bool)
    for rule in (sw.today, sw.old):
        for k in (c.i, c.j):
            unrelated &= (fx != family[rule[k]]) & (fy != family[rule[k]])

    def no_more(v):
        a, b, c1, d = four(c, v)
        return ((a - b) * direction <= 0) & ((d - c1) * direction <= 0)

    extra = {
        "different_boxes": h.boxes[c.i] != h.boxes[c.j],
        "same_yesterday": sw.old[c.i] == sw.old[c.j],
        "three_days": np.minimum.reduce([X, Y, U, V]) >= 3,
        "less_food": no_more(h.food),
        "less_training": no_more(h.trials),
        "same_family": fx == fy,
        "unrelated_to_rules": unrelated,
        "all_verified_dates": same,
        "three_common_each": np.minimum(c.nx, c.ny) >= 3,
    }
    tests = {"main": summary(c, sw, ok, direction)}
    tests.update({k: summary(c, sw, ok & v, direction) for k, v in extra.items()})
    yesterday, yd = compare(c, h.lag, 1)
    recent = (np.minimum(X, Y) == 1) & (np.minimum(U, V) == 1)
    tests["yesterday"] = summary(c, sw, yesterday & recent, yd)
    for name, gap in [("future", 1), ("future_later", 2)]:
        good, order = compare(c, h.future, gap)
        not_earned = np.all(four(c, h.lag) == 0, axis=0)
        if gap > 1:
            for k in (c.i, c.j):
                not_earned &= np.minimum(h.future[k, c.x], h.future[k, c.y]) > np.min(
                    np.where(h.future[k] > 0, h.future[k], 9999), axis=1
                )
        tests[name] = summary(c, sw, good & not_earned, order)
        tests[name + "_no_extra"] = summary(c, sw, good & not_earned & (actual == 0).all(0), order)
    for k, ids in [("listener", sw.bird), ("target", sw.today)]:
        tests["drop_" + k] = [
            summary(c, sw, ok & (ids[c.i] != b) & (ids[c.j] != b), direction) for b in np.unique(ids)
        ]
    return tests


def shuffled(c, sw, history, stage, draws=19999):
    ok, order = compare(c, history.lag)
    i, j = sw.bird[c.i[ok]], sw.bird[c.j[ok]]
    x, y, r = c.x[ok], c.y[ok], c.effect[ok]
    dyad = np.minimum(i, j) * 12 + np.maximum(i, j)
    n = 12 * 12
    rng = np.random.default_rng(503)

    def score(direction):
        e = direction * r
        block = dyad + np.arange(len(e))[:, None] * n
        keep = direction != 0
        ix = block[keep]

        def group(vals=None):
            return np.bincount(ix, weights=vals, minlength=len(e) * n).reshape(-1, n)

        count = group()
        total = (count > 0).sum(axis=1)
        assert total.min() > 0
        return np.column_stack(
            [count.sum(1), total]
            + [(group(v[keep]) / np.maximum(count, 1)).sum(1) / total for v in (e, win(e))]
        )

    results = [score(order[None, ok])]
    for k in range(0, draws, 200):
        u = rng.random((min(draws - k, 200), 12, 11))
        left = np.sign(u[:, i, y] - u[:, i, x])
        right = np.sign(u[:, j, y] - u[:, j, x])
        results.append(score((left - right) * 0.5))
        stage.update(min(draws, k + 200), draws)
    z = np.vstack(results)
    return {
        label: {
            "observed": float(v[0]),
            "mean": float(v[1:].mean()),
            "tail": int((v >= v[0] - 1e-10).sum()),
            "n": len(v),
            "quantiles": np.quantile(v[1:], [0.025, 0.5, 0.975]).tolist(),
        }
        for label, v in zip(("comparisons", "pairs", "mean", "assignment"), z.T, strict=True)
    }


def main():
    job = Run("0503 Two older rules", ["history", "match", "shuffle", "controls"])
    with job.stage("history"):
        a = ll.cached()
        f = sic.load()
        sw = ov.calendar(a)
        h = histories(a, sw)
        verification, audit = verify(sw, h)
        q = a["keep"] & a["first"]
        opening = f["opening"]
        mask = q & (opening >= 0)
        voice = uv.restrictions(a, f)["voice"]
    with job.stage("match"):
        cells = tw.collect(a, sw, mask, opening)
        c = crossed(tw.compare(sw, cells))
        tests = clauses(c, h, sw, audit)
        m = tests["main"]
        assert (m["n"], m["pairs"]) == (634, 62)
    with job.stage("shuffle") as st:
        tests["shuffle"] = shuffled(c, sw, h, st)
        for name in ("mean", "assignment"):
            assert abs(m[name] - tests["shuffle"][name]["observed"]) < 1e-12
    with job.stage("controls") as st:
        for num, (name, v, key, limit) in enumerate(
            (
                ("filename", q, a["stem"], 1),
                ("filename_repeats", a["keep"], a["stem"], 1),
                ("opening_repeats", a["keep"] & (opening >= 0), opening, 1),
                ("first_opening", uv.once(a["session"], opening, mask), opening, 1),
                ("voice", mask & voice, opening, 1),
                ("close", mask, opening, 0.1),
            )
        ):
            nc = crossed(tw.compare(sw, tw.collect(a, sw, v, key), limit))
            tests[name] = summary(nc, sw, *compare(nc, h.lag))
            st.update(num + 1, 6)
        tests["dates"] = verification
        tests["passes"] = (
            m["mean"] >= 0.05
            and m["assignment"] >= 0.6
            and all(u["mean"] > 0 for u in tests["drop_listener"])
            and tests["shuffle"]["mean"]["tail"] <= 1000
        )
        (HERE / "results.json").write_text(json.dumps(tests, indent=1, allow_nan=False) + "\n")
    return tests
