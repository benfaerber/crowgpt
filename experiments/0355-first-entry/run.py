"""Are partners overrepresented among the earliest changes after quiet?"""

import json

import numpy as np
from entries import HERE, Contrast, changes
from perches import scans
from rooks import load

MODES = (
    "main",
    "all",
    "ongoing",
    "everyone",
    "ten",
    "neighbor",
    "files",
    "no_notes",
    "guard",
    "reverse",
)


def average(a, b):
    return a[b > 0] / b[b > 0]


def summarize(samples, orders, rng):
    n = sum(s.support.sum() for s in samples)
    result = {"birds": int(n)}
    if not n:
        return result
    obs = sum(s.diff[s.support].sum() for s in samples) / n
    result["diff"] = float(obs)
    result["mate_fraction"] = (sum(s.means[s.support].sum(0) for s in samples) / n).tolist()
    for key in ("dates", "units"):
        sums = np.sum([np.stack(s.bootstrap(rng, 10000, dates=key == "dates")) for s in samples], axis=0)
        dist = average(*sums)
        result[key] = {"valid": len(dist), "interval": np.quantile(dist, [0.025, 0.975]).tolist()}
    if orders is not None:
        sums = np.sum([np.stack(s.shuffled(p)) for s, p in zip(samples, orders)], axis=0)
        null = average(*sums)
        result["null"] = {
            "valid": len(null),
            "mean": float(null.mean()),
            "p": float((1 + np.sum(null >= obs - 1e-12)) / (len(null) + 1)),
        }
    return result


def main():
    files, groups = load()
    rng = np.random.default_rng(355)
    results = {}
    years = (2020, 2022)
    records = {
        year: [c for f, marks in files[year].items() for c in changes(groups[year], f, marks)]
        for year in years
    }
    perms = [groups[year].relabel(rng, 19999) for year in years]
    neighbors = scans(groups[2020])
    for mode in MODES:
        rows = {}
        samples = []
        for k, year in enumerate(years):
            if mode == "neighbor" and year != 2020:
                continue
            dates = sorted({f[:8] for f in files[year]})
            s = Contrast(groups[year], records[year], dates, mode, neighbors)
            rows[str(year)] = {
                **s.describe(),
                **summarize([s], [perms[k]] if mode == "main" else None, rng),
            }
            samples.append(s)
        pooled = summarize(samples, perms if mode == "main" else None, rng)
        if mode == "main":
            pooled["lead"] = bool(
                pooled["birds"] >= 10
                and pooled["dates"]["interval"][0] > 0
                and all(rows[str(k)]["diff"] is not None and rows[str(k)]["diff"] > 0 for k in years)
            )
        results[mode] = {**rows, "combined": pooled}
        print(mode, pooled)
        if mode == "main":
            print(rows)
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
