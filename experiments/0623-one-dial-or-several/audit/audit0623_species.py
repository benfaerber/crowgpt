"""Attack 6: is the interior West's own part, or the coast's, another bird in the cut-out?

Ravens and magpies are everywhere in the interior West. BirdNET's species scores are one straight-line layer on the
stored fingerprint, so they can be read off it. The distances again on recordings BirdNET is sure are an American
Crow and nothing else, and the species whose scores set the interior and the coast apart from where a blend would be.
"""

import sys

import numpy as np
from audit0623_common import FOUR, HERE, Regions, Reported, Rows  # isort: skip  puts the earlier audit on the path

from audit0349_species import Head, chance
from audit0623_where import Apart, Space, Units

C3, I3, E3 = 0, 1, 2
C4, I4, P4, E4 = 0, 1, 2, 3
SURE = 0.9
RIVAL = 0.1
OTHERS = ("Common Raven", "Chihuahuan Raven", "Black-billed Magpie", "Fish Crow", "Steller's Jay", "Pinyon Jay", "Clark's Nutcracker")


class Attack:
    def __init__(self):
        self.r = r = Rows()
        self.regions = Regions(r.lat, r.lng)
        self.head = Head()
        self.scores = self.head.scores(np.asarray(r.heard, "f8"))
        self.crow = chance(self.scores[:, self.head.column("American Crow")])
        rest = self.scores.copy()
        rest[:, self.head.column("American Crow")] = -np.inf
        self.rival = chance(rest.max(1))

    def what_else_is_heard(self):
        """Share of each class's recordings where BirdNET is sure of an American Crow, and where it hears something else."""
        four, out = self.regions.four, {}
        rows = {
            "american_crow_at_0.9_or_more": self.crow >= SURE,
            "any_other_species_above_0.1": self.rival > RIVAL,
            "sure_crow_and_nothing_else_above_0.1": (self.crow >= SURE) & (self.rival <= RIVAL),
        } | {f"{name}_above_0.1": chance(self.scores[:, self.head.column(name)]) > RIVAL for name in OTHERS if name in self.head.names}
        for name, mine in rows.items():
            out[name] = dict(zip(FOUR, [float(mine[four == c].mean()) for c in range(4)]))
        return out

    def clean_crows(self):
        """The distances among recordings BirdNET calls an American Crow at 0.9 or more with no other species above 0.1."""
        r, out = self.r, {}
        for name, clean in (
            ("sure_crow_and_nothing_else_above_0.1", (self.crow >= SURE) & (self.rival <= RIVAL)),
            ("nothing_else_above_0.02", self.rival <= 0.02),
        ):
            three, four = np.where(clean, self.regions.three, -1), np.where(clean, self.regions.four, -1)
            out[name] = {
                "recordings_cal_int_coast_east": [int((four == c).sum()) for c in range(4)],
                "interior_west": Apart(Units(Space().fit(r.heard, three)(r.heard), r.person, three)).where(E3, C3, I3),
                "northwest_coast": Apart(Units(Space().fit(r.heard, four)(r.heard), r.person, four)).where(E4, C4, P4),
            }
        return out

    def leanings(self, most=10):
        """The species whose scores are furthest, in spreads, from where a blend of California and the East would put them."""
        r, four, out = self.r, self.regions.four, {}
        units = Units(self.scores, r.person, four)
        means = np.array([units.mean[units.cls == c].mean(0) for c in range(4)])
        spread = np.sqrt(np.mean([units.mean[units.cls == c].var(0) for c in range(4)], 0)) + 1e-9
        level = chance(self.scores).mean(0)
        for name, middle, along in (("interior_west", I4, 0.41), ("northwest_coast", P4, 1.0)):
            gap = (means[middle] - ((1 - along) * means[E4] + along * means[C4])) / spread
            order = np.argsort(-gap)
            out[name] = {
                "scores_higher_than_a_blend_would": [
                    {"species": self.head.names[k], "spreads": float(gap[k]), "mean_chance": float(level[k])} for k in order[:most]
                ],
                "american_crow_against_a_blend_in_spreads": float(gap[self.head.column("American Crow")]),
            }
        return out


if __name__ == "__main__":
    STEPS = ("what_else_is_heard", "clean_crows", "leanings")
    Reported("0623 audit: another bird in the cut", HERE / "species.json").run(Attack(), sys.argv[1:] or STEPS)
