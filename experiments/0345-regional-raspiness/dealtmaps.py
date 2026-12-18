"""Maps with no geography, and maps with a rougher West planted, to see what test 1 can find."""

from multiprocessing import Pool

import numpy as np
from callmap import HARMONIC, CallRecordings  # isort: skip

from tests import AcrossArchives, MapScore

WORKERS = 12
WEST_SPREADS = -0.70


class Maps:
    """Run in each worker, which holds its own copy of the voices."""

    pairs = spread = None

    @classmethod
    def load(cls):
        recordings = CallRecordings()
        values = recordings.measure(HARMONIC)
        cls.pairs = [(a, b) for _, a, b in AcrossArchives(recordings).pairs(values)]
        cls.spread = float(recordings.voices_of(values).spread[0])

    @classmethod
    def dealt(cls, seed):
        return cls._passes(cls._deal(seed, 345))

    @classmethod
    def planted(cls, seed):
        rough = WEST_SPREADS * cls.spread
        return cls._passes(
            [tuple(v.shifted(v.side != "East", 0, rough) for v in pair) for pair in cls._deal(seed, 346)]
        )

    @classmethod
    def _deal(cls, seed, stream):
        rng = np.random.default_rng([stream, seed])
        return [(a.dealt(rng), b.dealt(rng)) for a, b in cls.pairs]

    @staticmethod
    def _passes(pairs):
        return tuple(bool(MapScore(a, b).interval()[0] > 0) for a, b in pairs)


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
            "no_geography": self._tally(dealt),
            "planted_west": self._tally(planted) | {"west_lowered_by_spreads": WEST_SPREADS},
        }

    @staticmethod
    def _tally(found):
        return {
            "maps": len(found),
            "passing_from_A_to_B": int(sum(a for a, _ in found)),
            "passing_from_B_to_A": int(sum(b for _, b in found)),
            "passing_both": int(sum(a and b for a, b in found)),
        }

    def _each(self, results):
        out = []
        for result in results:
            out.append(result)
            self.tick()
        return out
