"""Compare complete pair predictions with paired resampling of recording dates."""

from wavebank import HERE  # isort: skip

import sys

sys.path[:0] = [str(HERE.parent / "0361-two-voices")]

import numpy as np
from paired_voice import counts, masks, shared, shuffle, summarize

DRAWS = 19999
KEYS = ["mixed", "alone", "voice", "blend"]


def blend(mixed, voice):
    if not np.isfinite(mixed).all() or np.any(mixed.sum(1) <= 0):
        raise ValueError("No voice probabilities")
    return (mixed / mixed.sum(1, keepdims=True) + voice) / 2


def quartile(scores):
    second = np.partition(scores, -2, axis=1)[:, -2]
    order = np.argsort(-second, kind="stable")
    use = np.zeros(len(order), bool)
    use[order[: (len(order) + 3) // 4]] = True
    return use


def overview(s, boot, null):
    means = s.mean(0)
    res = boot / len(s)
    intervals = np.quantile(res, [0.025, 0.975], axis=0)
    diffs = np.quantile(res[:, [0]] - res, [0.025, 0.975], axis=0)
    return {
        "dates": len(s),
        "means": dict(zip(KEYS, means.tolist())),
        "intervals": dict(zip(KEYS, intervals.T.tolist())),
        "mixed_gain": dict(zip(KEYS, diffs.T.tolist())),
        "shuffle_mixed": float(null.mean() / len(s)),
        "shuffle_p": (1 + int(np.sum(null / len(s) >= means[0] - 1e-12))) / (1 + len(null)),
    }


def evaluate(g, part, prob, covered, rng):
    pred = {k: prob[k] for k in KEYS[:-1]}
    pred["blend"] = blend(pred["mixed"], pred["voice"])
    days = part["date"]
    truth = part["names"]
    assert np.all(truth[:, 0] < truth[:, 1])
    assert all(p.shape == (len(truth), g.size) and np.isfinite(p).all() for p in pred.values())
    n = np.column_stack([counts(p, truth) for p in pred.values()])
    s = np.vstack([(n[days == d] == 2).mean(0) for d in np.unique(days)])
    nd = len(s)
    samples = rng.multinomial(nd, np.full(nd, 1 / nd), size=20000) @ s
    null = shuffle(pred["mixed"], truth, days, rng, DRAWS)
    row = overview(s, samples, null)
    row["daily"] = s.tolist()
    subsets = masks(part, g, covered)
    subsets["untrained"] = ~subsets["both_trained"]
    subsets["top_quarter_mixed"] = quartile(pred["mixed"])
    row["subsets"] = {
        k: {model: summarize(n[:, j], days, mask) for j, model in enumerate(KEYS)}
        for k, mask in subsets.items()
    }
    row["shared"] = {k: shared(g, part, pred, k) for k in ("all", "same_sex", "same_mic")}
    row["right_only_mixed"] = {
        k: int(((n[:, 0] == 2) & (n[:, j] != 2)).sum()) for j, k in enumerate(KEYS[1:], 1)
    }
    row["missed_only_mixed"] = {
        k: int(((n[:, 0] != 2) & (n[:, j] == 2)).sum()) for j, k in enumerate(KEYS[1:], 1)
    }
    return row, (s, samples, null)


def pool(results, stats):
    scores, samples, nulls = zip(*stats)
    row = overview(np.vstack(scores), sum(samples), sum(nulls))
    row["lead"] = all(
        row["means"]["mixed"] - row["means"][k] >= 0.05
        and row["mixed_gain"][k][0] > 0
        and all(v["means"]["mixed"] > v["means"][k] for v in results.values())
        for k in ("alone", "voice")
    )
    return row


def single(y, days, pred):
    out = {}
    for key, p in pred.items():
        right = y == p.argmax(1)
        out[key] = {
            "calls": len(y),
            "correct": int(right.sum()),
            "fraction": float(right.mean()),
            "balanced_recall": float(np.mean([right[y == i].mean() for i in np.unique(y)])),
            "by_day": float(np.mean([right[days == d].mean() for d in np.unique(days)])),
        }
    return out
