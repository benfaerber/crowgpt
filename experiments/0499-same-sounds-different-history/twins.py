import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0471-yesterdays-rule"))
import overnight as ov  # isort: skip

from collections import defaultdict
from itertools import combinations, product

import numpy as np

ll = ov.ll
Run = ll.Run

from dataclasses import dataclass


@dataclass
class Shared:
    left: np.ndarray
    right: np.ndarray
    matched: dict
    values: np.ndarray


def collect(a, sw, mask, keys):
    size = np.bincount(a["session"])
    keep = mask & (a["call"] != a["goal"]) & np.isin(a["session"], sw.index)
    cells = defaultdict(lambda: defaultdict(list))
    for j in np.flatnonzero(keep):
        cells[a["session"][j], a["call"][j]][keys[j]].append(j)
    out = {}
    for pair, d in cells.items():
        out[pair] = {
            key: (
                float(np.mean(1 - a["peck"][idx])),
                float(np.mean(a["index"][idx])) / max(1, size[pair[0]] - 1),
            )
            for key, idx in d.items()
        }
    return out


def condense(a, b, limit):
    overlap = sorted(a.keys() & b.keys())
    rows = [
        (a[k][0], b[k][0], abs(a[k][1] - b[k][1])) for k in overlap if abs(a[k][1] - b[k][1]) <= limit
    ]
    if not rows:
        return None
    x, y, lag = np.asarray(rows).T
    return {
        "n": len(x),
        "left": float(x.mean()),
        "right": float(y.mean()),
        "left_waits": float(x.sum()),
        "right_waits": float(y.sum()),
        "left_higher": int((x > y).sum()),
        "right_higher": int((x < y).sum()),
        "average_distance": float(lag.mean()),
    }


def compare(sw, cells, limit=1.0):
    pairs = [
        (i, j)
        for i, j in combinations(range(len(sw.bird)), 2)
        if sw.today[i] == sw.today[j] and sw.bird[i] != sw.bird[j]
    ]
    left, right = np.asarray(pairs).T
    values = np.full((len(left), 11), np.nan)
    matched = {}
    for h, (i, j) in enumerate(pairs):
        for t in range(11):
            x = condense(cells.get((sw.index[i], t), {}), cells.get((sw.index[j], t), {}), limit)
            if x is not None:
                matched[h, t] = x
                values[h, t] = x["left"] - x["right"]
    return Shared(left, right, matched, values)


def delta(p, assignment):
    u = assignment[:, p.left]
    v = assignment[:, p.right]
    rows = np.arange(len(p.left))
    return np.where(u == v, np.nan, 0.5 * (p.values[rows, u] - p.values[rows, v]))


def win(d):
    return np.where(np.isnan(d), 0, (d > 1e-12).astype(float) + 0.5 * (abs(d) <= 1e-12))


def details(p, a, sw):
    offsets = np.flatnonzero(a["index"] == 0)[sw.index]
    boxes = a["box"][offsets]
    day = a["day"][offsets]
    d = delta(p, sw.old[None, :])[0]
    out = []
    for h in np.flatnonzero(np.isfinite(d)):
        i, j = p.left[h], p.right[h]
        x, y = p.matched[h, sw.old[i]], p.matched[h, sw.old[j]]
        L = x["left"] - y["left"]
        R = y["right"] - x["right"]
        assert np.isclose(0.5 * (L + R), d[h])
        out.append(
            {
                "ids": (sw.bird[[i, j]] + 1).tolist(),
                "same_box": bool(boxes[i] == boxes[j]),
                "day_difference": int(abs(day[i] - day[j])),
                "target": ll.CLASSES[sw.today[i]],
                "previous": [ll.CLASSES[sw.old[k]] for k in (i, j)],
                "old_left": x,
                "old_right": y,
                "own": [L, R],
                "delta": float(d[h]),
            }
        )
    return out


