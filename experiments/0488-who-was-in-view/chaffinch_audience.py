import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0487-what-the-chaffinch-heard"))
import rain_calls as rc  # isort: skip

from collections import Counter, defaultdict
from itertools import combinations
from math import exp, log, prod

import numpy as np
from scipy.optimize import brentq
from scipy.special import softmax


def conditional(strata, y, x, controls=()):
    """Enumerate allowed response tables via convolution over stratum-level choices."""
    label = np.asarray(strata)
    y = np.asarray(y, dtype=int)
    X = np.stack([*controls, x], axis=1).astype(int)
    if np.any((y < 0) | (y > 1)) or np.any((X < 0) | (X > 1)):
        raise ValueError("Expect indicators")
    observed = tuple(int(k) for k in y @ X)
    goal = np.array(observed[:-1])
    tables = []
    for value in np.unique(label):
        group = np.flatnonzero(label == value)
        u = X[group]
        choices = Counter(
            tuple(int(z) for z in u[list(p)].sum(0))
            for p in combinations(range(len(group)), int(y[group].sum()))
        )
        tables.append(choices)
    tables.sort(key=len)
    ends = [np.array(list(d))[:, :-1] for d in tables]
    low = sum(a.min(0) for a in ends)
    high = sum(a.max(0) for a in ends)
    dp = {(0,) * len(observed): 1}
    for d, z in zip(tables, ends, strict=True):
        low -= z.min(0)
        high -= z.max(0)
        lower = (goal - high).tolist()
        upper = (goal - low).tolist()
        new = defaultdict(int)
        for p, n in dp.items():
            for q, count in d.items():
                t = tuple(a + b for a, b in zip(p, q, strict=True))
                if all(a <= v <= b for a, v, b in zip(lower, t[:-1], upper, strict=True)):
                    new[t] += n * count
        dp = new
    assert all(p[:-1] == observed[:-1] for p in dp)
    hist = {p[-1]: dp[p] for p in sorted(dp)}
    result = describe(hist, observed[-1])
    result.update(
        {
            "rows": len(label),
            "responses": int(y.sum()),
            "exposed": int(np.sum(x)),
            "strata": len(tables),
            "before_controls": prod(sum(d.values()) for d in tables),
        }
    )
    return result


def describe(hist, obs):
    total = sum(hist.values())
    possible = np.array(list(hist))
    weights = np.array([log(v) for v in hist.values()])
    assert obs in hist

    def solve(f):
        return exp(brentq(lambda coef: f(softmax(weights + coef * possible)), -120.0, 120.0))

    bottom = obs == min(possible)
    top = obs == max(possible)
    return {
        "count": total,
        "observed": obs,
        "hist": hist,
        "mean": sum(k * v for k, v in hist.items()) / total,
        "tail": sum(v for k, v in hist.items() if k >= obs) / total,
        "odds": None if top or bottom else solve(lambda p: possible @ p - obs),
        "lo": 0.0 if bottom else solve(lambda p: p[possible >= obs].sum() - 0.025),
        "hi": None if top else solve(lambda p: p[possible <= obs].sum() - 0.025),
    }


def experiment(v, use, cutoff=360, cols=3):
    female = v.female[use, :cols].ravel()
    call = (v.latency[use, :cols].ravel() < cutoff).astype(int)
    group, stim = (a.ravel() for a in np.indices((len(use), cols)))
    controls = [stim == k for k in range(1, cols)]
    return {
        "female": conditional(group, call, female, controls),
        "female_crow": conditional(group, call, female * (stim == 1), [*controls, female]),
    }


def switch(v, cutoff):
    visible = v.female[:, :2]
    where = np.flatnonzero(visible.sum(1) == 1)
    a = visible[where].argmax(1)
    first = v.latency[where, a] < cutoff
    other = v.latency[where, 1 - a] < cutoff
    return {
        "n": len(where),
        "visible": int(first.sum()),
        "other": int(other.sum()),
        "wins": np.bincount(a[first & ~other], minlength=2).tolist(),
        "losses": np.bincount(a[other & ~first], minlength=2).tolist(),
        "both": np.bincount(a[other & first], minlength=2).tolist(),
        "neither": np.bincount(a[~other & ~first], minlength=2).tolist(),
    }


