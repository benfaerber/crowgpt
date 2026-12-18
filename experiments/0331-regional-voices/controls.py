"""Maps with no geography, and maps with a planted group, to see what the test accepts."""

from multiprocessing import Pool

import numpy as np
from cuts import Cut, DataDrawn
from hexvoices import PITCH, Recordings
from scoring import Skill, Trial

DEALS = 2
WORKERS = 12
WEST_SHIFT = -0.64
THIRD = "South"


class Maps:
    """Run in each worker, which holds its own copy of the voices."""

    voices = None

    @classmethod
    def load(cls):
        cls.voices = Recordings().voices()

    @classmethod
    def accepted(cls, voices):
        return Skill(Trial(voices, [DataDrawn()], deals=DEALS)).groups_accepted()

    @classmethod
    def dealt(cls, seed):
        return cls.accepted(cls.voices.dealt(np.random.default_rng([331, seed])))

    @classmethod
    def planted(cls, job):
        seed, shift = job
        voices = cls.voices.dealt(np.random.default_rng([332, seed]))
        voices = voices.shifted(voices.side == "West", PITCH, WEST_SHIFT)
        third = voices.region == THIRD
        voices = voices.shifted(third, PITCH, shift)
        cut = Cut(voices)
        group = cut.labels(3)[cut.home]
        overlap = max(
            (third & (group == g)).sum() / (third | (group == g)).sum() for g in range(3)
        )
        return shift, cls.accepted(voices), float(overlap)


class Controls:
    SHIFTS = (0.2, 0.3, 0.5)
    DEALT, PLANTED = 200, 50

    def __init__(self, tick=None):
        self.tick = tick or (lambda: None)

    @property
    def jobs(self):
        return self.DEALT + self.PLANTED * len(self.SHIFTS)

    def run(self):
        with Pool(WORKERS, initializer=Maps.load) as pool:
            dealt = self._each(pool.imap_unordered(Maps.dealt, range(self.DEALT)))
            jobs = [(seed, s) for s in self.SHIFTS for seed in range(self.PLANTED)]
            planted = self._each(pool.imap_unordered(Maps.planted, jobs))
        return {
            "no_geography": {
                "maps": len(dealt),
                "accepting_two_or_more": int(np.sum(np.array(dealt) >= 2)),
                "groups_accepted": {str(k): int(dealt.count(k)) for k in sorted(set(dealt))},
            },
            "planted_third_group": {
                str(shift): self._found([p for p in planted if p[0] == shift])
                for shift in self.SHIFTS
            },
        }

    def _each(self, results):
        out = []
        for result in results:
            out.append(result)
            self.tick()
        return out

    @staticmethod
    def _found(runs):
        accepted = np.array([r[1] for r in runs])
        overlap = np.array([r[2] for r in runs])
        return {
            "maps": len(runs),
            "west_accepted": round(float(np.mean(accepted >= 2)), 2),
            "third_accepted": round(float(np.mean(accepted >= 3)), 2),
            "third_accepted_and_in_the_right_place": round(
                float(np.mean((accepted >= 3) & (overlap >= 0.5))), 2
            ),
            "median_overlap_with_planted": round(float(np.median(overlap)), 2),
        }
