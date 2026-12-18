"""Maps with the answer planted both ways, to see how often the verdict rule reads each one right."""

from multiprocessing import Pool

import numpy as np
from patchgap import ARCHIVES, PUBLISHED, Sample  # isort: skip

from birdlists import Checklists
from checks import Checks, Verdict
from extract import Detections

WORKERS = 12
MAPS = 200


class Truths:
    """Run in each worker, which holds its own copy of the sample."""

    sample = checks = pitch = unit = None

    @classmethod
    def load(cls):
        cls.sample = s = Sample()
        cls.checks = Checks(s, Checklists(), Detections())
        cls.pitch = s.pitch[:, 0]
        cls.inside = (s.patch | s.around) & np.isfinite(cls.pitch)
        keys = np.char.add(np.char.add(s.person[cls.inside], "|"), s.archive[cls.inside])
        cls.units, cls.unit = np.unique(keys, return_inverse=True)
        cls.unit_archive = np.array([k.split("|")[1] for k in cls.units])
        count = np.bincount(cls.unit)
        cls.mean = np.bincount(cls.unit, cls.pitch[cls.inside]) / count
        cls.left = cls.pitch[cls.inside] - cls.mean[cls.unit]
        patch_people = len(np.unique(s.person[s.patch & cls.inside]))
        country_people = len(np.unique(s.person[s.patch & cls.checks.country & cls.inside]))
        cls.country_shift = PUBLISHED * patch_people / country_people

    @classmethod
    def _dealt(cls, seed, stream):
        """Each person's average swapped among the people of the same archive, their own scatter kept."""
        rng = np.random.default_rng([stream, seed])
        mean = cls.mean.copy()
        for archive in ARCHIVES:
            mine = np.flatnonzero(cls.unit_archive == archive)
            mean[mine] = cls.mean[rng.permutation(mine)]
        values = cls.pitch.copy()
        values[cls.inside] = mean[cls.unit] + cls.left
        return values

    @classmethod
    def everyone(cls, seed):
        values = cls._dealt(seed, 346)
        values[cls.sample.patch] += PUBLISHED
        return Verdict(cls.checks.all(values)).reading()

    @classmethod
    def country_only(cls, seed):
        values = cls._dealt(seed, 347)
        values[cls.sample.patch & cls.checks.country] += cls.country_shift
        return Verdict(cls.checks.all(values)).reading()

    @classmethod
    def nothing(cls, seed):
        return Verdict(cls.checks.all(cls._dealt(seed, 348))).reading()


class Planted:
    KINDS = (
        ("the_whole_patch_is_high", "everyone"),
        ("only_fish_crow_country_is_high", "country_only"),
        ("no_gap_at_all", "nothing"),
    )

    def __init__(self, tick=None):
        self.tick = tick or (lambda: None)

    @property
    def jobs(self):
        return MAPS * len(self.KINDS)

    def run(self):
        out = {}
        with Pool(WORKERS, initializer=Truths.load) as pool:
            for name, method in self.KINDS:
                readings = []
                for reading in pool.imap_unordered(getattr(Truths, method), range(MAPS)):
                    readings.append(reading)
                    self.tick()
                out[name] = {"maps": MAPS} | {
                    kind: readings.count(kind) for kind in (Verdict.NOT, Verdict.MOSTLY, Verdict.OPEN)
                }
        return out
