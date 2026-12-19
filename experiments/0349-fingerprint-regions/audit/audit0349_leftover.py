"""Attack 7: "more than the seven measures", with more than a straight line and more than seven numbers.

The author takes a straight-line fit from the recording's seven medians out of the fingerprint. Here the fit is a
forest, and the measures are given every advantage: the medians before and after conditions were removed, how far a
recording's calls spread, how many there were, and the measures of the very calls BirdNET was shown.
"""

import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from audit0349_common import HERE, SCRATCH, STUDY, Rows
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels
from audit0349_trivia import DIRECTIONS, LessTrivia
from audit0349_twins import TwinCheck
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CACHE = SCRATCH / "audit0349_percall.pkl"
WIDTH = 1024
FINDER = None


def _clearest(job):
    """Which of an excerpt's calls, in the order they were measured, are the three BirdNET was shown."""
    global FINDER
    from calls import CallFinder
    from measure import Excerpt, load

    FINDER = FINDER or CallFinder()
    rid, peaks = job
    calls = Excerpt(load(rid, "calls"), peaks, FINDER).calls
    return sorted(range(len(calls)), key=lambda k: -calls[k].snr)[:3]


class PerCall:
    """Each recording's calls one at a time: their spread, and the three BirdNET heard."""

    def __init__(self, r):
        if not CACHE.exists():
            CACHE.write_bytes(pickle.dumps(self._read(r)))
        for name, value in pickle.loads(CACHE.read_bytes()).items():
            setattr(self, name, value)

    @staticmethod
    def _read(r):
        sys.path.insert(0, str(STUDY))
        import fingerprints  # noqa: F401

        from measure import MEASURED, extracted, stored

        cut, done = extracted(), stored(MEASURED)
        with ProcessPoolExecutor(8) as pool:
            picks = list(pool.map(_clearest, [(int(i), cut[int(i)]["peaks"]) for i in r.ids], chunksize=64))
        spread, shown, agree = [], [], 0
        for rid, pick in zip(r.ids, picks):
            each = np.asarray(done[int(rid)]["measures"], float)
            agree += max(pick) < len(each)
            with np.errstate(all="ignore"):
                spread.append(np.nanpercentile(each, 75, 0) - np.nanpercentile(each, 25, 0))
                heard = each[[k for k in pick if k < len(each)]]
                shown.append(np.r_[np.nanmean(heard, 0), np.nanmin(heard, 0), np.nanmax(heard, 0)])
        return {"spread": np.array(spread), "shown": np.array(shown), "lined_up": agree}


class LessLine(Reader):
    """The author's leftover, written again: a straight line from what is known to each direction, fitted in the training fold."""

    def __init__(self):
        super().__init__(directions=0)
        self.cut = PCA(DIRECTIONS, random_state=0)
        self.known = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), LinearRegression())

    def fit(self, x, y):
        scores = self.cut.fit_transform(x[:, :WIDTH])
        self.known.fit(x[:, WIDTH:-1], scores)
        return super().fit(scores - self.known.predict(x[:, WIDTH:-1]), y)

    def west(self, x):
        return super().west(self.cut.transform(x[:, :WIDTH]) - self.known.predict(x[:, WIDTH:-1]))


class Leftover:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.each = PerCall(r)
        self.code = np.unique(r.person, return_inverse=True)[1].astype(float)[:, None]
        missing = np.isnan(r.measures).astype(float)
        self.known = {
            "the seven medians": np.hstack([r.measures, missing]),
            "and the medians before conditions came out, the spread, the count": np.hstack(
                [r.measures, missing, r.raw, self.each.spread, r.calls_measured[:, None]]
            ),
            "and the measures of the three calls BirdNET heard": np.hstack(
                [r.measures, missing, r.raw, self.each.spread, r.calls_measured[:, None], self.each.shown]
            ),
        }

    def _score(self, x, make, draws=300):
        rows = self.kept
        y, person = self.y[rows], self.r.person[rows]
        west = Splits(person, y, seed=0).held_out(x[rows], y, make)
        judge = Judge(y, person, draws=draws)
        return {"balanced": judge.balanced(west), "ranked": judge.ranked(west)}, west

    def measures_alone(self):
        """How far the measures go by themselves when given the same advantages and a boosted model."""
        from audit0349_trivia import Boosted

        return {name: self._score(known, Boosted)[0] for name, known in self.known.items()}

    def taken_out(self):
        r, out = self.r, {}
        self.west = {}
        out["whole fingerprint"], self.west["fingerprint"] = self._score(r.heard, Reader)
        seven = np.hstack([r.heard, r.measures, self.code])
        out["a straight line from the seven medians (the author's)"], self.west["line"] = self._score(seven, LessLine)
        for name, known in self.known.items():
            made = []

            def make():
                made.append(LessTrivia(WIDTH, None))
                return made[-1]

            found, west = self._score(np.hstack([r.heard, known, self.code]), make)
            out[f"a forest from {name}"] = found | {
                "share_of_the_64_directions_the_forest_predicts": round(float(np.mean([m.explained for m in made])), 3)
            }
            self.west[name] = west
        return out

    def twins(self):
        """The stranger's side heard in twins by the forest's leftover, the seven medians only (all a twin has)."""
        r = self.r
        check = TwinCheck()
        missing, twin_missing = np.isnan(r.measures).astype(float), np.isnan(r.twin_measured).astype(float)
        x = np.hstack([r.heard, r.measures, missing, self.code])
        twins = np.hstack([r.twin_heard, r.twin_measured, twin_missing, self.code])
        found = check.scored(x, twins, make=lambda: LessTrivia(WIDTH, None))
        return {"voice": found["voice"], "background": found["background"]}

    def by_how_many_calls(self):
        """If the leftover were only what a noisy meter lost, it should shrink where many calls were measured."""
        r, rows = self.r, self.kept
        from audit0349_trivia import Boosted

        self.west["measures"] = self._score(self.known["the seven medians"], Boosted)[1]
        count, y, person = r.calls_measured[rows], self.y[rows], r.person[rows]
        out = {}
        for name, low, high in (("one call", 1, 1), ("2 to 4", 2, 4), ("5 to 9", 5, 9), ("10 or more", 10, 10**6)):
            mine = (count >= low) & (count <= high)
            judge = Judge(y[mine], person[mine], draws=200)
            out[name] = {"recordings_west_east": [int((y[mine] == k).sum()) for k in (WEST, EAST)]} | {
                view: judge.ranked(self.west[key][mine])
                for view, key in (
                    ("seven_medians_boosted", "measures"),
                    ("fingerprint", "fingerprint"),
                    ("leftover_after_the_forest_and_every_measure", "and the measures of the three calls BirdNET heard"),
                )
            }
        return out


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "8")
    left, results = Leftover(), {}
    results["calls_lined_up_with_the_stored_measures"] = [int(left.each.lined_up), len(left.r.ids)]
    results["measures_alone_boosted"] = left.measures_alone()
    results["fingerprint_less"] = left.taken_out()
    results["twins_less_a_forest_from_the_seven_medians"] = left.twins()
    results["ranked_by_how_many_calls_were_measured"] = left.by_how_many_calls()
    (HERE / "leftover.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
