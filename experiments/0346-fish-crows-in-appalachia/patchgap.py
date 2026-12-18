"""0344's sample, and the Appalachian piece against the pieces it touches on whichever recordings are kept."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "experiments" / HERE.name
sys.path.insert(0, str(ROOT / "experiments" / "0345-regional-raspiness"))

from callmap import APPALACHIA, ARCHIVES, AROUND_IT, NAMES, CallRecordings  # noqa: E402,F401  isort: skip

from tests import Gap  # noqa: E402

PUBLISHED = 0.67


class PersonPlaces:
    """One value per person and hexagon among the recordings picked out."""

    def __init__(self, person, cell, values, keep):
        rows = np.flatnonzero(keep)
        key = np.array([f"{person[i]}|{cell[i][0]}:{cell[i][1]}" for i in rows], dtype=str)
        _, first, code = np.unique(key, return_index=True, return_inverse=True)
        self.rows = rows[first]
        self.person = person[self.rows]
        self.values = np.bincount(code, values[rows], len(first)) / np.maximum(np.bincount(code, minlength=len(first)), 1)


class Sample(CallRecordings):
    def __init__(self):
        super().__init__()
        self.cell, self.ids = self.all.cell, self.all.ids
        self.patch, self.around = self.piece == APPALACHIA, np.isin(self.piece, AROUND_IT)

    def gap(self, values, here, there, keep=None, archive="both"):
        """One side minus the other: a value per person and hexagon, then per person, people drawn again."""
        use = np.isfinite(values) if keep is None else keep & np.isfinite(values)
        if archive != "both":
            use = use & (self.archive == archive)
        sides = [PersonPlaces(self.person, self.cell, values, use & mask) for mask in (here, there)]
        person = np.concatenate([s.person for s in sides])
        value = np.concatenate([s.values for s in sides])
        first = np.arange(len(person)) < len(sides[0].person)
        return Gap(person, value, first, ~first).report()

    def patch_gap(self, values, keep=None, archives=ARCHIVES + ("both",)):
        return {a: self.gap(values, self.patch, self.around, keep, a) for a in archives}
