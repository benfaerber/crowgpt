"""A stranger's calls in a recording's own background: whose side does a model hear in them?"""

import numpy as np

from fingerprints import SIDES, Scored

GROUPS = ("West", "East")


class Twins:
    """Twins scored for the voice by the model that never saw the donor, for the background by the one that never saw the host."""

    def __init__(self, side, person, donor, donor_person, folds):
        self.side, self.person, self.folds = side, person, folds
        self.donor_person = donor_person
        self.donor_side = np.where(donor >= 0, side[np.maximum(donor, 0)], -1)
        self.sided = (side >= 0) & (self.donor_side >= 0)
        self.unseen = folds.of(person) == folds.of(donor_person)
        self.voice, self.background = {}, {}

    def hear(self, view):
        """Score a view's twins both ways; returns the real recordings' own held-out chances."""
        real, by_host, by_donor = self.folds.held_out(
            view.rows,
            self.side,
            self.person,
            view.kind,
            also=[(view.twins, self.person), (view.twins, self.donor_person)],
        )
        self.background[view.name], self.voice[view.name] = by_host[:, 0], by_donor[:, 0]
        return real

    def report(self):
        rows = self.sided & np.all([np.isfinite(s) for s in [*self.voice.values(), *self.background.values()]], 0)
        neither = rows & self.unseen
        return {
            "twins": int(rows.sum()),
            "twins_by_host_and_donor_side": {
                f"{h} background, {d} stranger": int((rows & (self.side == a) & (self.donor_side == b)).sum())
                for a, h in enumerate(SIDES)
                for b, d in enumerate(SIDES)
            },
            "voice": Voice(self, rows).report(),
            "background": Background(self, rows).report(),
            "twins_seen_by_neither_model": int(neither.sum()),
            "voice_seen_by_neither": Voice(self, neither).report(),
            "background_seen_by_neither": Background(self, neither).report(),
        }


class Reading:
    """One question asked of the twins, with the other side held fixed and the asked-about recordist weighing the same."""

    scores = fixed = asked = who = None

    def __init__(self, twins, rows):
        self.rows = rows
        self.west = {name: score[rows] for name, score in getattr(twins, self.scores).items()}
        fixed, asked = getattr(twins, self.fixed)[rows], getattr(twins, self.asked)[rows]
        self.scored = Scored(2 * fixed + asked, getattr(twins, self.who)[rows], GROUPS)

    def values(self, name):
        """Within each fixed group, the chance a western row scores more western than an eastern one, and their average."""
        groups = [self.scored.ranked_values(self.west[name], 2 * g, 2 * g + 1) for g in range(len(GROUPS))]
        return groups, tuple(sum(part) / len(groups) for part in zip(*groups))

    def report(self):
        out, averages = {}, {}
        for name in self.west:
            groups, averages[name] = self.values(name)
            out[name] = {f"{group} {self.label}": self.scored._with_interval(*g) for group, g in zip(GROUPS, groups)}
            out[name]["average"] = self.scored._with_interval(*averages[name])
        first = next(iter(averages))
        for name in list(averages)[1:]:
            out[f"{name}_over_{first}"] = self.scored.gain(averages[name], averages[first])
        return out


class Voice(Reading):
    """Host's side fixed: does a western stranger score more western than an eastern one?"""

    scores, fixed, asked, who, label = "voice", "side", "donor_side", "donor_person", "backgrounds"


class Background(Reading):
    """Stranger's side fixed: does a twin in a western background score more western than one in an eastern?"""

    scores, fixed, asked, who, label = "background", "donor_side", "side", "person", "strangers"
