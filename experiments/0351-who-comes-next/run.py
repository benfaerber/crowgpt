"""Do daily call networks forecast a quick change on the next day?"""

import json

import numpy as np
from forecast import HERE, daily, evaluate, examples, shuffled
from rooks import load


def means(keys, x):
    return {k: round(float(v), 8) for k, v in zip(keys, x)}


def describe(sources, rng):
    report = {}
    all_days, shuffled_days, resampled, all_rows = [], [], [], []
    for a, b in [(2020, 2022), (2022, 2020)]:
        target = sources[a]
        out, theta = evaluate(sources[b], target)
        values = np.column_stack(list(out.values()))
        days = daily(target.day, out)
        nd = len(days)
        sims = shuffled(target, rng, 19999)
        boot = rng.multinomial(nd, np.full(nd, 1 / nd), size=20000) @ days
        all_days.append(days)
        all_rows.append(values)
        shuffled_days.append(nd * sims)
        resampled.append(boot)
        row = {
            "events": len(target.day),
            "opportunities": target.opportunities,
            "dates": nd,
            "possible_dates": target.days,
            "per_event": means(out, values.mean(0)),
            "per_day": means(out, days.mean(0)),
            "theta": theta,
            "permutation_p": (1 + int((sims >= row_mean(out["close"], target.day) - 1e-12).sum()))
            / 20000,
            "date_interval": {
                k: np.round(np.quantile(s, [0.025, 0.975]) / nd, 6).tolist() for k, s in zip(out, boot.T)
            },
            "subsets": {},
            "by_day": [],
        }
        for k, use in target.flags.items():
            v = daily(target.day, out, use)
            if len(v):
                row["subsets"][k] = {
                    "events": int(use.sum()),
                    "days": len(v),
                    "scores": means(out, v.mean(0)),
                }
        for d, v in zip(np.unique(target.day), days):
            row["by_day"].append([int((d == target.day).sum()), *np.round(v, 6).tolist()])
        report[str(a)] = row
    n = sum(map(len, all_days))
    observed = np.vstack(all_days).mean(0)
    sims = np.sum(shuffled_days, axis=0) / n
    small = sum(resampled) / n
    report["pooled"] = {
        "day": means(out, observed),
        "event": means(out, np.vstack(all_rows).mean(0)),
        "date_interval": {
            k: np.round(np.quantile(v, [0.025, 0.975]), 6).tolist() for k, v in zip(out, small.T)
        },
        "permutation_p": (1 + int(np.sum(sims >= observed[list(out).index("close")] - 1e-12))) / 20000,
        "shuffle_mean": float(sims.mean()),
    }
    return report


def row_mean(x, day):
    return float(np.mean([x[day == d].mean() for d in np.unique(day)]))


def paired_delays(sets):
    """Exploratory contrast using only dates with both kinds of switches."""
    rng = np.random.default_rng(3510)
    observed = []
    boot = []
    names = ["gain_bits", "gain_top", "expanded_minus_recent_10"]
    for a, b in [(2020, 2022), (2022, 2020)]:
        dates = np.intersect1d(*[s[a].day for s in sets])
        samples = []
        for s in sets:
            target = s[a]
            out, _ = evaluate(s[b], target)
            samples.append(daily(target.day, {k: out[k] for k in names}, np.isin(target.day, dates)))
        diff = samples[0] - samples[1]
        observed.append(diff)
        w = rng.multinomial(len(dates), np.full(len(dates), 1 / len(dates)), size=20000)
        boot.append(w @ diff)
    delta = np.vstack(observed)
    return {
        "days": len(delta),
        "difference": means(names, delta.mean(0)),
        "date_interval": {
            k: np.round(np.quantile(x, [0.025, 0.975]) / len(delta), 6).tolist()
            for k, x in zip(names, sum(boot).T)
        },
    }


def main():
    files, groups = load()
    rng = np.random.default_rng(351)
    report = {}
    sets = []
    for slow in (False, True):
        samples = {k: examples(groups[k], files[k], slow=slow) for k in (2020, 2022)}
        sets.append(samples)
        row = describe(samples, rng)
        for key in ("2020", "2022"):
            print(slow, key, row[key]["events"], row[key]["opportunities"], row[key]["per_day"])
        print(row["pooled"])
        report["slow" if slow else "quick"] = row
    report["quick_minus_slow"] = paired_delays(sets)
    (HERE / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
