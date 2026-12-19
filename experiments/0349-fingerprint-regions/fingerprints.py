"""BirdNET's description of each recording's calls, gaps and twin, and the models that read it."""

import sys
from pathlib import Path

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0348-guess-the-region"))

from regionset import ARCHIVES, ROOT, SIDES, Clips, XenoClips  # noqa: E402,F401  isort: skip

from guessing import SEED, Guesser, Scored  # noqa: E402
from measure import EMBEDDED, stored  # noqa: E402

WIDTH = 1024
DIRECTIONS = 64


class Fingerprint(Guesser):
    """The fingerprint cut to its strongest directions, then 0348's logistic regression."""

    directions = DIRECTIONS

    def __init__(self):
        self.model = make_pipeline(PCA(self.directions, random_state=SEED), StandardScaler(), self._line())
        self.weighted = "logisticregression__sample_weight"

    @staticmethod
    def _line():
        return LogisticRegression(class_weight="balanced", max_iter=2000)


class WideFingerprint(Fingerprint):
    directions = 256


class Together(Fingerprint):
    """The fingerprint's strongest directions beside the seven measures."""

    def __init__(self):
        columns = ColumnTransformer(
            [
                ("heard", PCA(self.directions, random_state=SEED), slice(0, WIDTH)),
                ("measured", SimpleImputer(strategy="median"), slice(WIDTH, None)),
            ]
        )
        self.model = make_pipeline(columns, StandardScaler(), self._line())
        self.weighted = "logisticregression__sample_weight"


class Leftover(Fingerprint):
    """The fingerprint's strongest directions less what a straight line from the seven measures says of them."""

    def __init__(self):
        self.cut = PCA(self.directions, random_state=SEED)
        self.known = make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), LinearRegression()
        )
        self.model = make_pipeline(StandardScaler(), self._line())
        self.weighted = "logisticregression__sample_weight"

    def fit(self, x, y, weight=None):
        self.known.fit(x[:, WIDTH:], self.cut.fit_transform(x[:, :WIDTH]))
        return super().fit(self._left(x), y, weight)

    def chances(self, x):
        return super().chances(self._left(x))

    def _left(self, x):
        return self.cut.transform(x[:, :WIDTH]) - self.known.predict(x[:, WIDTH:])


class View:
    """One thing a model is shown: a kind of model, a row per recording, and the same for each twin."""

    def __init__(self, name, kind, rows, twins=None):
        self.name, self.kind, self.rows, self.twins = name, kind, rows, twins


class Heard(Clips):
    """0348's recordings with BirdNET's view of their calls, their quiet gaps and their first twin."""

    def __init__(self):
        super().__init__()
        self.heard = self.table.vectors("calls")
        self.gaps = self.table.vectors("gaps")
        self.twin_heard = self.table.vectors("borrowed")
        has = np.isfinite(self.twin_heard).all(1)
        self.twin_measured = np.where(has[:, None], self.twins[0], np.nan)
        self.twin_donor = np.where(has, self.donor[0], -1)
        self.donor_person = np.array([self.person[d] if d >= 0 else "" for d in self.twin_donor])

    def views(self):
        both = np.hstack([self.heard, self.measures])
        twin_both = np.hstack([self.twin_heard, self.twin_measured])
        return [
            View("seven_measures", Guesser, self.measures, self.twin_measured),
            View("fingerprint", Fingerprint, self.heard, self.twin_heard),
            View("leftover_fingerprint", Leftover, both, twin_both),
            View("fingerprint_256_directions", WideFingerprint, self.heard),
            View("fingerprint_and_measures", Together, both),
            View("quiet_gaps", Fingerprint, self.gaps),
        ]


class XenoHeard(XenoClips):
    """Recordings by people only Xeno-canto knows, as BirdNET hears their calls."""

    def __init__(self):
        super().__init__()
        heard = stored(EMBEDDED)
        self.heard = np.stack([heard[r.id]["calls"] for r in self.rows])


class Gain:
    """How much better one set of held-out chances guesses than another, over the same rows and resamples."""

    def __init__(self, first, second):
        self.first, self.second = first, second

    def report(self):
        a, b = self.first, self.second
        one = Scored(a.truth, a.person, a.classes)
        many = Scored(a.folded.truth, a.folded.person, a.classes)
        out = {
            "one_recording": one.gain(
                one.balanced_values(a.chances.argmax(1)), one.balanced_values(b.chances.argmax(1))
            ),
            "one_recordist": many.gain(
                many.balanced_values(a.folded.chances.argmax(1)), many.balanced_values(b.folded.chances.argmax(1))
            ),
        }
        if len(a.classes) == 2:
            out["first_class_recordist_scores_higher"] = one.gain(
                one.ranked_values(a.chances[:, 0]), one.ranked_values(b.chances[:, 0])
            )
        return out
