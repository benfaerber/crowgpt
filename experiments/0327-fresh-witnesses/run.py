"""Score the sealed recordings once with the frozen rule.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/run.py
"""

import hashlib
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule as R
from fetch import Audio
from witnesses import HERE, OUT

import numpy as np


def interval(draws):
    return [round(float(v), 3) for v in np.nanpercentile(draws, [2.5, 97.5])]


def recording_value(table, name):
    return np.array([np.median(r["item"][name]) for r in table.rows])


class Trial:
    def __init__(self, table, caliper=R.CALIPER, same_person=None):
        self.table = table
        self.ranking = R.Ranking(table, caliper, same_person)

    def report(self, scores, test=True):
        boot = self.ranking.bootstrap([scores])[:, 0]
        fly_people, perch_people, fly, perch = self.ranking.people_used()
        out = {"score": round(self.ranking.score(scores), 3), "interval": interval(boot),
               "people": [fly_people, perch_people], "recordings": [fly, perch]}
        if test:
            p, null = self.ranking.permutation(scores, stratum=self.table.column("slug"))
            out |= {"p": round(float(p), 4), "null_mean": round(null, 3)}
        return out

    def against(self, scores, rival):
        boot = self.ranking.bootstrap([scores, rival])
        gap = self.ranking.score(scores) - self.ranking.score(rival)
        return {"score": round(self.ranking.score(rival), 3), "interval": interval(boot[:, 1]),
                "call_score_on_same_recordings": round(self.ranking.score(scores), 3),
                "call_minus_background": round(gap, 3),
                "difference_interval": interval(boot[:, 0] - boot[:, 1])}


class Evaluation:
    def __init__(self):
        sealed = json.loads((HERE / "development.json").read_text())["frozen_sha256"]
        stored = (OUT / "frozen.pkl").read_bytes()
        if hashlib.sha256(stored).hexdigest() != sealed:
            raise SystemExit("the stored rule is not the committed one")
        self.rules = pickle.loads(stored)
        self.table = R.tables()[1]
        self.call = self.rules["call"].score(self.table)

    def part(self, mask, caliper=R.CALIPER, test=False):
        table = self.table.subset(mask)
        if min(len(set(table.column("who")[table.flying == c])) for c in (0, 1)) < 5:
            return None
        return Trial(table, caliper).report(self.call[mask], test)

    def background(self):
        same = self.rules["call"].score(self.table, "quiet")
        own = self.rules["quiet"].score(self.table)
        has = np.isfinite(same) & np.isfinite(own)
        trial = Trial(self.table.subset(has))
        return {"recordings_with_background": int(has.sum()),
                "same_rule": trial.against(self.call[has], same[has]),
                "own_rule": trial.against(self.call[has], own[has])}

    def shorter(self, name, values):
        y = self.table.flying == 1
        return Trial(self.table).report(-values) | {
            "flying_median_ms": round(float(np.median(values[y])) * 1000, 1),
            "perched_median_ms": round(float(np.median(values[~y])) * 1000, 1)}

    def also(self):
        table, n = self.table, len(self.table.rows)
        everyone = np.ones(n, bool)
        tier = np.array([Audio.tier(Audio.path(r)) for r in table.rows])
        who, slug = table.column("who"), table.column("slug")
        largest = [w for w, _ in Counter(who).most_common(3)]
        return {
            "no_level_matching": self.part(everyone, None, True),
            "level_alone_no_matching": Trial(table, None).report(-table.height),
            "never_fetched_before": self.part(tier == "fetched", test=True),
            "on_disk_before": self.part(tier == "on-disk", test=True),
            "one_caller_named": self.part(table.column("party") == "1"),
            "species": {s: self.part(slug == s) for s in sorted(set(slug))},
            "within_person": Trial(table, None, True).report(self.call),
            "without_largest": [self.part(who != w) for w in largest],
            "representations": {k: Trial(table).report(self.rules[k].score(table), False)
                                for k in R.FEATURES},
        }

    def run(self):
        durations = np.array([np.median(r["item"]["calls"][:, 1] - r["item"]["calls"][:, 0])
                              for r in self.table.rows])
        return {
            "sample": {"recordings": len(self.table.rows), "lost": self.table.lost,
                       "by_class": dict(Counter(self.table.column("motion").tolist()))},
            "primary": Trial(self.table).report(self.call),
            "background": self.background(),
            "shorter_width": self.shorter("width", recording_value(self.table, "width")),
            "shorter_onset_to_offset": self.shorter("duration", durations),
            "also": self.also(),
        }


if __name__ == "__main__":
    results = Evaluation().run()
    results["detector"] = json.loads((HERE / "detector.json").read_text())
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
