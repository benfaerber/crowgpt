"""How well each version of the calls still gives the region away, read by models taught on the untouched ones."""

import numpy as np
from fingerprints import Fingerprint  # isort: skip

from guessing import Folds, Scored


class Reading:
    """Every version scored on the same rows by the model that never heard the row's recordist."""

    def __init__(self, person, label, classes, stored, versions, rows):
        self.classes = list(classes)
        folds = Folds(person, label)
        names = list(versions)
        also = [(versions[name], person) for name in names]
        first, *rest = folds.held_out(stored, label, person, kind=Fingerprint, also=also)
        self.rows = np.flatnonzero(rows & (label >= 0))
        self.label = label[self.rows]
        self.chances = {"stored": first[self.rows], **{name: c[self.rows] for name, c in zip(names, rest)}}
        self.scored = Scored(self.label, person[self.rows], self.classes)
        self.everywhere = Scored(label[label >= 0], person[label >= 0], self.classes).balanced(
            first[label >= 0].argmax(1)
        )

    def right(self, name):
        return self.scored.balanced(self.chances[name].argmax(1))

    def ranked(self, name):
        return self.scored.ranked(self.chances[name][:, 0])

    def lost(self, name, against="again"):
        """How much less often a version is right than another, over the same resamples."""
        first = self.scored.balanced_values(self.chances[against].argmax(1))
        second = self.scored.balanced_values(self.chances[name].argmax(1))
        return self.scored.gain(first, second)

    def leaning(self, name):
        """The average chance of the first class given to each class's rows."""
        return {
            c: round(float(self.chances[name][self.label == k, 0].mean()), 3) for k, c in enumerate(self.classes)
        }

    def report(self):
        names = list(self.chances)
        out = {
            "rows": len(self.rows),
            "rows_by_class": {c: int((self.label == k).sum()) for k, c in enumerate(self.classes)},
            "stored_on_every_recording": self.everywhere,
            "right": {name: self.right(name) for name in names},
            "lost_against_again": {name: self.lost(name) for name in names if name not in ("stored", "again")},
        }
        if len(self.classes) == 2:
            out["ranked"] = {name: self.ranked(name) for name in names}
            out[f"chance_of_{self.classes[0]}_by_true_class"] = {name: self.leaning(name) for name in names}
        return out


class Untaught:
    """Rows of a place the model is never taught, read by one model from everyone who never recorded there."""

    def __init__(self, person, label, stored, there):
        taught = (label >= 0) & ~np.isin(person, np.unique(person[there]))
        self.there = there
        self.model = Fingerprint().fit(stored[taught], label[taught])

    def called_first(self, heard):
        """The share of those rows the model gives to its first class."""
        return round(float((self.model.chances(heard[self.there]).argmax(1) == 0).mean()), 3)


class Verdict:
    """The plan's bars, read off the West-or-East report."""

    AGAIN_WITHIN = 0.01
    ENVELOPE_UNDER = 0.65
    LOSS_AT_MOST = 0.05
    LOSS_CEILING = 0.10
    CARRIED_OVER = 0.75
    ERASED_UNDER = 0.60

    def __init__(self, report):
        right, lost = report["right"], report["lost_against_again"]
        self.stored, self.again = right["stored"][0], right["again"][0]
        self.envelope, self.codec = right["envelope"][0], right["codec"][0]
        self.loss, _, self.loss_high = lost["codec"]

    @property
    def works(self):
        return abs(self.stored - self.again) <= self.AGAIN_WITHIN and self.envelope < self.ENVELOPE_UNDER

    def read(self):
        if not self.works:
            return "the check did not work"
        if self.codec < self.ERASED_UNDER:
            return "erased"
        if self.loss <= self.LOSS_AT_MOST and self.loss_high < self.LOSS_CEILING and self.codec > self.CARRIED_OVER:
            return "carried"
        return "partly"

    def report(self):
        return {
            "the_check_works": bool(self.works),
            "again_minus_stored": round(self.again - self.stored, 3),
            "envelope": self.envelope,
            "codec": self.codec,
            "lost_through_the_codec": [self.loss, self.loss_high],
            "the_codec": self.read(),
        }
