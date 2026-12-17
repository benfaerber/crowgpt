"""Score the held-out birds once, then the label-only questions.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/run.py
"""

import json
import os
import sys
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from choose import CHOSEN, load  # noqa: E402
from colony import CHORUS, DEVELOPMENT, HERE, WINDOW, Colony  # noqa: E402
from exchanges import Answers, Companions, Openers, Sequences, holm  # noqa: E402
from rule import LeaveOneBirdOut, Rule, Verdict  # noqa: E402


class Primary:
    def __init__(self, table):
        chosen = json.loads(CHOSEN.read_text())["chosen"]
        self.recipe = chosen["representation"], chosen["ridge"]
        self.table = table
        self.birds = sorted(set(table.bird))
        self.held = LeaveOneBirdOut(table, [b for b in self.birds if b not in DEVELOPMENT], self.birds)

    def rule(self, of="call"):
        return Rule(*self.recipe, of)

    def judge(self, test=None, answered=None, wait=None, keep=None, draws=2000):
        test = test or self.held
        if keep is not None:
            answered = (self.table.answered if answered is None else answered) & keep
            wait = np.where(keep, self.table.wait if wait is None else wait, -1.0)
        score = test.scores(self.rule(), answered, wait)
        control = test.scores(self.rule("before"), answered, wait)
        return Verdict(test, test.fair(answered, wait)).judge(score, control, draws)

    def main(self):
        score, control = self.held.scores(self.rule()), self.held.scores(self.rule("before"))
        verdict = Verdict(self.held, self.held.fair())
        result = verdict.judge(score, control)
        each, other = verdict.fair.each(score), verdict.fair.each(control)
        colony = self.table.colony[self.held.rows][verdict.fair.events]
        result["by_colony"] = {c: [float(each[colony == c].mean()), float(other[colony == c].mean()),
                                   int((colony == c).sum())] for c in sorted(set(colony))}
        result["by_bird"] = {b: [float(each[verdict.bird == b].mean()), int((verdict.bird == b).sum())]
                             for b in sorted(set(verdict.bird))}
        result["mean_over_birds"] = float(np.mean([v[0] for v in result["by_bird"].values()]))
        return result


class Sensitivity:
    def __init__(self, primary):
        self.primary, self.table = primary, primary.table
        self.openings = self.table.openings

    def any_other_bird(self):
        full = np.array([o.label.end + WINDOW <= o.recording.seconds for o in self.openings])
        heard = np.array([any(x.is_call_by_other(o.bird) for x in o.recording.after(o.label.end)
                              if x.start <= o.label.end + WINDOW) for o in self.openings])
        return self.primary.judge(answered=heard, wait=np.ones(len(full)), keep=full)

    def named_only(self):
        named = np.array([o.answered and o.next.who != CHORUS for o in self.openings])
        return self.primary.judge(answered=named)

    def undisturbed(self):
        return self.primary.judge(keep=np.array([not o.recording.disturbed(o.label.start) for o in self.openings]))

    def clear_calls(self):
        return self.primary.judge(keep=self.table.sounds["height"] >= 6)

    def colony_transfer(self):
        home = sorted(set(self.table.bird[self.table.colony == "Strasbourg"]))
        away = sorted(set(self.table.bird[self.table.colony == "Cambridge"]))
        return self.primary.judge(LeaveOneBirdOut(self.table, away, home))

    def every_bird(self):
        return self.primary.judge(LeaveOneBirdOut(self.table, self.primary.birds, self.primary.birds))

    def plain(self, score):
        test, control = self.primary.held, self.primary.held.scores(self.primary.rule("before"))
        return Verdict(test, test.fair()).judge(score, control)

    def covariates(self):
        return self.plain(self.primary.held.scores(Rule(self.primary.recipe[0], 0.01, "covariates")))

    def loudness(self):
        return self.plain(self.table.sounds["height"][self.primary.held.rows])

    def unadjusted(self):
        return self.plain(self.primary.held.scores(Rule(*self.primary.recipe, "call", False)))

    def all(self):
        names = ("any_other_bird", "named_only", "undisturbed", "clear_calls", "colony_transfer",
                 "every_bird", "covariates", "loudness", "unadjusted")
        return {name: getattr(self, name)() for name in names}


def main():
    table, colony = load(), Colony()
    primary = Primary(table)
    result = {"recipe": primary.recipe, "counts": colony.counts(), "primary": primary.main(),
              "sensitivity": Sensitivity(primary).all(),
              "S1_answered": Answers(colony).test(), "S2_after_answer": Openers(colony).test(),
              "S3_companion": Companions(colony).test(), "S4_slowing": Sequences(colony).test()}
    result["holm"] = holm({
        "S1": result["S1_answered"]["p"],
        "S2": result["S2_after_answer"]["chorus_is_not_a_call"]["after_answer"]["p"],
        "S3": result["S3_companion"]["p"],
        "S4": result["S4_slowing"]["last_longer_than_first"]["p"]})
    (HERE / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
