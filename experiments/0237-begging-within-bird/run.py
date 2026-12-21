"""Check state scores and cross-species transfer."""

from patches import HERE, B

# isort: split
import numpy as np
from audit import matches
from marked import by, save
from scipy.stats import binomtest
from scores import NAMES, all_models, holdout, label, match


def contrast(pairs, name):
    diff = np.array(
        [
            np.mean([r[name] for r in first]) - np.mean([r[name] for r in second])
            for first, second in pairs
        ]
    )
    n = int(sum(diff != 0))
    return {
        "wins": int(sum(diff > 0)),
        "ties": int(sum(diff == 0)),
        "mean": diff.mean() if len(diff) else None,
        "p": binomtest(sum(diff > 0), n).pvalue if n else None,
    }


def main():
    g = holdout()
    young = [r for r in g if r["age"] == "juvenile"]
    out = {
        "usable": len(g),
        "juveniles": len(by(young, "bird")),
        "nonoverlap": sum(r["separate"] for r in young),
    }
    same = ["territory", "bird", "date"]
    for k, h, keys in [
        ("day", young, same),
        ("day_disjoint", [r for r in young if r["separate"]], same),
        ("bird", young, same[:2]),
        ("bird_babble", [r for r in young if r["beg"] or r["babble"]], same[:2]),
        ("bird_call", [r for r in young if r["label"] in ("beg", "call")], same[:2]),
        ("area", young, ["territory"]),
        (
            "adults",
            [r for r in g if r["beg"] or r["age"] == "adult" and r["label"] == "call"],
            ["territory"],
        ),
    ]:
        out[k] = res = match(h, keys)
        print(
            k,
            res["groups"],
            res["pos"],
            res["neg"],
            {n: round(res[n]["score"], 3) for n in NAMES if n in res},
        )
    target = label(B.features(), *all_models())
    for key, group in [
        ("other", target),
        ("juvenile_only", [r for r in target if r["stage"] == "juvenile"]),
    ]:
        matched = matches(group, "beg")
        # Follow 0142's exact paired comparisons using differences of means.
        x = {name: contrast(matched, name) for name in NAMES}
        out[key] = dict(pairs=len(matched), **x)
        print(key, len(matched), {k: s["wins"] for k, s in x.items()})
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
