"""Attack 1: the headline again with the audit's own folds, model and scoring."""

import json

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_score import Judge, Reader, Splits, labels
from sklearn.model_selection import StratifiedGroupKFold


class Headline:
    def __init__(self):
        r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.x, self.m = r.heard[self.kept], r.measures[self.kept]
        self.truth, self.person = self.y[self.kept], r.person[self.kept]

    def authors_folds(self):
        """sklearn's splitter called with the author's seed, everything after it mine."""
        split = StratifiedGroupKFold(5, shuffle=True, random_state=348)
        west = np.full(len(self.truth), np.nan)
        for train, test in split.split(self.truth[:, None], self.truth, self.person):
            west[test] = Reader(seed=348).fit(self.x[train], self.truth[train]).west(self.x[test])
        judge = Judge(self.truth, self.person)
        return {
            "balanced": judge.balanced(west),
            "ranked": judge.ranked(west),
            "recall_west_east": judge.recall(west),
            "plain_recording_balanced": self._plain(west),
        }

    def _plain(self, west):
        guess = np.where(west > 0.5, 0, 1)
        return round(float(np.mean([(guess[self.truth == c] == c).mean() for c in (0, 1)])), 3)

    def my_folds(self, seeds=12):
        found = []
        for seed in range(seeds):
            west = Splits(self.person, self.truth, seed=seed).held_out(self.x, self.truth)
            judge = Judge(self.truth, self.person, draws=2)
            found.append((judge.balanced(west)[0], judge.ranked(west)[0]))
        found = np.array(found)
        return {
            "runs": seeds,
            "balanced_mean_min_max": [round(float(f(found[:, 0])), 3) for f in (np.mean, np.min, np.max)],
            "ranked_mean_min_max": [round(float(f(found[:, 1])), 3) for f in (np.mean, np.min, np.max)],
        }

    def other_readers(self):
        """The same folds with the model changed, to see how much the figure owes to 64 directions and a line."""
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.impute import SimpleImputer
        from sklearn.pipeline import make_pipeline

        class Measures(Reader):
            def __init__(self):
                super().__init__(directions=0)
                self.model.steps.insert(0, ("impute", SimpleImputer(strategy="median")))

        class BoostedMeasures(Reader):
            def __init__(self):
                self.model = make_pipeline(
                    HistGradientBoostingClassifier(class_weight="balanced", max_iter=300, learning_rate=0.05, random_state=0)
                )

        out = {}
        splits = Splits(self.person, self.truth, seed=0)
        judge = Judge(self.truth, self.person, draws=300)
        for name, make, x in (
            ("fingerprint_8_directions", lambda: Reader(8), self.x),
            ("fingerprint_16_directions", lambda: Reader(16), self.x),
            ("fingerprint_64_directions", Reader, self.x),
            ("fingerprint_all_1024", lambda: Reader(0), self.x),
            ("seven_measures_line", Measures, self.m),
            ("seven_measures_boosted", BoostedMeasures, self.m),
        ):
            west = splits.held_out(x, self.truth, make)
            out[name] = {"balanced": judge.balanced(west), "ranked": judge.ranked(west)}
        return out


if __name__ == "__main__":
    h = Headline()
    results = {
        "recordings": int(h.kept.sum()),
        "recordists": len(set(h.person)),
        "authors_folds_my_scoring": h.authors_folds(),
        "my_folds": h.my_folds(),
        "other_readers": h.other_readers(),
    }
    (HERE / "headline.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
