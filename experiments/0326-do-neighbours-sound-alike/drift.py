"""Do the shipped call-type scores move with the region a crow was recorded in?"""

import pickle
import sys
from collections import defaultdict

import joblib
import numpy as np
from catalogue import DATA, ROOT
from extract import Detections

sys.path.insert(0, str(ROOT / "pipelines" / "training"))

BANK = DATA / "experiments" / "0229-archive-voices"
HEAD = ROOT / "pipelines/training/models/american-crow/calltype_clf.joblib"
BANK_RATE = 48000


def region(lat, lng):
    if (lat < 42 and lng < -120) or (lat < 36 and lng < -114.5):
        return "California"
    if lng < -121 and lat >= 42:
        return "Pacific Northwest"
    if lng < -102:
        return "Interior West"
    if lat < 37:
        return "South"
    return "Midwest" if lng < -83 else "Northeast"


class HeadScores:
    """Mean call-type log-odds per recording, on crow and on crow-free windows."""

    def __init__(self, ids):
        bundle = joblib.load(HEAD)
        assert bundle["feature"] == "birdnet_window_mean"
        self.model, self.classes = bundle["model"], list(bundle["classes"])
        self.detections = Detections()
        self.crow, self.empty = {}, {}
        wanted = set(ids)
        for path in sorted(BANK.glob("?????-*.pkl")):
            for row in pickle.loads(path.read_bytes()):
                if row["id"] in wanted:
                    self._score(row)

    def _score(self, row):
        start = row["start"] / BANK_RATE
        sure = self._overlap(start, self.detections.spans(row["id"])) >= 1.5
        any_bird = [(a, b) for a, b, _, _ in self.detections.rows[row["id"]]]
        none = self._overlap(start, any_bird) == 0
        chance = np.clip(self.model.predict_proba(row["x"]), 1e-5, 1 - 1e-5)
        odds = np.log(chance / (1 - chance))
        if sure.any():
            self.crow[row["id"]] = odds[sure].mean(0)
        if none.any():
            self.empty[row["id"]] = odds[none].mean(0)

    @staticmethod
    def _overlap(start, spans):
        out = np.zeros(len(start))
        for a, b in spans:
            out = np.maximum(out, np.minimum(start + 3, b) - np.maximum(start, a))
        return out

    def matrix(self, ids, kind):
        source = getattr(self, kind)
        blank = np.full(len(self.classes), np.nan)
        return np.stack([source.get(i, blank) for i in ids])


class RegionTest:
    """Between-region spread of person means, against people dealt at random."""

    SHUFFLES = 5000

    def __init__(self, values, person, regions, seed=3):
        have = ~np.isnan(values)
        seen = defaultdict(list)
        for v, p, r in zip(values[have], person[have], regions[have]):
            seen[p, r].append(v)
        self.values = np.array([np.mean(v) for v in seen.values()])
        self.values = (self.values - self.values.mean()) / self.values.std()
        self.regions = np.array([r for _, r in seen])
        self.rng = np.random.default_rng(seed)

    def _share(self, names):
        total = 0.0
        for name in np.unique(names):
            part = self.values[names == name]
            total += len(part) * part.mean() ** 2
        return total / len(self.values)

    def result(self):
        real = self._share(self.regions)
        null = np.array(
            [self._share(self.rng.permutation(self.regions)) for _ in range(self.SHUFFLES)]
        )
        return {
            "share_of_variance": round(float(real - null.mean()), 4),
            "p": round(float((1 + np.sum(null >= real)) / (1 + len(null))), 5),
            "people": len(self.values),
            "regions": {
                str(name): {
                    "people": int(np.sum(self.regions == name)),
                    "shift_sd": round(float(self.values[self.regions == name].mean()), 3),
                }
                for name in np.unique(self.regions)
            },
        }
