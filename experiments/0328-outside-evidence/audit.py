"""Second routes to the main numbers, written without the classes that made them.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/audit.py
"""

import json
import os
import sys
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

from choose import load  # noqa: E402
from colony import DEVELOPMENT, HERE, Colony  # noqa: E402
from exchanges import Birds, Sequences  # noqa: E402


class PlainScore:
    """Same question, ordinary logistic regression on within-bird-and-recording differences."""

    def __init__(self, table):
        self.table = table

    def rivals(self, i):
        t = self.table
        return [j for j in range(len(t.bird)) if j != i and t.bird[j] == t.bird[i]
                and t.recording[j] == t.recording[i] and t.wait[j] >= t.wait[i]
                and not (t.answered[j] and t.wait[j] == t.wait[i])]

    def test(self, strength=0.01):
        t = self.table
        sound = np.hstack([t.sounds["call_shape"], t.sounds["call_ear"]]).astype(float)
        sound = (sound - sound.mean(0)) / (sound.std(0) + 1e-9)
        sound = sound / np.sqrt(np.repeat([24, 1024], [24, 1024]))
        pairs = {i: r for i in np.flatnonzero(t.answered) if (r := self.rivals(i))}
        won = []
        for bird in sorted(set(t.bird) - set(DEVELOPMENT)):
            train = [i for i in pairs if t.bird[i] != bird]
            gaps = np.vstack([sound[i] - sound[pairs[i]] for i in train])
            weight = np.concatenate([np.full(len(pairs[i]), 1 / len(pairs[i])) for i in train])
            model = LogisticRegression(C=1 / (strength * len(train)), fit_intercept=False, max_iter=3000)
            both = np.vstack([gaps, -gaps])
            model.fit(both, np.repeat([1, 0], len(gaps)), np.tile(weight, 2) / 2)
            score = sound @ model.coef_[0]
            won += [np.mean(score[i] > score[pairs[i]]) for i in pairs if t.bird[i] == bird]
        return {"score_without_covariates_removed": float(np.mean(won)), "answers": len(won)}


class Pace:
    """The slowing of sequences under other definitions of a sequence."""

    def __init__(self, colony):
        self.colony = colony

    def test(self, gap, shortest=0.0, silence_after=False):
        sequences = Sequences(self.colony)
        sequences.GAP = gap
        first, previous = {}, {}
        for recording in self.colony.recordings:
            for run in sequences.runs(recording):
                beats = np.diff([x.start for x in run])
                follower = recording.after(run[-1].start + 1e-9)[:1]
                cut_short = follower and follower[0].start - run[-1].end <= gap
                if len(run) < 4 or beats.min() < shortest or (silence_after and cut_short):
                    continue
                bird = run[0].who
                first.setdefault(bird, []).append(np.sign(beats[-1] - beats[0]) / 2 + 0.5)
                previous.setdefault(bird, []).append(np.sign(beats[-1] - beats[-2]) / 2 + 0.5)
        keep = ("estimate", "low", "high", "p", "birds", "cases")
        return {"gap": gap, "shortest": shortest, "silence_after": silence_after,
                **{name: {k: Birds(v, self.colony.colony_of).summary(0.5)[k] for k in keep}
                   for name, v in (("over_first", first), ("over_previous", previous))}}


def lags(colony):
    """From the start of the opening to the start of an answer within two seconds."""
    found = np.array([[o.label.end - o.label.start, o.wait] for o in colony.openings
                      if o.answered and o.wait <= 2])
    return {"answers": len(found), "median_after_end": float(np.median(found[:, 1])),
            "median_after_start": float(np.median(found.sum(1))),
            "started_within_0.1_s_of_the_start": float(np.mean(found.sum(1) < 0.1)),
            "started_within_0.25_s_of_the_start": float(np.mean(found.sum(1) < 0.25))}


def main():
    colony = Colony()
    pace = Pace(colony)
    result = {"plain_score": PlainScore(load()).test(), "lags": lags(colony),
              "pace": [pace.test(0.6), pace.test(1.0), pace.test(2.0), pace.test(1.0, shortest=0.2),
                       pace.test(1.0, silence_after=True)]}
    (HERE / "audit.json").write_text(json.dumps(result, indent=1))
    print(result["plain_score"], result["lags"])
    for row in result["pace"]:
        print({k: ({a: round(b, 3) for a, b in v.items()} if isinstance(v, dict) else v) for k, v in row.items()})


if __name__ == "__main__":
    main()
