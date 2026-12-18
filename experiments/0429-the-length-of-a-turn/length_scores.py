"""Calculate all paired differences with and without repeated episodes."""

from collections import Counter, defaultdict

import length_pairs as p
import numpy as np


def matched(inputs, **opts):
    for e in inputs:
        if len(e.x) < 2:
            continue
        i, j = p.pairs(e.x, **opts)
        if len(i):
            yield e, i, j


def totals(blocks):
    count = Counter()
    for e, i, _ in blocks:
        count[e.subject] += len(i)
    return count


def summarize(blocks, minimum=10, detail=False):
    by = defaultdict(list)
    pieces = Counter()
    for e, i, j in blocks:
        by[e.subject].append(p.outcomes(e.x, i, j))
        pieces[e.subject] += len(np.unique(np.r_[i, j]))
    pooled = {s: np.concatenate(v) for s, v in by.items() if sum(map(len, v)) >= minimum}
    info = {
        "units": len(pooled),
        "pairs": sum(map(len, pooled.values())),
        "episodes": sum(pieces[s] for s in pooled),
        "files": len({e.file for e, *_ in blocks if e.subject in pooled}),
        "sizes": [len(v) for v in pooled.values()],
    }
    for col, k in enumerate(p.KEYS):
        if not detail and k not in (
            "five",
            "ten",
            "duration_ms",
            "lag_ms",
            "time_s",
            "capped_ms",
            "after_long_end",
        ):
            continue
        line = []
        count = 0
        for group in pooled.values():
            vals = group[np.isfinite(group[:, 0, col]), :, col]
            if len(vals):
                line.append(vals.mean(0))
                count += len(vals)
        if not count:
            continue
        y = np.array(line)
        a, b = y.mean(0)
        delta = y[:, 0] - y[:, 1]
        info[k] = {"long": float(a), "short": float(b), "change": float(a - b)}
        if k == "after_long_end":
            info[k].update(pairs=count, units=len(y))
        if k in ("five", "ten", "capped_ms", "after_long_end"):
            info[k].update(lower=int((delta < -1e-12).sum()), higher=int((delta > 1e-12).sum()))
            if detail:
                info[k]["by_unit"] = delta.tolist()
    return info


def permute(blocks, n=9999, minimum=10):
    tot = totals(blocks)
    units = sum(c >= minimum for c in tot.values())
    if not units:
        return None
    obs = 0.0
    rng = np.random.default_rng(429)
    null = np.zeros(n)
    for e, i, j in blocks:
        if tot[e.subject] < minimum:
            continue
        # A single episode can serve in many pairs. Give that episode one
        # response time in each reassignment and preserve its signed weight.
        w = np.bincount(i, minlength=len(e.x)) - np.bincount(j, minlength=len(e.x))
        weights = w / (units * tot[e.subject])
        hit = (e.x[:, p.D] < 5000).astype(float)
        obs += weights @ hit
        fake = rng.permuted(np.broadcast_to(hit, (n, len(hit))), axis=1)
        null += fake @ weights
    return {
        "observed": float(obs),
        "mean": float(null.mean()),
        "central": np.quantile(null, [0.025, 0.975]).tolist(),
        "draws": n,
        "p_lower": float((1 + np.sum(null <= obs + 1e-12)) / (n + 1)),
    }


def score(events, placebo=False):
    data = {}
    for key, opt in p.SPECS.items():
        if placebo and key != "main" and not key.startswith("post_"):
            continue
        q = list(matched(events, **opt))
        data[key] = v = summarize(q, 10, key == "main")
        if key == "main":
            data["any"] = summarize(q, 1)
            if not placebo:
                data["permutation"] = permute(q)
                if data["permutation"]:
                    assert abs(v["five"]["change"] - data["permutation"]["observed"]) < 1e-12
    return data
