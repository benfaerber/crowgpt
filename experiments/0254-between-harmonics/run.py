"""Locked contrast in reviewed seconds and diagnostic alternatives."""

import numpy as np
from archive import archive
from development import FIELDS, HERE, by, development, rank, save, test
from spectrum import fixed, stimulus, synthetic

METRICS = FIELDS + ["reviewed", "generic"]


def within(g, extra=(), match=None, primary=None):
    return test(g, ("rec", "id", *extra), METRICS, match, primary)


def checks():
    g = synthetic()
    # Distinct signals at a shared octave can mimic the proposed cue.
    x = stimulus(620, other=310.0)
    g["same_octave"] = {k: fixed(x)[k] for k in ("strong", "pitch", "middle")}
    g["noise_only"] = {
        k: np.median(
            [fixed(np.random.default_rng(i).normal(size=len(x)))[k] for i in range(30)]
        )
        for k in ("strong", "middle")
    }
    return g


def main():
    g = development()
    h = archive()
    u = [r for r in g if r["age"] == "juvenile"]
    z = [
        r
        | {
            "age": r["flags"]["crowAge"],
            "count_code": r["flags"]["crowCount"],
            "quality": r["flags"]["quality"],
        }
        for r in h
        if r["crow"]
    ]
    a = within(z, primary="strong")
    a["pass"] = (
        a["groups"] >= 10
        and a["strong"]["rank"] > 0.5
        and a["strong"]["stats"]["p"] < 0.05
    )
    print(
        {
            k: a[k]
            for k in (
                "cells",
                "groups",
                "positive",
                "negative",
                "strong",
                "reviewed",
                "pass",
            )
        },
        flush=True,
    )
    d = {
        "primary": a,
        "synthetic": checks(),
        "development": {
            "bird_day": test(u, primary="strong"),
            "bird_day_calls": test([r for r in u if r["label"] in ("beg", "call")]),
            "bird": test(u, ("bird",)),
            "overall": {k: rank(u, k) for k in FIELDS},
            "means": {
                f"{i}_{j}": {
                    "n": len(v),
                    **{k: np.mean([r[k] for r in v]) for k in FIELDS},
                }
                for (i, j), v in by(g, "age", "label").items()
            },
        },
        "overall": {k: rank(z, k) for k in METRICS},
        "against_background": {
            k: rank([r for r in h if r["beg"] or not r["crow"]], k) for k in METRICS
        },
        "within": {
            "age": within(z, ("age",)),
            "age_count": within(z, ("age", "count_code")),
            "count_one": within([r for r in z if r["count_code"] == 1]),
            "quality": within(z, ("quality",)),
            "no_overlap": within(
                [
                    r
                    for r in z
                    if not r["beg"]
                    or not any(
                        r["flags"].get(k)
                        for k in (
                            "alert",
                            "mob",
                            "scold",
                            "rattle",
                            "softSong",
                            "grief",
                        )
                    )
                ]
            ),
            "1db": within(z, match={"db": 1}),
            "3db": within(z, match={"db": 3}),
            "width": within(z, match={"width": 50}),
            "strength": within(z, match={"regular": 2}),
            "generic": within(z, match={"generic": 1}),
            "level_width": within(z, match={"width": 50, "db": 3}),
            "uploader": test(z, ("rec",), METRICS),
            "same_age_uploader": test(z, ("rec", "age"), METRICS),
        },
    }
    save(HERE / "results.json", d)


if __name__ == "__main__":
    main()
