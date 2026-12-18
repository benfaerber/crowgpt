import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0508-a-crow-on-two-clocks"))
import tag_clock as tc  # isort: skip

from itertools import combinations

import numpy as np
from scipy import stats

Run = tc.Run
RATE = tc.RATE
SHIFTS = np.arange(-200, 201, 5)
MID = len(SHIFTS) // 2


def unit(v):
    d = v - v.mean(-2, keepdims=True)
    x = d.reshape(*d.shape[:-2], -1)
    return x / np.maximum(1.0e-9, np.linalg.norm(x, axis=-1, keepdims=True))


def group_by(times, gap):
    assert np.all(np.diff(times) >= 0)
    return np.r_[0, (np.diff(times) > gap).cumsum()]


def windows(series, times, low=-15, high=25, shifts=SHIFTS):
    origin = np.rint(times * RATE).astype(int)
    x = origin[:, None, None] + shifts[None, :, None] + np.arange(low, high + 1)
    assert x.min() >= 0 and x.max() < len(series)
    return series[x].astype(float)


def templates(standard, groups):
    a = np.stack([standard[groups == g].mean(0) for g in np.unique(groups)])
    return a - a.mean(1, keepdims=True)


def similarity(w, idx):
    x = w[np.arange(len(w)), idx]
    return float((np.sum(x.sum(0) ** 2) - np.sum(x * x)) / (len(x) * (len(x) - 1)))


def shuffle(w, obs, draws=99999):
    n, h, _ = w.shape
    rng = np.random.default_rng(509)
    index = rng.integers(h, size=(n, draws))
    x = np.zeros(draws)
    for i, j in combinations(range(n), 2):
        z = w[i] @ w[j].T
        x += z[index[i], index[j]]
    x /= n * (n - 1) / 2
    return {
        "n": draws + 1,
        "tail": int((x >= obs - 1e-12).sum() + 1),
        "quantiles": np.quantile(x, [0.025, 0.5, 0.975]).tolist(),
    }


def held(w, group, standard):
    means = (w[:, MID].sum(0) - w[:, MID]) / (len(w) - 1)
    scores = np.einsum("ghk,gk->gh", w, means)
    per_call = np.einsum("chk,ck->ch", standard, means[group])
    return scores, per_call


def ranks(score):
    dif = np.delete(score[:, MID, None] - score, MID, axis=1)
    return ((dif > 1e-12) + 0.5 * (abs(dif) <= 1e-12)).mean(1)


def compute(v, group, more=False):
    u = unit(v)
    w = templates(u, group)
    obs = similarity(w, MID)
    p = shuffle(w, obs)
    scores, each = held(w, group, u)
    assert np.isclose(scores[:, MID].mean(), obs)
    r = ranks(scores)
    q = ranks(each)
    out = {
        "calls": len(u),
        "groups": len(w),
        "score": obs,
        "null": p,
        "rank": float(r.mean()),
        "above": int((r > 0.5).sum()),
        "groups_best": int((r == 1).sum()),
        "by_group": r.tolist(),
        "single": float(q.mean()),
        "single_by_group": float(np.mean([q[group == i].mean() for i in range(len(w))])),
    }
    if more:
        omitted = []
        for i in range(len(w)):
            z = np.delete(w, i, axis=0)
            sc = similarity(z, MID)
            omitted.append([sc, shuffle(z, sc)["tail"]])
        out.update(
            omit=omitted,
            individual_contribution=scores[:, MID].tolist(),
            n=np.bincount(group).tolist(),
            profile=scores.mean(0).tolist(),
            call_ranks=[q[group == i].tolist() for i in range(len(w))],
        )
    return out


def inputs():
    match = json.loads((tc.HERE / "results.json").read_text())
    (row,) = match["inventory"]["joins"]
    i, j = row["mic"] - 1, row["movement"] - 1
    lag = round(match["traces"][i]["verify"]["fine"]["seconds"] * RATE)
    m = tc.load("m", j)
    mark = tc.read_calls(tc.paths()[0][i])
    auditory = tc.load("a", i)
    positive, unknown = [np.array([(a, b) for a, b, k in mark if k == kind]) for kind in ("POS", "UNK")]
    assert lag == 27 and len(positive) == 100
    return m["axes"][lag : lag + 180000], m["movement"][lag : lag + 180000], positive, unknown, auditory


def report():
    ax, motion, pos, unk, sound = inputs()
    t = pos[:, 0]
    groups = group_by(t, 20)
    primary = windows(ax, t)
    q = compute(primary, groups, True)
    out = {
        "main": q,
        "passes": q["score"] > 0 and q["null"]["tail"] <= 5000 and q["above"] >= 8 and q["rank"] >= 0.65,
    }
    for name, v in (
        ("early", windows(ax, t - 0.04)),
        ("late", windows(ax, t + 0.04)),
        ("end", windows(ax, pos[:, 1])),
        ("before", windows(ax, t, -20, -3)),
        ("after", windows(ax, t, 3, 20)),
        ("absolute", windows(motion[:, None], t)),
        ("integrated", (primary - primary.mean(2, keepdims=True)).cumsum(2) / RATE),
    ):
        out[name] = compute(v, groups, name == "absolute")
    for k in range(3):
        out["axis" + str(k)] = compute(primary[:, :, :, k : k + 1], groups)
    out["minute"] = compute(primary, group_by(t, 60))
    if len(unk) and group_by(unk[:, 0], 20).max() >= 1:
        out["unknown"] = compute(windows(ax, unk[:, 0]), group_by(unk[:, 0], 20))
    rr = windows(motion, t)[:, MID]
    out["absolute_profile"] = {
        "time": (np.arange(-15, 26) / RATE).tolist(),
        "median": np.median(rr, 0).tolist(),
        "log10": np.log10(np.maximum(rr, 1e-8)).mean(0).tolist(),
    }
    u = unit(primary)
    _, event = held(templates(u, groups), groups, u)
    for b in ("high", "low"):
        x = np.array([np.mean(np.square(sound[b][round(a * RATE) : round(z * RATE)])) for a, z in pos])
        for prefix, amp in (
            ("", ranks(event)),
            ("absolute_", np.concatenate(out["absolute"]["call_ranks"])),
        ):
            within = np.array([np.median(x[groups == g]) for g in groups])
            d = x < within
            out[prefix + "association_" + b] = {
                "rho": float(stats.spearmanr(x, amp).statistic),
                "low": float(amp[x < np.median(x)].mean()),
                "high": float(amp[x >= np.median(x)].mean()),
                "within_low": float(amp[d].mean()),
                "within_high": float(amp[~d].mean()),
                "n_low": int(d.sum()),
            }
    out["absolute_minute"] = compute(windows(motion[:, None], t), group_by(t, 60))
    out["absolute_end"] = compute(windows(motion[:, None], pos[:, 1]), groups)
    out["absolute_unknown"] = compute(windows(motion[:, None], unk[:, 0]), group_by(unk[:, 0], 20))
    use = tc.load("m", 12)["labels"][27 + np.rint(t * RATE).astype(int)] == 0
    out["absolute_unknown_state"] = compute(windows(motion[:, None], t[use]), group_by(t[use], 20))
    return out


def main():
    out = report()
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
