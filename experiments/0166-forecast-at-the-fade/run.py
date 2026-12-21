"""Can we predict the next onset with at least 100 ms of lead time?"""

import json

import numpy as np
from extract import DROPS, HERE, load
from model import assess, weights


def times(rows, key, d):
    return np.array([r[key] for r in rows]), np.array(
        [r["fires"][d] if d >= 0 else 142 for r in rows]
    )


def optimize(rows, d):
    t, f = times(rows, "target", d)
    w = weights(rows)
    ok = (t >= 260) & (t <= 1100) & (f >= 0) & (t - f >= 100)
    delays = np.arange(108, 960, 10)
    return int(delays[np.argmax([w @ (ok & (abs(t - f - u) <= 100)) for u in delays])])


def evaluate(rows, d, delay, start, key="target", history=False):
    if history:
        rows = [r for r in rows if r["history"] > 0]
    t, f = times(rows, key, d)
    continuing = (t >= 260) & (t <= 1100)
    fired = f >= 0
    hit = continuing & fired & (t - f >= 100) & (abs(t - f - delay) <= 100)
    prediction = np.array([r["history"] for r in rows]) if history else 142 + start
    fixed = continuing & (abs(t - prediction) <= 100)
    values = np.column_stack([continuing, fired, fixed, hit, hit.astype(float) - fixed])
    result = assess(rows, values)
    w = weights(rows)
    result.update(
        continuations=int(continuing.sum()),
        hits=int(hit.sum()),
        fixed_hits=int(fixed.sum()),
        precision=float(w @ hit / (w @ fired)),
        conditional=float(w @ hit / (w @ continuing)),
        baseline=float(w @ fixed / (w @ continuing)),
        median_lead=float(np.median((t - f)[hit])),
    )
    return result


def main():
    data = load()
    out = {}
    for pos in [False, True]:
        sub = [r for r in data if r["second"] == pos]
        train = [r for r in sub if r["pop"] == "train"]
        base = optimize(train, -1)
        for j, d in enumerate(DROPS):
            delay = optimize(train, j)
            m = {"after_first": base + 142, "after_decision": delay}
            for pop in ["test", "raven"]:
                rows = [r for r in sub if r["pop"] == pop]
                for label, group in [
                    ("all", rows),
                    ("strong", [r for r in rows if r["strong"]]),
                    ("other", [r for r in rows if r["other"] is not None]),
                    ("history", rows),
                ]:
                    if label != "all" and d != 10:
                        continue
                    tag = pop + "_" + label
                    s = evaluate(
                        group,
                        j,
                        delay,
                        base,
                        "other" if label == "other" else "target",
                        label == "history",
                    )
                    if pop == "test" or d == 10:
                        print(
                            pos,
                            d,
                            base + 142,
                            delay,
                            tag,
                            s["pairs"],
                            s["people"],
                            np.round(
                                s["means"][:4]
                                + s["delta"]
                                + [s["conditional"], s["baseline"]],
                                3,
                            ),
                        )
                    m[tag] = s
            out[f"{int(pos) + 1}_{d}"] = m
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
