"""Run the fixed count audit and out-of-group comparisons."""

from collections import Counter

import numpy as np
from marked import HERE, PARAMS, by, generate, rows, save


def summary(g):
    return {
        "files": len(g),
        "days": len(by(g, "date")),
        "birds": len(by(g, "bird")),
        "territories": len(by(g, "territory")),
        "sites": len(by(g, "site")),
        "calls": sum(r["count"] or 0 for r in g),
    }


def measure(g):
    d = summary(g)
    for k in ("old", "constant", "duration_est", "peaks"):
        delta = np.array([r[k] - r["count"] for r in g])
        groups = by(g, "territory")
        per = np.array(
            [
                [
                    np.mean([r[k] == r["count"] for r in v]),
                    np.mean([abs(r[k] - r["count"]) for r in v]),
                ]
                for v in groups.values()
            ]
        )
        d[k] = {
            "hits": int(sum(delta == 0)),
            "exact": np.mean(delta == 0),
            "mae": np.mean(abs(delta)),
            "bias": np.mean(delta),
            "territory_exact": per[:, 0].mean(),
            "territory_mae": per[:, 1].mean(),
            "missed": abs(delta[delta < 0]).sum(),
            "excess": delta[delta > 0].sum(),
        }
    return d


def predictions(g, purge):
    out = []
    for area, test in by(g, "territory").items():
        days = {t["date"] for t in test}
        sites = {t["site"] for t in test}
        train = [
            r
            for r in g
            if r["territory"] != area
            and (not purge or (r["date"] not in days and r["site"] not in sites))
        ]
        if len(train) < 3:
            continue
        assert not (set(by(test, "bird")) & set(by(train, "bird")))
        errors = []
        for v in by(train, "territory").values():
            errors.append(
                np.mean([abs(np.array(r["options"]) - r["count"]) for r in v], 0)
            )
        best = int(np.argmin(np.mean(errors, 0)))
        x = np.array([r["duration"] for r in train])
        y = np.array([r["count"] for r in train])
        m, b = np.polyfit(x, y, 1)
        for r in test:
            out.append(
                r
                | {
                    "old": len(r["spans"]),
                    "constant": int(np.median(y)),
                    "duration_est": max(1, round(m * r["duration"] + b)),
                    "peaks": r["options"][best],
                    "tuning": PARAMS[best],
                }
            )
    return out


def main():
    generate()
    data = rows()
    assert all(len(by(v, "sex", "age")) == 1 for v in by(data, "bird").values())
    out = {
        "catalog": len(rows(False)),
        "excluded": Counter(r["exclude"] for r in rows(False) if r["exclude"]),
        "strict": summary(data),
        "mix": {
            age: dict(Counter(r["label"] for r in h))
            for age, h in by(data, "age").items()
        },
        "multi_date": sum(len(by(h, "date")) >= 2 for h in by(data, "bird").values()),
        "matched_days": sum(
            "beg" in by(h, "label") and len(by(h, "label")) > 1
            for h in by(data, "bird", "date").values()
        ),
        "dates_with_multiple_birds": sum(
            len(by(h, "bird")) > 1 for h in by(data, "territory", "date").values()
        ),
    }
    print(out)
    for age, kind in [("adult", "call"), ("juvenile", "beg"), ("juvenile", "call")]:
        key = f"{age}_{kind}"
        g = [r for r in data if (r["age"], r["label"]) == (age, kind) and r["count"]]
        pairs = predictions(g, False)
        res = out[key] = {}
        for name, group in [
            ("main", pairs),
            ("purge", predictions(g, True)),
            ("without_series", predictions([r for r in g if not r["series"]], True)),
            (
                "good",
                [
                    r
                    for r in pairs
                    if r["quality"] in ("good", "very good", "good to very good")
                ],
            ),
            ("multiple", [r for r in pairs if r["count"] > 1]),
            ("single", [r for r in pairs if r["count"] == 1]),
        ]:
            if not group:
                continue
            d = res[name] = measure(group)
            print(
                key,
                name,
                d["files"],
                d["territories"],
                *[
                    f"{k} {d[k]['hits']} {d[k]['territory_exact']:.3f} {d[k]['territory_mae']:.2f}"
                    for k in ("old", "duration_est", "constant", "peaks")
                ],
            )
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
