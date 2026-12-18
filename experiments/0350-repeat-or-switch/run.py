"""Learn whether a pair of sounds changes caller in an entirely different colony."""

import json
import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]
sys.path.insert(0, str(HERE.parent / "0343-voice-check"))

import numpy as np
from rooks import SECOND, features, load, score
from switch import cues, evaluate, fit
from voice import OUT, counts, group_data, neighbors, network, read


class Examples:
    def __init__(self, data, group, year):
        self.g, self.year = group, year
        part, self.labels = group_data(data, group, year)
        self.part = part
        self.pairs = neighbors(part, SECOND)
        self.a, self.b, _ = self.pairs
        self.x = cues(part, self.a, self.b)
        self.y = self.labels[self.a] != self.labels[self.b]
        self.date = part["date"][self.a]
        self.file = part["stem"][self.a]
        self.days = sorted(np.unique(part["date"]))
        with np.load(OUT / f"scores-{year}.npz", allow_pickle=False) as z:
            self.voice = {name: z[name].argmax(1) for name in ("voice", "all")}

    def social(self, mask, labels):
        calls = np.ones(len(labels), bool)
        m = counts(self.g, self.pairs[:, mask], labels, calls)
        estimate = network(self.g, m)
        estimate["delete_day"] = []
        for date in self.days:
            m = counts(self.g, self.pairs[:, mask], labels, self.part["date"] != date)
            estimate["delete_day"].append(float(score(self.g, features(m)[0])))
        return {k: v for k, v in estimate.items() if k not in ("rank", "first_fractional")} | {
            "rank": estimate["rank"][0]
        }

    def investigate(self, prob):
        g, y, a, b = self.g, self.y, self.a, self.b
        d = self.part["end"] - self.part["start"]
        mate = np.zeros((g.size, g.size), bool)
        for i, ix in g.partners.items():
            mate[i, list(ix)] = True
        same_sex = np.array(g.sex)[self.labels[a]] == np.array(g.sex)[self.labels[b]]
        paired = mate[self.labels[a], self.labels[b]]
        selected = prob >= 0.5
        splits = {
            "mate": paired,
            "other": y & ~paired,
            "same_sex": y & same_sex,
            "opposite_sex": ~same_sex,
            "short_both": np.maximum(d[a], d[b]) < 300000,
            "longer": np.maximum(d[a], d[b]) >= 300000,
        }
        sub = {
            k: [
                int((ix & selected).sum()),
                int(ix.sum()),
                int((ix & y).sum()),
                int((ix & y & selected).sum()),
            ]
            for k, ix in splits.items()
        }
        return {
            "subsets": sub,
            "by_recording": [
                evaluate(y[self.file == f], prob[self.file == f]) for f in np.unique(self.file)
            ],
            "social": {
                k: self.social(selected, z) for k, z in {**self.voice, "manual": self.labels}.items()
            },
        }

    def check(self, prob):
        y = self.y
        names = self.voice["voice"]
        before = names[self.a] != names[self.b]
        after = before & (prob >= 0.5)

        def precision(x):
            return np.mean(y[x])

        ratio = float((1 - precision(after)) / (1 - precision(before)))
        retain = float((after & y).sum() / (before & y).sum())
        # Follow-up diagnostics. Resample dates, never individual pairs.
        correct = names == self.labels
        v = np.stack(
            [y, before, before & y, after, after & y, after & y & correct[self.a] & correct[self.b]],
            axis=1,
        )
        daily = np.stack([v[self.date == day].sum(0) for day in self.days])
        days = len(daily)
        bins = np.random.default_rng(350).multinomial(days, np.full(days, 1 / days), size=10000)
        n, start, good, passed, hit, named = (bins @ daily).T

        def interval(num, den):
            use = den > 0
            return {
                "interval": np.quantile(num[use] / den[use], [0.025, 0.975]).tolist(),
                "draws": int(use.sum()),
            }

        return {
            "before": evaluate(y, before.astype(float))["0.5"],
            "after": evaluate(y, after.astype(float))["0.5"],
            "false_fraction_ratio": ratio,
            "retained": retain,
            "passed": ratio <= 0.5 and retain >= 0.5,
            "both_names_correct": int(v[:, 5].sum()),
            "dates": days,
            "date_sensitivity": {
                "precision_before": interval(good, start),
                "precision_after": interval(hit, passed),
                "recall_after": interval(hit, n),
                "retention": interval(hit, good),
                "both_names_after": interval(named, passed),
            },
        }

    def solve(self, other):
        results = {}
        saved = {}
        for key in self.x:
            prob = fit(other.x[key], other.y, self.x[key])
            saved[key] = prob
            results[key] = evaluate(self.y, prob)
        within = np.zeros(len(self.y))
        for day in self.days:
            test = self.date == day
            if test.any():
                within[test] = fit(self.x["both"][~test], self.y[~test], self.x["both"][test])
        results["within_other_dates"] = evaluate(self.y, within)
        results["filter"] = self.check(saved["both"])
        results.update(self.investigate(saved["both"]))
        np.savez_compressed(
            OUT.parent / HERE.name / f"switch-{self.year}.npz", **saved, within=within, pairs=self.pairs
        )
        return results


def main():
    data = read()
    _, groups = load()
    (OUT.parent / HERE.name).mkdir(exist_ok=True)
    a, b = [Examples(data, groups[y], y) for y in (2020, 2022)]
    results = {}
    for target, source in [(a, b), (b, a)]:
        row = target.solve(source)
        results[str(target.year)] = row
        print(target.year, {k: v for k, v in row.items() if k != "by_recording"})
    (HERE / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