def stats(rows):
    if not rows:
        return {"n": 0}
    d = np.array([r["delta"] for r in rows])
    x, y = np.array([r["own"] for r in rows]).T
    return {
        "n": len(rows),
        "birds": len({i for r in rows for i in r["ids"]}),
        "targets": len({r["target"] for r in rows}),
        "different_days": sum(r["day_difference"] > 0 for r in rows),
        "items": sum(r["old_left"]["n"] + r["old_right"]["n"] for r in rows),
        "correct": int((d > 1e-12).sum()),
        "ties": int((abs(d) <= 1e-12).sum()),
        "assignment": float(win(d).mean()),
        "mean": float(d.mean()),
        "own_positive": int((x > 1e-12).sum() + (y > 1e-12).sum()),
        "both_own": int(((x > 1e-12) & (y > 1e-12)).sum()),
        "both_differences": sum(
            r["old_left"]["left"] > r["old_left"]["right"] + 1e-12
            and r["old_right"]["left"] < r["old_right"]["right"] - 1e-12
            for r in rows
        ),
        "discordant_correct": sum(
            r["old_left"]["left_higher"] + r["old_right"]["right_higher"] for r in rows
        ),
        "discordant_wrong": sum(
            r["old_left"]["right_higher"] + r["old_right"]["left_higher"] for r in rows
        ),
    }


def nulls(rows):
    d = np.array([r["delta"] for r in rows])
    groups = sorted({r["target"] for r in rows})
    cols = np.array([groups.index(r["target"]) for r in rows])
    mat = d * np.array(list(product([-1, 1], repeat=len(groups))))[:, cols]
    return {
        "combinations": len(mat),
        "difference_tail": int((mat.sum(1) >= d.sum() - 1e-10).sum()),
        "assignment_tail": int((win(mat).sum(1) >= win(d).sum() - 1e-10).sum()),
    }


def shuffle(p, sw, draws=99999):
    rng = np.random.default_rng(499)
    values = []
    for i in range(0, draws, 500):
        labels = ov.random_labels(sw, rng, min(500, draws - i))
        if i == 0:
            labels = np.vstack([sw.old, labels])
        d = delta(p, labels)
        count = np.isfinite(d).sum(1)
        values.append(
            np.column_stack(
                [count, np.nansum(d, 1) / np.maximum(count, 1), win(d).sum(1) / np.maximum(count, 1)]
            )
        )
    v = np.vstack(values)
    good = v[:, 0] > 0
    assert good[0]
    result = {
        "draws_plus_observation": len(v),
        "nonempty": int(good.sum()),
        "support": np.quantile(v[1:, 0], [0, 0.025, 0.5, 0.975, 1]).tolist(),
    }
    for k, col in (("delta", 1), ("assignment", 2)):
        z = v[good, col]
        result[k] = {
            "observed": float(z[0]),
            "tail": int((z >= z[0] - 1e-10).sum()),
            "mean": float(z[1:].mean()),
            "quantiles": np.quantile(z[1:], [0.025, 0.5, 0.975]).tolist(),
        }
    return result


def main():
    job = Run("0499 Matched histories", ["match", "shuffle", "checks"])
    a = ll.cached()
    sw = ov.calendar(a)
    first = a["keep"] & a["first"]
    with job.stage("match"):
        cells = collect(a, sw, first, a["stem"])
        matches = compare(sw, cells)
        rows = details(matches, a, sw)
        primary = stats(rows)
        assert primary["n"] == 15 and primary["birds"] == 12 and primary["targets"] == 10
        out = {"main": primary, "comparisons": rows, "blocked_flips": nulls(rows)}
    with job.stage("shuffle"):
        out["reassigned"] = shuffle(matches, sw)
    with job.stage("checks"):
        for name, q in (("all", a["keep"]), ("early", first & (a["index"] < 200))):
            out[name] = stats(details(compare(sw, collect(a, sw, q, a["stem"])), a, sw))
        out["close"] = stats(details(compare(sw, cells, 0.1), a, sw))
        out["different_box"] = stats([r for r in rows if not r["same_box"]])
        out["different_day"] = stats([r for r in rows if r["day_difference"] > 0])
        out["omit_listener"] = [stats([r for r in rows if i not in r["ids"]]) for i in range(1, 13)]
        out["passes"] = (
            primary["assignment"] >= 0.8 and primary["mean"] >= 0.15 and out["different_box"]["mean"] > 0
        )
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
