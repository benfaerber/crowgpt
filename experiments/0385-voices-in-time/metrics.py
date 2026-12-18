"""Rank all clips by strength and apply the recording-hour budget."""

from scenes import SECOND  # isort: skip

import numpy as np

HOUR = 3600 * SECOND
RATES = (1, 5, 10, 20)
NBOOT = 10000


def combine(data, days):
    stems = sorted(data)
    fields = {
        key: np.concatenate([data[s][key] for s in stems if len(data[s][key])])
        for key in data[stems[0]]
        if key != "names"
    }
    fields["day"] = np.repeat([days.index(s[:8]) for s in stems], [len(data[s]["score"]) for s in stems])
    order = np.argsort(-fields["score"], kind="stable")
    return {k: v[order] for k, v in fields.items()}


def ap(y, total):
    if total == 0:
        raise ValueError("Empty reference")
    hits = np.flatnonzero(y)
    return float((np.arange(1, len(hits) + 1) / (1 + hits)).sum() / total)


def summary(z, total, time):
    out = {
        "references": total,
        "guesses": len(z["score"]),
        "correct": int(z["right"].sum()),
        "ap": ap(z["right"], total),
        "rate": {},
    }
    for r in RATES:
        n = int(np.ceil(r * time / HOUR))
        a = z["right"][:n]
        right = int(a.sum())
        out["rate"][str(r)] = {
            "n": n,
            "filled": len(a),
            "correct": right,
            "precision": right / n,
            "recall": right / total,
            "time": int(z["time"][:n].sum()),
            "separate": int(right - z["group"][:n].sum()),
            "overlap": int(z["group"][:n].sum()),
            "mate_correct": int((a & z["mate"][:n]).sum()),
            "mate_proposals": int(z["mate"][:n].sum()),
        }
    return out


def by_date(z, dt):
    return {
        "duration_seconds": (dt / SECOND).tolist(),
        "hits": np.bincount(z["day"], z["right"], len(dt)).astype(int).tolist(),
    }


def redraw(z, weights, budget, batch=250):
    """Repeat the time and ranked proposals of a sampled day, without changing correctness."""
    totals = []
    for off in range(0, len(weights), batch):
        w = weights[off : off + batch]
        cap = budget[off : off + batch]
        done = np.zeros(len(cap), int)
        hits = np.zeros(len(cap), int)
        for j in range(0, len(z["day"]), 512):
            if (done >= cap).all():
                break
            chosen = w[:, z["day"][j : j + 512]]
            remain = cap[:, None] - done[:, None] - np.cumsum(chosen, axis=1) + chosen
            hits += np.minimum(chosen, remain.clip(min=0)) @ z["right"][j : j + 512].astype(int)
            done += chosen.sum(1)
        totals.append(hits)
    return np.concatenate(totals)


def ci(values):
    return np.quantile(values, [0.025, 0.975]).tolist()


def pool(reports, draws, primary="random", target=0.5):
    budget = sum(c for c, h in draws)
    pred = {method: sum(h[method] for _, h in draws) / budget for method in draws[0][1]}
    out = {}
    for method, x in pred.items():
        first = [r[method]["pair"]["rate"]["5"] for r in reports.values()]
        row = {
            k: sum(item[k] for item in first)
            for k in ("n", "correct", "time", "separate", "overlap", "mate_correct", "mate_proposals")
        }
        row.update(precision=row["correct"] / row["n"], ci=ci(x), change_ci=ci(x - pred["previous"]))
        out[method] = row
    out["passes"] = (
        out[primary]["precision"] >= target
        and out[primary]["change_ci"][0] > 0
        and all(
            r[primary]["pair"]["rate"]["5"]["correct"] >= r["previous"]["pair"]["rate"]["5"]["correct"]
            for r in reports.values()
        )
    )
    return out