def predator_playback():
    v = rc.load()
    n = len(v.latency)
    all_i = np.arange(n)
    r = {
        "all": experiment(v, all_i),
        "300": experiment(v, all_i, 300),
        "consistent_month": experiment(v, np.flatnonzero(v.calendar_ok)),
        "two_predators": experiment(v, all_i, cols=2),
    }
    drop = []
    for i in all_i:
        x = experiment(v, all_i[all_i != i])
        drop.append(
            {k: {key: t[key] for key in ("observed", "mean", "tail", "count")} for k, t in x.items()}
        )
    r["drop"] = drop
    r["paired"] = {str(t): switch(v, t) for t in (300, 360)}
    return r


def wild():
    rows = rc.read(
        "BehavouralObservation_data.csv",
        "8bd3e4034d173cc6e1f2f80d67e93da84c8dcc44ae01229419155d59f2265b0a",
    )
    assert len(rows) == len({(r["Session_nr"], r["Time_dec_block"]) for r in rows}) == 169
    g = np.array([int(r["Session_nr"]) for r in rows])
    assert len({(r["ID"], r["Session_nr"]) for r in rows}) == len(set(g)) == 40
    assert Counter(Counter(g).values())[4] == 32
    y = np.array([int(r["Rain_call_presence"]) for r in rows])

    def detect(s):
        return np.array([float(r[s + "_YN_proportion"]) > 0 for r in rows], int)

    f, p, m = map(detect, ["Female", "Predator", "Male"])

    def subset(q):
        def test(x, *u):
            return conditional(g[q], y[q], x[q], [k[q] for k in u])

        return {
            "female": test(f, p),
            "female_male": test(f, p, m),
            "predator": test(p, f),
            "joint": test(f * p, f, p),
            "totals": np.bincount((4 * f + 2 * p + y)[q], minlength=8).reshape(2, 2, 2).tolist(),
        }

    return {"all": subset(g >= 0), "four": subset(np.bincount(g)[g] == 4)}


def territory():
    small = rc.read(
        "RCPlayback_summary.csv", "cf97e14150c7ce399343c91aa534201dc969e3166d70648d543151bd0e101001"
    )
    phase = rc.read(
        "RCplayback_perphase.csv", "0371e11bca8f0a5145ffb60c5ee3c77680db2240808ee47bd415fc0e1fc2b28c"
    )
    assert len(small) == 45 and len(phase) == 315
    lookup = defaultdict(list)

    def key(r):
        return r["ID"], r["PB_type"]

    for r in phase:
        lookup[key(r)].append(r)
    assert len(lookup) == len(set(map(key, small))) == 45
    g = np.array([r["ID"] for r in small])
    y = np.array([int(r["Rain_call_YN_during_after"]) for r in small])
    before = np.array([int(r["Rain_call_YN_before"]) for r in small])
    f = np.array([r["Female_YN_total"] == "yes" for r in small], int)
    stim = np.array([r["PB_type"] for r in small])
    fields = [stim == "rain-call", stim == "song"]
    a = []
    for r in small:
        block = lookup[key(r)]
        assert Counter(t["PB_phase"] for t in block) == {"before": 3, "after": 3, "during": 1}
        assert len({t["Female_YN_total"] for t in block}) == 1
        for key2 in ("Distance_initial", "PB_amplitude", "Time_to_playback"):
            assert all(float(r[key2]) == float(t[key2]) for t in block)

        def count(rows, pre):
            return any(int(t["N_rain_call"]) > 0 for t in rows if (t["PB_phase"] == "before") == pre)

        a.append(
            [count(block, False), count(block, True), any(t["Female_YN_total"] == "yes" for t in block)]
        )
    z = np.array(a, int)
    out = {
        "female": conditional(g, y, f, [*fields, before]),
        "pre": conditional(g, before, f, fields),
        "discrepancies": (z != np.stack([y, before, f], axis=1)).sum(0).tolist(),
        "visibility": np.bincount(2 * f + z[:, 2], minlength=4).reshape(2, 2).tolist(),
    }
    if sum(out["discrepancies"]):
        out["rebuilt"] = conditional(g, z[:, 0], z[:, 2], [*fields, z[:, 1]])
        out["rebuilt_pre"] = conditional(g, z[:, 1], z[:, 2], fields)
    return out


def main():
    out = {"playback": predator_playback(), "observation": wild(), "territory": territory()}
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
