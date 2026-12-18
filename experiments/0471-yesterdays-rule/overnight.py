import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json
from dataclasses import dataclass

import numpy as np


@dataclass
class Switch:
    index: np.ndarray
    bird: np.ndarray
    old: np.ndarray
    today: np.ndarray
    future: np.ndarray


def calendar(a):
    q = np.flatnonzero(a["index"] == 0)
    assert np.array_equal(a["session"][q], np.arange(len(q)))
    b, g, d, u = [a[k][q] for k in ("bird", "goal", "day", "disputed")]
    adj = (np.diff(d) == 1) & (np.diff(b) == 0) & ~u[:-1] & ~u[1:]
    idx = np.flatnonzero(adj & (np.diff(g) != 0)) + 1
    future = np.full(len(g), -1)
    for j in range(len(g) - 2, -1, -1):
        if adj[j]:
            future[j] = g[j + 1] if g[j] != g[j + 1] else future[j + 1]
    return Switch(idx, b[idx], g[idx - 1], g[idx], future[idx])


def rate(k, n):
    return k / np.maximum(n, 1)


def tables(a, sw, q):
    ids = a["session"] * 11 + a["call"]
    nrows = 11 * (a["session"].max() + 1)
    n = np.bincount(ids[q], minlength=nrows).reshape(-1, 11)[sw.index]
    w = np.bincount(ids[q & ~a["peck"].astype(bool)], minlength=nrows).reshape(-1, 11)[sw.index]
    return w, n


def candidates(w, n, today):
    foil = np.arange(11) != today[:, None]
    num = (w * foil).sum(axis=1, keepdims=True)
    den = (n * foil).sum(axis=1, keepdims=True)
    difference = rate(w, n) - rate(num - w, den - n)
    eligible = foil & (n > 0) & (den > n)
    q = (w + 2 * rate(num, den)) / (n + 2.0)
    # Each row is a switch. Ties count fractionally including an unobserved foil.
    delta = q[:, :, None] - q[:, None, :]
    higher = ((delta < -1e-12) & foil[:, None, :]).sum(axis=-1)
    equal = ((np.abs(delta) <= 1e-12) & foil[:, None, :]).sum(axis=-1)
    return {
        "difference": np.where(eligible, difference, 0.0),
        "eligible": eligible,
        "top": rate((higher == 0) & foil, equal),
        "rank": (10 - higher - (equal + 1) * 0.5) / 9,
        "sole": (higher == 0) & (equal == 1) & foil,
    }


def margins(w, n, today, previous):
    mask = np.arange(11)
    fam = np.array(ll.FAMILY)
    target = mask == today[:, None]
    prior = mask == previous[:, None]
    remaining = ~(target | prior)
    relative = (fam == fam[previous, None]) & remaining
    out = {}
    for name, which in (
        ("old", prior),
        ("other", remaining),
        ("today", target),
        ("relative", relative),
        ("rest", remaining & ~relative),
    ):
        a, m = int(w[which].sum()), int(n[which].sum())
        out[name] = [a, m, float(rate(a, m))]
    return out


def means(x, b):
    n = np.bincount(b)
    return rate(np.bincount(b, weights=x), n)[n > 0]


def report(a, sw, q, use_future=False):
    if use_future:
        k = sw.future >= 0
        sw = Switch(sw.index[k], sw.bird[k], sw.future[k], sw.today[k], sw.old[k])
    w, n = tables(a, sw, q)
    ix = np.arange(len(w)), sw.old
    results = candidates(w, n, sw.today)
    out = {
        "switches": len(w),
        "represented": int(results["eligible"][ix].sum()),
        "counts": margins(w, n, sw.today, sw.old),
    }
    for name in ("difference", "top", "rank", "sole"):
        x = results[name][ix]
        v = means(x, sw.bird)
        out[name] = {"total": float(x.sum()), "mean": float(v.mean()), "by_listener": v.tolist()}
    return out


def random_labels(sw, rng, n):
    x = np.broadcast_to(sw.old, (n, len(sw.old))).copy()
    for target in np.unique(sw.today):
        ix = np.flatnonzero(sw.today == target)
        order = np.argsort(rng.random((n, len(ix))), axis=1)
        x[:, ix] = sw.old[ix][order]
    return x


def permutation(a, sw, q, draws=99999):
    rng = np.random.default_rng(471)
    w, n = tables(a, sw, q)
    z = candidates(w, n, sw.today)
    weight = 1 / np.bincount(sw.bird)[sw.bird] / len(np.unique(sw.bird))
    ix = np.arange(len(n))
    scores = {name: [np.array([z[name][ix, sw.old] @ weight])] for name in ["difference", "top"]}
    for j in range(0, draws, 2000):
        y = random_labels(sw, rng, min(2000, draws - j))
        for name, v in scores.items():
            v.append(z[name][ix, y] @ weight)
    out = {}
    for k, r in scores.items():
        t = np.concatenate(r)
        out[k] = {
            "observed": float(t[0]),
            "n": len(t),
            "at_least": int((t >= t[0] - 1e-12).sum()),
            "p": float((t >= t[0] - 1e-12).mean()),
            "null_mean": float(t[1:].mean()),
            "quantiles": np.quantile(t[1:], [0.025, 0.5, 0.975]).tolist(),
        }
    return out


def masks(a):
    p, idx, g, c, v, food = [a[k] for k in ("session", "index", "goal", "call", "voice", "food")]
    offset = np.flatnonzero(idx == 0)
    no_food = np.cumsum(food) - food
    before = no_food == no_food[offset][p]
    t = ll.group(v)
    codes = (p * 11 + c) * (t.max() + 1) + t
    yesterday = codes - 11 * (t.max() + 1)
    # Exclude every caller on yesterday's targets, for all three classes.
    ids = p * (t.max() + 1) + t
    novel = ~np.isin(ids - (t.max() + 1), ids[g == c]) & ~np.char.startswith(v, "Unknown")
    return before, novel, ~np.isin(yesterday, codes[g == c])


def main():
    a = ll.cached()
    sw = calendar(a)
    k, idx = a["keep"], a["index"]
    first = k & a["first"]
    early = idx < 50
    q = early & first
    before, novel, new_pair = masks(a)
    assert np.all(~novel | new_pair)
    out = {"primary": report(a, sw, q), "test": permutation(a, sw, q), "future": report(a, sw, q, True)}
    for name, v in [
        ("all_accepted", k & early),
        ("whole_day", k),
        ("whole_day_first", first),
        ("after_50", k & ~early),
        ("all_raw", early),
        ("before_food", first & before),
        ("new_source", q & novel),
        ("familiar_source", q & ~novel & ~np.char.startswith(a["voice"], "Unknown")),
        ("first50_before_food", q & before),
    ]:
        out[name] = report(a, sw, v)
    for low, hi in [(0, 10), (10, 25), (25, 50), (50, 100), (100, 200), (200, 1000000)]:
        out[str(low)] = report(a, sw, first & (idx >= low) & (idx < hi))
    for name, r in out["test"].items():
        assert abs(r["observed"] - out["primary"][name]["mean"]) < 1.0e-10
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
