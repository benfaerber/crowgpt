"""0331's voices and cut on pitch alone, each recording tagged with its archive."""

import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "experiments" / HERE.name
sys.path.insert(0, str(ROOT / "experiments" / "0331-regional-voices"))

from follow import SmoothCut, SmoothDrawn  # noqa: E402,F401
from hexvoices import PITCH, Recordings, Voices  # noqa: E402

ARCHIVES = ("A", "B")
REACH_KM = SmoothCut.REACH


def hertz(semitones):
    return float(440 * 2 ** (semitones / 12))


def states_by_people(state, person, most=8):
    """How many people recorded in each state, most first, ties by name."""
    tally = Counter(s for s, _ in {(s, p) for s, p in zip(state, person) if s})
    return dict(sorted(tally.items(), key=lambda item: (-item[1], item[0]))[:most])


class PitchRecordings:
    """Every recording's pitch with conditions removed, and the archive it came from."""

    CACHE = OUT / "archive.pkl"

    def __init__(self):
        self.all = Recordings()
        self.archive = self._archives()
        self.pitch = self.all.calls[:, [PITCH]]
        self.raw = self.all.raw[:, [PITCH]]
        self.borrowed = [twin[:, [PITCH]] for twin in self.all.borrowed]
        self.level = float(np.nanmean(self.raw))

    def _archives(self):
        if not self.CACHE.exists():
            from places import WholeMap

            table = WholeMap()
            if not (np.array([r.id for r in table.rows]) == self.all.ids).all():
                raise ValueError("0326's table no longer lines up with 0331's cached recordings")
            OUT.mkdir(parents=True, exist_ok=True)
            self.CACHE.write_bytes(pickle.dumps(np.array(table.archive)))
        return pickle.loads(self.CACHE.read_bytes())

    def voices(self, measure=None, keep=None):
        """One voice per person and hexagon, in semitones."""
        measure = self.pitch if measure is None else measure
        keep = np.ones(len(measure), bool) if keep is None else keep
        r = self.all
        found = Voices.of(r.person[keep], r.cell[keep], r.lat[keep], r.lng[keep], measure[keep])
        return found.with_values(found.values * found.spread)

    def only_in(self, archive):
        """Recordings of one archive by people who appear in no other."""
        elsewhere = set(self.all.person[self.archive != archive])
        fresh = np.array([p not in elsewhere for p in self.all.person])
        return (self.archive == archive) & fresh
