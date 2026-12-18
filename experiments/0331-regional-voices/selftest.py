"""Made-up maps with known answers, on the real layout of people and places."""

import numpy as np
from cuts import DataDrawn
from hexvoices import Recordings
from rivals import Borderless
from scoring import Skill, Trial


class MadeUp:
    """Noise in every measure, with whatever is planted on top."""

    def __init__(self, layout, seed):
        self.layout = layout
        self.rng = np.random.default_rng(seed)
        self.x, self.y = layout.centre.T

    def noise(self):
        return self.layout.with_values(self.rng.normal(size=self.layout.values.shape))

    def nothing(self):
        return self.noise()

    def three_groups(self):
        voices = self.noise()
        voices = voices.shifted(self.x < -1100, 2, -0.6)
        voices = voices.shifted(self.x < -1100, 5, 0.4)
        return voices.shifted((self.x > 600) & (self.y > 0), 0, 0.5)

    def gradient(self):
        voices = self.noise()
        values = voices.values.copy()
        values[:, 2] += 0.6 * self.x / 2000
        return voices.with_values(values)


def main():
    layout = Recordings().voices()
    print(len(layout), "voices,", len(np.unique(layout.person)), "people")
    for seed in range(3):
        made = MadeUp(layout, seed)
        for name in ("nothing", "three_groups", "gradient"):
            smooth = Borderless()
            skill = Skill(Trial(getattr(made, name)(), [DataDrawn(), smooth], deals=2))
            groups = skill.groups_accepted()
            print(
                f"{name:13s} seed {seed}: {groups} groups accepted,",
                "skill", skill.of(DataDrawn.name(max(groups, 2))),
                "no borders", skill.of(Borderless.NAME),
                "borderless minus groups", skill.of(Borderless.NAME, against=DataDrawn.name(groups)),
                dict(smooth.chosen),
            )


if __name__ == "__main__":
    main()
