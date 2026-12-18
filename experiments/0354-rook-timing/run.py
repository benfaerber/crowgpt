"""Test median tempo against whole profiles shuffled within date."""

import json

import numpy as np
from tempo import HERE, Challenge, Profiles, overview, read_wild

DRAWS = 19999
CONFIG = {
    "primary": {},
    "three_seconds": {"maximum": 3},
    "one_and_half": {"maximum": 1.5},
    "offset": {"feature": 1},
    "duration": {"feature": 2},
    "mutual": {"both_dates": True},
    "same_tree": {"same_tree": True},
    "more_intervals": {"minimum": 5},
    "skip_first": {"skip_first": True},
    "mean": {"use_mean": True},
}


def stats(rng, wins, null=None):
    if not len(wins):
        return {"status": "no eligible birds"}
    out = {
        "focal_birds": len(wins),
        "rank": float(wins.mean()),
        "bird_interval": np.quantile(
            rng.choice(wins, (10000, len(wins))).mean(1), [0.025, 0.975]
        ).tolist(),
    }
    if null is not None:
        p = float((1 + np.sum(null >= wins.sum() - 1e-10)) / (len(null) + 1))
        out.update(
            {
                "p": p,
                "permuted_mean": float(null.mean() / len(wins)),
                "lead": bool(len(wins) >= 10 and wins.mean() > 0.6 and p <= 0.05),
            }
        )
    return out


def analysis(data, rng, test=False, both_dates=False, same_tree=False, **kw):
    out, all_scores = {}, []
    total = np.zeros(DRAWS) if test else None
    for name, files in data.items():
        values = Profiles.build(files, **kw)
        trial = Challenge(values.trials(same_tree, both_dates))
        res = {
            **trial.support,
            "eligible_profiles": len(values.values),
            "intervals": int(values.counts.sum()),
            "dates": len(set(values.day)),
            "dates_used": len(set(values.day[trial.indices.ravel()])),
        }
        wins = trial.scores(values.values)
        all_scores.append(wins)
        null = None
        if test:
            null = np.concatenate(
                [trial.null(values.shuffle(rng, min(1000, DRAWS - i))) for i in range(0, DRAWS, 1000)]
            )
            total += null
        out[name] = {**res, **stats(rng, wins, null)}
    out["pooled"] = stats(rng, np.concatenate(all_scores), total)
    return out


def main():
    data = read_wild()
    rng = np.random.default_rng(354)
    results = {"overview": {k: overview(files) for k, files in data.items()}}
    print(results)
    for name, kw in CONFIG.items():
        out = analysis(data, rng, test=name == "primary", **kw)
        print(name, out if name == "primary" else out["pooled"])
        results[name] = out
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
