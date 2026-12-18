"""Say what a cut of the map looks like: who is in each group, where, and how they sound."""

from collections import Counter

import numpy as np
from hexvoices import NAMES, PITCH, HexGrid

SETTLED = 0.8


class Description:
    def __init__(self, recordings, voices, borders):
        self.recordings, self.voices, self.borders = recordings, voices, borders
        self.cut = cut = borders.cut
        self.label = self._west_to_east(cut, borders.labels)
        self.mine = self.label[cut.home]
        grid = HexGrid()
        centres = np.array([grid.centre(tuple(c)) for c in recordings.cell])
        self.place = self.label[cut.nearest(centres)]

    @staticmethod
    def _west_to_east(cut, label):
        x = [
            np.average(cut.centres[label == g, 0], weights=cut.people[label == g])
            for g in range(label.max() + 1)
        ]
        return np.argsort(np.argsort(x))[label]

    def groups(self):
        middle = np.nanmean(self.recordings.raw[:, PITCH])
        spread = self.voices.spread[PITCH]
        everywhere = Counter(s for s in self.recordings.state if s)
        out = []
        for g in range(self.label.max() + 1):
            average = np.nanmean(self.voices.values[self.mine == g], 0)
            states = Counter(s for s in self.recordings.state[self.place == g] if s)
            out.append(
                {
                    "group": g,
                    "people": len(np.unique(self.voices.person[self.mine == g])),
                    "voices": int((self.mine == g).sum()),
                    "hexagons": int((self.label == g).sum()),
                    "settled_hexagons": int(
                        ((self.label == g) & (self.borders.settled >= SETTLED)).sum()
                    ),
                    "pitch_hz": round(float(440 * 2 ** ((middle + spread * average[PITCH]) / 12)), 1),
                    "average_in_spreads": {m: round(float(v), 3) for m, v in zip(NAMES, average)},
                    "states": {
                        s: [n, round(n / everywhere[s], 2)] for s, n in states.most_common(14)
                    },
                }
            )
        return out

    def chart(self):
        cut = self.cut
        return {
            "groups": int(self.label.max() + 1),
            "pitch_spread_semitones": round(float(self.voices.spread[PITCH]), 3),
            "hexagons": [
                {
                    "q": int(c[0]),
                    "r": int(c[1]),
                    "x": round(float(x)),
                    "y": round(float(-y)),
                    "people": int(n),
                    "group": int(g),
                    "settled": round(float(s), 3),
                }
                for c, (x, y), n, g, s in zip(
                    cut.cells, cut.centres, cut.people, self.label, self.borders.settled
                )
            ],
        }

    def summary(self):
        settled = self.borders.settled
        return {
            "groups": self.groups(),
            "same_group_when_people_are_drawn_again": round(float(np.mean(self.borders.alike)), 3),
            "settled_hexagons": int((settled >= SETTLED).sum()),
            "hexagons": len(self.label),
        }
