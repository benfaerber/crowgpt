"""After the planned run: which measures and which conditions the West-or-East guess leans on. Not in PLAN.md."""

import json

import numpy as np
from regionset import HERE, NAMES, SIDES, Clips  # isort: skip

from guessing import Folds, Guesser, Scored

CONDITIONS = {
    "background spectrum": list(range(0, 18)) + list(range(30, 48)),
    "noise and level": [18, 19, 48, 49],
    "season": [20, 21, 22, 23],
    "hour": [24, 25, 26],
    "file format": [27, 28, 29],
}


class Leanings:
    def __init__(self):
        self.clips = Clips()
        self.task = self.clips.tasks()[0]
        self.folds = Folds(self.clips.person, self.task.label)

    def _one_recording(self, x):
        c, task = self.clips, self.task
        chances = self.folds.held_out(x, task.label, c.person)
        scored = Scored(task.label[task.kept], c.person[task.kept], task.classes)
        return scored.balanced(chances[task.kept].argmax(1))

    def weights(self):
        """Each measure's pull towards West, in the model's own standardised units."""
        c, task = self.clips, self.task
        model = Guesser().fit(c.measures[task.kept], task.label[task.kept]).model[-1]
        return {name: round(float(-w), 3) for name, w in zip(NAMES, model.coef_[0])}

    def one_measure_at_a_time(self):
        return {name: self._one_recording(self.clips.measures[:, [k]]) for k, name in enumerate(NAMES)}

    def without_one_measure(self):
        every = list(range(len(NAMES)))
        return {name: self._one_recording(self.clips.measures[:, [j for j in every if j != k]]) for k, name in enumerate(NAMES)}

    def conditions_by_kind(self):
        return {name: self._one_recording(self.clips.conditions[:, columns]) for name, columns in CONDITIONS.items()}

    def row_by_row(self):
        """Real calls and twins ranked one row at a time, so the two can be set side by side."""
        c, task = self.clips, self.task
        real, *twins = self.folds.held_out(c.measures, task.label, c.person, also=[(twin, c.person) for twin in c.twins])
        kept = task.kept
        out = {"real_calls": Scored(task.label[kept], np.flatnonzero(kept), SIDES).ranked(real[kept, 0])}
        west = np.concatenate([twin[:, 0] for twin in twins])
        donor = np.concatenate([np.where(rows >= 0, task.label[rows], -1) for rows in c.donor])
        known = np.isfinite(west) & (np.tile(task.label, len(twins)) >= 0) & (donor >= 0)
        out["twins_by_their_donor"] = Scored(donor[known], np.flatnonzero(known), SIDES).ranked(west[known])
        return out


def main():
    found = Leanings()
    results = {
        "pull_towards_west": found.weights(),
        "one_measure_at_a_time": found.one_measure_at_a_time(),
        "without_one_measure": found.without_one_measure(),
        "conditions_by_kind": found.conditions_by_kind(),
        "western_scores_more_western_row_by_row": found.row_by_row(),
    }
    (HERE / "exploratory.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
