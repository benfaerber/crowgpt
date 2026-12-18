"""Maps with no geography, and maps with a planted Florida, to see what test 1 can find."""

from multiprocessing import Pool

import numpy as np
from pitchmap import PitchRecordings, SmoothCut, SmoothDrawn  # isort: skip

from outlines import Outlines
from places import Albers
from scoring import Skill, Trial

DEALS = 2
WORKERS = 12
WEST_SPREADS, FLORIDA_SPREADS = -0.64, -0.32
FOUND = 0.5
DEEPEST = 10


class Maps:
    """Run in each worker, which holds its own copy of the voices."""

    voices = florida = spread = None

    @classmethod
    def load(cls):
        cls.voices = PitchRecordings().voices()
        cls.spread = float(cls.voices.spread[0])
        shapes = Outlines(Albers())
        cls.florida = np.array(
            [shapes.state_of(a, b) == "Florida" for a, b in zip(cls.voices.lat, cls.voices.lng)]
        )

    @staticmethod
    def accepted(voices):
        return Skill(Trial(voices, [SmoothDrawn()], deals=DEALS)).groups_accepted(drawn=SmoothDrawn)

    @classmethod
    def dealt(cls, seed):
        return cls.accepted(cls.voices.dealt(np.random.default_rng([344, seed])))

    @classmethod
    def planted(cls, seed):
        voices = cls.voices.dealt(np.random.default_rng([345, seed]))
        voices = voices.shifted(voices.side == "West", 0, WEST_SPREADS * cls.spread)
        voices = voices.shifted(cls.florida, 0, FLORIDA_SPREADS * cls.spread)
        accepted, cut = cls.accepted(voices), SmoothCut(voices)
        first = next((k for k in range(2, DEEPEST + 1) if cls._overlap(cut, k) >= FOUND), None)
        return accepted, first, bool(accepted > 1 and cls._overlap(cut, accepted) >= FOUND)

    @classmethod
    def _overlap(cls, cut, groups):
        mine = cut.labels(groups)[cut.home]
        return max(
            (cls.florida & (mine == g)).sum() / (cls.florida | (mine == g)).sum() for g in range(groups)
        )


class Controls:
    DEALT, PLANTED = 200, 50

    def __init__(self, tick=None):
        self.tick = tick or (lambda: None)

    @property
    def jobs(self):
        return self.DEALT + self.PLANTED

    def run(self):
        with Pool(WORKERS, initializer=Maps.load) as pool:
            dealt = self._each(pool.imap_unordered(Maps.dealt, range(self.DEALT)))
            planted = self._each(pool.imap_unordered(Maps.planted, range(self.PLANTED)))
        return {
            "no_geography": {
                "maps": len(dealt),
                "accepting_two_or_more": int(sum(k >= 2 for k in dealt)),
                "groups_accepted": self._tally(dealt),
            },
            "planted_florida": {
                "maps": len(planted),
                "west_lowered_by_spreads": WEST_SPREADS,
                "florida_lowered_by_spreads": FLORIDA_SPREADS,
                "groups_accepted": self._tally([accepted for accepted, _, _ in planted]),
                "florida_is_a_group_of_the_accepted_map": int(sum(found for _, _, found in planted)),
                "groups_needed_before_florida_separates": self._tally(
                    [first or "never" for _, first, _ in planted]
                ),
            },
        }

    @staticmethod
    def _tally(found):
        return {str(k): found.count(k) for k in sorted(set(found), key=str)}

    def _each(self, results):
        out = []
        for result in results:
            out.append(result)
            self.tick()
        return out
