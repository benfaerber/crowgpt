"""After the planned run: ways the fingerprint's score could be something other than a regional voice. Not in PLAN.md."""

import json
from collections import Counter

import numpy as np
from fingerprints import DIRECTIONS, HERE, ROOT, SEED, SIDES, WIDTH, Fingerprint, Gain, Heard, Leftover  # isort: skip
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from guessing import DRAWS, Folds, Guesser, Levels, Scored

import sys  # isort: skip

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["recordings", "places never seen", "the recording taken out", "confident crows", "same recordist, both sides"]
FEWEST_IN_A_STATE = 20
CONDITIONS = 50


class LessTheRecording(Leftover):
    """The fingerprint less what the recording's conditions and BirdNET's view of its quiet gaps say of it."""

    def __init__(self):
        super().__init__()
        columns = ColumnTransformer(
            [
                ("conditions", SimpleImputer(strategy="median"), slice(0, CONDITIONS)),
                ("gaps", PCA(DIRECTIONS // 2, random_state=SEED), slice(CONDITIONS, None)),
            ]
        )
        self.known = make_pipeline(columns, StandardScaler(), LinearRegression())


class Doubts:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.clips = Heard()
            self.task = self.clips.tasks()[0]
            self.folds = Folds(self.clips.person, self.task.label)
        c = self.clips
        self.shown = {"seven_measures": (Guesser, c.measures), "fingerprint": (Fingerprint, c.heard)}

    def _levels(self, chances, rows=None):
        c, task = self.clips, self.task
        rows = task.kept if rows is None else rows
        return Levels(chances[rows], task.label[rows], c.person[rows], task.classes)

    def places_never_seen(self, stage):
        """Each state guessed by a model that saw no recording made there and no recordist who recorded there."""
        c, task = self.clips, self.task
        states = sorted(set(c.state[task.kept]))
        chances = {name: np.full((len(c.person), 2), np.nan) for name in self.shown}
        for n, state in enumerate(states, 1):
            test = task.kept & (c.state == state)
            train = task.kept & ~test & ~np.isin(c.person, c.person[test])
            for name, (kind, rows) in self.shown.items():
                chances[name][test] = kind().fit(rows[train], task.label[train]).chances(rows[test])
            stage.update(n, len(states))
        found = {name: self._levels(values) for name, values in chances.items()}
        return {
            "states_held_out_one_at_a_time": len(states),
            "recordings_with_no_state_named": int((task.kept & (c.state == "")).sum()),
            "views": {name: levels.report() for name, levels in found.items()},
            "fingerprint_over_seven_measures": Gain(found["fingerprint"], found["seven_measures"]).report(),
            "by_state": self._by_state(found),
        }

    def _by_state(self, found):
        """Share of each state's recordists called western, by each view, for states with enough recordists."""
        c, task, kept = self.clips, self.task, self.task.kept
        tally = {}
        for s, p, t in zip(c.state[kept], c.person[kept], task.label[kept]):
            tally.setdefault((p, int(t)), Counter())[s] += 1
        home = {key: max(sorted(seen), key=seen.get) for key, seen in tally.items()}
        folded = {name: levels.folded for name, levels in found.items()}
        first = next(iter(folded.values()))
        state = np.array([home[p, t] for p, t in zip(first.person, first.truth)])
        out = {}
        for s, n in Counter(state[state != ""]).items():
            if n < FEWEST_IN_A_STATE:
                continue
            here = state == s
            side = Counter(first.truth[here]).most_common(1)[0][0]
            out[s] = {"side": SIDES[side], "recordists": int(here.sum())} | {
                f"called_west_by_{name}": round(float((f.chances[here, 0] > 0.5).mean()), 3) for name, f in folded.items()
            }
        return dict(sorted(out.items(), key=lambda item: -item[1]["called_west_by_fingerprint"]))

    def without_the_recording(self):
        """Two looks at the background in real recordings: take it out of the fingerprint, and show the call-trained model the gaps alone."""
        c, task = self.clips, self.task
        both = np.hstack([c.heard, c.conditions, c.gaps])
        less = self._levels(self.folds.held_out(both, task.label, c.person, LessTheRecording))
        plain, gaps = self.folds.held_out(c.heard, task.label, c.person, Fingerprint, also=[(c.gaps, c.person)])
        return {
            "fingerprint_less_conditions_and_gaps": less.report(),
            "over_plain_fingerprint": Gain(less, self._levels(plain)).report(),
            "model_trained_on_calls_shown_only_the_gaps": self._levels(gaps).report(),
        }

    def confident_crows(self):
        """The half of recordings whose calls BirdNET is surest are American Crow, trained and scored alone."""
        c, task = self.clips, self.task
        crow = c.table.crow_scores()
        cut = float(np.nanmedian(crow[task.kept]))
        sure = task.kept & (crow >= cut)
        label = np.where(sure, task.label, -1)
        folds, found = Folds(c.person, label), {}
        for name, (kind, rows) in self.shown.items():
            found[name] = self._levels(folds.held_out(rows, label, c.person, kind), sure)
        return {
            "crow_score_at_least": round(cut, 3),
            "recordings_west_and_east": [int((sure & (task.label == k)).sum()) for k in range(2)],
            "median_crow_score_west_and_east": [round(float(np.nanmedian(crow[task.label == k])), 3) for k in range(2)],
            "views": {name: levels.report() for name, levels in found.items()},
            "fingerprint_over_seven_measures": Gain(found["fingerprint"], found["seven_measures"]).report(),
        }

    def same_recordist(self):
        """People with recordings on both sides: are their western ones scored more western, by models that never saw them?"""
        c, task, out = self.clips, self.task, {}
        for name, (kind, rows) in self.shown.items():
            folded = self._levels(self.folds.held_out(rows, task.label, c.person, kind)).folded
            west = dict(zip(folded.person[folded.truth == 0], folded.chances[folded.truth == 0, 0]))
            east = dict(zip(folded.person[folded.truth == 1], folded.chances[folded.truth == 1, 0]))
            gap = np.array([west[p] - east[p] for p in sorted(set(west) & set(east))])
            rng = np.random.default_rng(SEED)
            draws = (rng.choice(gap, (DRAWS, len(gap))) > 0).mean(1)
            out[name] = {
                "recordists_on_both_sides": len(gap),
                "western_recordings_score_more_western": Scored._with_interval((gap > 0).mean(), draws),
                "mean_gap_in_chance_of_west": round(float(gap.mean()), 3),
            }
        return out


def main():
    doubts, results = Doubts(Run("0349 fingerprint regions, doubts", STAGES)), {}
    with doubts.run.stage("places never seen") as stage:
        results["places_never_seen"] = doubts.places_never_seen(stage)
    with doubts.run.stage("the recording taken out"):
        results["the_recording_taken_out"] = doubts.without_the_recording()
    with doubts.run.stage("confident crows"):
        results["confident_crows"] = doubts.confident_crows()
    with doubts.run.stage("same recordist, both sides"):
        results["same_recordist_both_sides"] = doubts.same_recordist()
    (HERE / "exploratory.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
