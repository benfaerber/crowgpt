"""Compare the three held-out tests with same-definition American Crow controls."""

import json

import numpy as np
from transfer import HERE, OUT, click, save, select, stats, tone


def estimate(d, positive=True, single=False):
    g, rows = select(d, positive, single)
    train = [(r["who"], s["train"]) for r, s in g if s]
    z = {
        "files": len(g),
        "seconds": len(rows),
        "any_pulses": sum(q["n"] > 0 for q in rows),
        "weak": sum(q["weak"] for q in rows),
        "strict": sum("train" in q for q in rows),
        "selected": len(train),
        "people": len({k for k, t in train}),
    }
    if not train:
        return z
    z["tempo_ms"] = np.percentile(
        [v["rate_ms"] for k, v in train], [10, 50, 90]
    ).tolist()
    z["n"] = np.percentile([v["n"] for k, v in train], [10, 50, 90]).tolist()
    z["slowing"] = stats(
        [(k, t["tempo"]["last"], t["tempo"]["first"]) for k, t in train if "tempo" in t]
    )
    z["tone"] = stats(
        [
            (k, t["after"]["fall"], t["before"]["fall"])
            for k, t in train
            if t["before"] and t["after"]
        ]
    )
    z["binary"] = stats(
        [
            (k, tone(t["after"]), tone(t["before"]))
            for k, t in train
            if t["before"] and t["after"]
        ]
    )
    z["click"] = stats(
        [
            (k, t["after_click"] is not None, t["before_click"] is not None)
            for k, t in train
            if t["paired"]
        ]
    )
    z["holm"] = click.holm([z[k].get("tail", 1) for k in ["slowing", "tone", "click"]])
    return z


def main():
    d = json.loads((OUT / "events.json").read_text())
    out = {}
    for k, v in [
        ("all", estimate(d)),
        ("single", estimate(d, True, True)),
        ("other", estimate(d, False)),
        ("half0", estimate([r for r in d if r["half"] == 0])),
        ("half1", estimate([r for r in d if r["half"] == 1])),
    ]:
        out[k] = v
        print(
            k,
            v["files"],
            v["seconds"],
            v["strict"],
            v["selected"],
            v["people"],
            np.round(v.get("tempo_ms", []), 2),
        )
        for u in ["slowing", "tone", "binary", "click"]:
            if u not in v:
                continue
            a = v[u]
            print(
                u,
                a["n"],
                a["days"],
                np.round(a.get("mean", []), 3),
                np.round(a.get("difference", []), 2),
                a.get("tail"),
            )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
