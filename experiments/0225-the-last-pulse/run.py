"""Evaluate the development-only ranker at natural and artificial boundaries."""

import numpy as np
from rank import nulls, ranking, train
from shape import HERE, click, data, describe, hooded, labeled, novel, save


def main():
    models = train()
    out = {"models": models, "development": describe(data(hooded(0)))}
    p = []
    for key, rows in [
        ("hooded", hooded(1)),
        ("american", labeled()),
        ("archive", [r for r in novel() if r["grade"] == "R"]),
    ]:
        g = data(rows)
        h = [x for r in rows if (x := nulls(r)) is not None]
        w = out[key] = {"total": len(rows), "used": len(g), "values": describe(g)}
        for label, model in models.items():
            w[label] = ranking(g, model, full=label == "all")
        for mode in ("reverse", "copy"):
            w[mode] = ranking(h, models["all"], section=mode)
        p.append(w["all"]["primary"]["tail"])
        print(key, len(g))
        for label in ["all", "time", "sound", "reverse", "copy"]:
            e = w[label]["primary"]
            print(
                label,
                np.round([e["mean"][0], *np.add(e["difference"][1:], 0.5)], 3),
                e["tail"],
            )
        for label, e in w["all"].items():
            if label != "primary":
                print(label, np.round(e["mean"], 3), e["tail"])
        print(
            "deltas",
            [
                (k, float(np.round(e["difference"][0], 2)))
                for k, e in w["values"].items()
                if k
                in ["gap", "wide_db", "dominant", "centroid", "top_shape", "wide_width"]
            ],
        )
    out["holm"] = click.holm(p)
    print("adjusted", out["holm"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
