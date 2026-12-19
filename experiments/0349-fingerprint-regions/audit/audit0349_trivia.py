"""Attack 3: could the fingerprint be reading how the cut-out was made, and not a voice?

What the cut-out's shape, the file and the date say about West or East on their own, then the fingerprint with
those taken out by a forest (fitted in the training folds, out-of-fold inside them), then the fingerprint inside
slices where a property is held nearly fixed.
"""

import json

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_score import Judge, Reader, Splits, labels
from sklearn.decomposition import PCA
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline

DIRECTIONS = 64


class Descriptors:
    """Everything about a cut-out that is not the sound of the call."""

    def __init__(self, r):
        spans = np.sort(np.where(np.isfinite(r.span_frames), r.span_frames, -1), 1)[:, ::-1]
        spans = np.where(spans < 0, np.nan, spans)
        count = np.isfinite(r.span_frames).sum(1)
        season = 2 * np.pi * r.month / 12
        self.groups = {
            "call_lengths": np.column_stack([spans, np.nanmean(spans, 1), np.nanmin(spans, 1), np.nanmax(spans, 1)]),
            "calls_averaged": count[:, None].astype(float),
            "signal_above_noise": np.column_stack([np.nanmean(r.span_snr, 1), np.nanmax(r.span_snr, 1), r.snr]),
            "how_much_calling": np.column_stack([r.calls_measured, r.isolated, r.events, r.seconds, r.gap_seconds]),
            "file_and_archive": np.column_stack([r.format == f for f in ("mp3", "m4a", "wav")] + [r.archive == "A"]).astype(float),
            "date_and_hour": np.column_stack([np.sin(season), np.cos(season), r.month, r.year, r.hour, np.isnan(r.hour)]),
            "fingerprint_length": np.linalg.norm(r.heard, axis=1)[:, None],
            "background_spectrum_and_level": r.conditions[:, :20],
        }
        self.all = np.hstack(list(self.groups.values()))
        self.plain = np.hstack([v for k, v in self.groups.items() if k != "background_spectrum_and_level"])


class Boosted(Reader):
    def __init__(self):
        self.model = make_pipeline(
            HistGradientBoostingClassifier(class_weight="balanced", max_iter=200, learning_rate=0.05, random_state=0)
        )


class LessTrivia(Reader):
    """The fingerprint's directions less what a forest predicts of each from the descriptors.

    Training rows get the prediction of a forest that did not see their recordist, so train and test are treated alike.
    """

    INNER = 5

    def __init__(self, width, groups):
        super().__init__(directions=0)
        self.width, self.groups = width, groups
        self.cut = PCA(DIRECTIONS, random_state=0)

    @staticmethod
    def _forest():
        return ExtraTreesRegressor(150, min_samples_leaf=10, max_features=0.5, n_jobs=8, random_state=0)

    def fit(self, x, y):
        heard, known, who = x[:, : self.width], np.nan_to_num(x[:, self.width : -1], nan=-99.0), x[:, -1]
        scores = self.cut.fit_transform(heard)
        left = np.empty_like(scores)
        for train, test in GroupKFold(self.INNER).split(known, groups=who):
            left[test] = scores[test] - self._forest().fit(known[train], scores[train]).predict(known[test])
        self.forest = self._forest().fit(known, scores)
        self.explained = 1 - left.var(0).sum() / scores.var(0).sum()
        return super().fit(left, y)

    def west(self, x):
        heard, known = x[:, : self.width], np.nan_to_num(x[:, self.width : -1], nan=-99.0)
        return super().west(self.cut.transform(heard) - self.forest.predict(known))


class Trivia:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.d = Descriptors(r)
        self.code = np.unique(r.person, return_inverse=True)[1].astype(float)

    def _score(self, x, make, rows=None, seed=0, draws=300):
        rows = self.kept if rows is None else self.kept & rows
        y, person = self.y[rows], self.r.person[rows]
        west = Splits(person, y, seed=seed).held_out(x[rows], y, make)
        judge = Judge(y, person, draws=draws)
        return {"recordings": int(rows.sum()), "balanced": judge.balanced(west), "ranked": judge.ranked(west)}

    def descriptors_alone(self):
        out = {name: self._score(x, Boosted) for name, x in self.d.groups.items()}
        out["all_but_the_background"] = self._score(self.d.plain, Boosted)
        out["all_of_them"] = self._score(self.d.all, Boosted)
        return out

    def taken_out(self):
        r, out = self.r, {}
        quiet = PCA(DIRECTIONS // 2, random_state=0).fit_transform(r.gaps)
        sets = (
            ("all_but_the_background", self.d.plain),
            ("all_of_them", self.d.all),
            ("all_of_them_and_32_directions_of_the_quiet_gaps_fingerprint", np.hstack([self.d.all, quiet])),
        )
        for name, known in sets:
            x = np.hstack([r.heard, known, self.code[:, None]])
            made = []

            def make(width=r.heard.shape[1]):
                made.append(LessTrivia(width, None))
                return made[-1]

            out[name] = self._score(x, make)
            out[name]["share_of_the_64_directions_the_forest_predicts"] = round(float(np.mean([m.explained for m in made])), 3)
        return out

    def slices(self):
        """Trained and scored inside one slice at a time."""
        r = self.r
        count = np.isfinite(r.span_frames).sum(1)
        length = np.nanmean(r.span_frames, 1)
        loud = np.nanmean(r.span_snr, 1)
        quarter = (r.month % 12) // 3
        thirds = lambda v: np.digitize(v, np.nanpercentile(v[self.kept], [33.3, 66.7]))  # noqa: E731
        cuts = {
            "one call averaged": count == 1,
            "two calls averaged": count == 2,
            "three calls averaged": count == 3,
            "mp3": r.format == "mp3",
            "m4a": r.format == "m4a",
            "wav": r.format == "wav",
            "archive A alone": r.archive == "A",
            "archive B alone": r.archive == "B",
            "winter": quarter == 0,
            "spring": quarter == 1,
            "summer": quarter == 2,
            "autumn": quarter == 3,
            "2019 and earlier": r.year <= 2019,
            "2020 to 2022": (r.year >= 2020) & (r.year <= 2022),
            "2023 and later": r.year >= 2023,
        }
        for name, value in (("calls", length), ("signal above noise", loud)):
            for k, word in enumerate(("lowest", "middle", "highest")):
                cuts[f"{word} third of {name if name != 'calls' else 'call length'}"] = thirds(value) == k
        cuts["three calls, mp3, archive A, middle third of call length"] = (
            (count == 3) & (r.format == "mp3") & (r.archive == "A") & (thirds(length) == 1)
        )
        out = {}
        for name, rows in cuts.items():
            found = self._score(r.heard, Reader, rows, draws=200)
            west = int((self.y[self.kept & rows] == 0).sum())
            out[name] = found | {"western_recordings": west}
        return out


if __name__ == "__main__":
    trivia, results = Trivia(), {}
    results["plain_fingerprint_same_folds"] = trivia._score(trivia.r.heard, Reader)
    results["descriptors_alone_boosted"] = trivia.descriptors_alone()
    results["fingerprint_less_what_a_forest_predicts_from"] = trivia.taken_out()
    results["inside_one_slice"] = trivia.slices()
    (HERE / "trivia.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
