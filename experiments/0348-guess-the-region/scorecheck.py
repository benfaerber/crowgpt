"""The scoring checked on made-up rows, where the right answer is known."""

import numpy as np
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

from guessing import Folds, Guesser, PerRecordist, Scored


class MadeUp:
    """Recordists with a few rows each; one measure carries the class by a known amount."""

    def __init__(self, shift, people=600, seed=1):
        rng = np.random.default_rng(seed)
        rows = rng.integers(1, 6, people)
        self.person = np.repeat([f"p{k}" for k in range(people)], rows)
        self.truth = np.repeat(rng.random(people) < 0.25, rows).astype(int)
        own = np.repeat(rng.normal(0, 1, people), rows)
        self.x = np.column_stack([own + rng.normal(0, 1, len(own)) + shift * self.truth, rng.normal(0, 1, len(own))])


def checks():
    one = MadeUp(shift=1.0, people=400)
    single = np.array([True] + list(one.person[1:] != one.person[:-1]))
    truth, person, score = one.truth[single], one.person[single], one.x[single, 0]
    scored = Scored(truth, person, ["no", "yes"])
    yield "ranking matches roc_auc_score", abs(scored.ranked(-score)[0] - roc_auc_score(truth == 0, -score)) < 2e-3
    tied = np.round(score)
    yield "ranking counts ties as half", abs(scored.ranked(-tied)[0] - roc_auc_score(truth == 0, -tied)) < 2e-3
    guess = (score > 0.5).astype(int)
    yield "balanced matches sklearn, one row each", abs(scored.balanced(guess)[0] - balanced_accuracy_score(truth, guess)) < 2e-3

    for shift, low, high in ((0.0, 0.44, 0.56), (1.5, 0.66, 0.9)):
        made = MadeUp(shift)
        chances = Folds(made.person, made.truth).held_out(made.x, made.truth, made.person, Guesser)
        value, lower, upper = Scored(made.truth, made.person, ["no", "yes"]).balanced(chances.argmax(1))
        yield f"shift {shift}: balanced accuracy {value} in {low} to {high}", low < value < high and lower <= value <= upper
        folded = PerRecordist(chances, made.truth, made.person)
        yield f"shift {shift}: one row per recordist", len(folded.truth) == len(set(made.person))
        if shift:
            many = Scored(folded.truth, folded.person, ["no", "yes"]).balanced(folded.chances.argmax(1))[0]
            yield f"shift {shift}: a recordist is guessed at least as well as a row ({many} against {value})", many >= value - 0.01


if __name__ == "__main__":
    failed = [name for name, passed in checks() if print("ok  " if passed else "FAIL", name) or not passed]
    raise SystemExit(1 if failed else 0)
