"""Attack 10, read: does the model taught on crow calls hear West or East in sounds from the same recordings that are no crow?"""

import json
from collections import Counter

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_others import OtherSounds
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels
from audit0349_species import Head, chance
from sklearn.model_selection import StratifiedGroupKFold

SEED = 348
NO_CROW = 0.02
CROW = 0.5
NAMED = 0.3


class OthersRead:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.items = OtherSounds().items
        assert [i["id"] for i in self.items] == [int(i) for i in r.ids]
        self.head = Head()
        self.row = np.array([n for n, item in enumerate(self.items) for _ in item["others"]])
        self.vector = np.stack([o["vector"] for item in self.items for o in item["others"]]).astype("f8")
        self.frames = np.array([o["frames"] for item in self.items for o in item["others"]])
        self.snr = np.array([o["snr"] for item in self.items for o in item["others"]])
        scores = self.head.scores(self.vector)
        self.crow = chance(scores[:, self.head.crows].max(1))
        outside = scores.copy()
        outside[:, self.head.crows] = -np.inf
        self.other, self.which = chance(outside.max(1)), outside.argmax(1)
        self.models, self.fold = self._models()

    def rebuilt(self):
        """A sample of stored fingerprints and twins made again from the audio."""
        r, calls, twins = self.r, [], []
        for n, item in enumerate(self.items):
            if item.get("calls") is not None:
                calls.append(float(np.abs(item["calls"] - r.heard[n]).max()))
            if item.get("twin") is not None:
                twins.append(float(np.abs(item["twin"] - r.twin_heard[n]).max()))
        return {
            "fingerprints_made_again": len(calls),
            "largest_difference_from_the_stored_one": round(max(calls), 6),
            "twins_made_again_from_the_donor_0349_names": len(twins),
            "largest_difference_from_the_stored_twin": round(max(twins), 6),
        }

    def _models(self):
        r, rows = self.r, np.flatnonzero(self.kept)
        split = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
        models, fold = [], np.full(len(self.y), -1)
        for k, (train, test) in enumerate(split.split(rows[:, None], self.y[rows], r.person[rows])):
            models.append(Reader(seed=SEED).fit(r.heard[rows[train]], self.y[rows[train]]))
            fold[rows[test]] = k
        return models, fold

    def _read(self, x):
        """Chance of West for each row of x from the crow-call model that never saw the row's recordist."""
        west = np.full(len(x), np.nan)
        for k, model in enumerate(self.models):
            mine = (self.fold == k) & np.isfinite(x).all(1)
            if mine.any():
                west[mine] = model.west(x[mine])
        return west

    def _fingerprint(self, pick):
        """One row per recording: the mean of its picked sounds, as 0326 averages a recording's calls."""
        out = np.full((len(self.y), self.vector.shape[1]), np.nan)
        for n in np.unique(self.row[pick]):
            out[n] = self.vector[pick & (self.row == n)].mean(0)
        return out

    def _judge(self, west, rows, draws=500):
        judge = Judge(self.y[rows], self.r.person[rows], draws=draws)
        return {
            "recordings_west_east": [int((self.y[rows] == k).sum()) for k in (WEST, EAST)],
            "recordists_west_east": [len(set(self.r.person[rows & (self.y == k)])) for k in (WEST, EAST)],
            "balanced": judge.balanced(west[rows]),
            "ranked": judge.ranked(west[rows]),
            "called_west_west_east": [round(1 - v, 3) if k else v for k, v in enumerate(judge.recall(west[rows]))],
        }

    def what_was_found(self):
        kinds = self._kinds()
        names = Counter(self.head.names[k] for k in self.which[kinds["named as another species"]])
        return {
            "recordings": len(self.items),
            "recordings_with_another_loud_sound": int(sum(bool(i["others"]) for i in self.items)),
            "other_sounds_described": len(self.row),
            "by_kind": {name: int(pick.sum()) for name, pick in kinds.items()},
            "commonest_named_species": dict(names.most_common(15)),
        }

    def _kinds(self):
        no_crow = self.crow < NO_CROW
        return {
            "a crow to BirdNET (some crow species at 0.5 or more)": self.crow >= CROW,
            "no crow (every crow species under 0.02)": no_crow,
            "named as another species (no crow, and some other species at 0.3 or more)": no_crow & (self.other >= NAMED),
            "no crow and nothing named (every species under 0.1)": no_crow & (self.other < 0.1),
        } | {"named as another species": no_crow & (self.other >= NAMED)}

    def crow_model_shown(self):
        r, out = self.r, {}
        own = self._read(r.heard)
        gaps = self._read(r.gaps)
        for name, pick in self._kinds().items():
            if name == "named as another species":
                continue
            x = self._fingerprint(pick)
            rows = self.kept & np.isfinite(x).all(1)
            out[name] = {
                "these_sounds": self._judge(self._read(x), rows),
                "the_same_recordings_crow_calls": self._judge(own, rows),
                "the_same_recordings_quiet_gaps": self._judge(gaps, rows),
            }
        return out

    def taught_on_them(self):
        """Two models taught on the same recordings and no others: one on their no-crow sounds, one on their crow calls.

        Same recordists, same recorders, same places, same number of examples; only what was cut out differs.
        """
        x = self._fingerprint(self.crow < NO_CROW)
        rows = self.kept & np.isfinite(x).all(1)
        y, person = self.y[rows], self.r.person[rows]
        out = {}
        for name, shown in (("taught_on_their_no_crow_sounds", x), ("taught_on_their_crow_calls", self.r.heard)):
            found = []
            for seed in range(4):
                west = np.full(len(self.y), np.nan)
                west[rows] = Splits(person, y, seed=seed).held_out(shown[rows], y, lambda: Reader(32))
                found.append(self._judge(west, rows, draws=300))
            out[name] = found[0] | {
                "balanced": [round(float(v), 3) for v in np.mean([f["balanced"] for f in found], 0)],
                "ranked": [round(float(v), 3) for v in np.mean([f["ranked"] for f in found], 0)],
            }
        return out

    def other_cuts(self):
        """The crow-call model on no-crow sounds, with the bar for 'no crow' moved."""
        out = {}
        for cut in (0.005, 0.02, 0.1):
            x = self._fingerprint(self.crow < cut)
            rows = self.kept & np.isfinite(x).all(1)
            out[f"every_crow_species_under_{cut}"] = self._judge(self._read(x), rows, draws=300)
        return out

    def matched_for_length_and_level(self):
        """The no-crow sounds can be shorter or fainter than calls. The same reading for those as long and as loud as a typical call."""
        r = self.r
        low, high = np.nanpercentile(r.span_frames, [25, 75])
        loud = np.nanpercentile(r.span_snr, 25)
        pick = (self.crow < NO_CROW) & (self.frames >= low) & (self.frames <= high) & (self.snr >= loud)
        x = self._fingerprint(pick)
        rows = self.kept & np.isfinite(x).all(1)
        return {
            "frames_between": [float(low), float(high)],
            "at_least_this_far_above_the_floor_db": round(float(loud), 1),
            "these_sounds": self._judge(self._read(x), rows),
            "the_same_recordings_crow_calls": self._judge(self._read(r.heard), rows),
        }


if __name__ == "__main__":
    read, results = OthersRead(), {}
    results["rebuilt_from_the_audio"] = read.rebuilt()
    results["what_was_found"] = read.what_was_found()
    results["crow_call_model_shown"] = read.crow_model_shown()
    results["taught_on_the_same_recordings_only"] = read.taught_on_them()
    results["bar_for_no_crow_moved"] = read.other_cuts()
    results["no_crow_sounds_as_long_and_loud_as_calls"] = read.matched_for_length_and_level()
    (HERE / "others.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
