"""Every recording's chance of each of six regions, from models that never heard its recordist. For the maps."""

import pickle

import numpy as np
from dials import HERE, Contest  # isort: skip

from fingerprints import ROOT

SIX = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
CACHE = ROOT / "data" / "experiments" / HERE.name / "chances.pkl"


class SoundsLike:
    """One row of six chances per recording, by id, from every direction of the fingerprint at once."""

    regions = SIX

    def __init__(self):
        if not CACHE.exists():
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_bytes(pickle.dumps(self._read()))
        found = pickle.loads(CACHE.read_bytes())
        self.ids, self.chances = found["ids"], found["chances"]

    @staticmethod
    def _read():
        from fingerprints import Heard
        from hexvoices import Recordings, region
        from regionset import Task

        clips, at = Heard(), Recordings()
        ids = np.array([r.id for r in clips.table.rows])
        if not (at.ids == ids).all():
            raise ValueError("0331's recordings no longer line up with 0326's table")
        task = Task.named("six_regions", SIX, [region(a, b) for a, b in zip(at.lat, at.lng)])
        return {"ids": ids, "chances": Contest(clips.person, task.label, SIX).chances(clips.heard)[-1]}

    def aligned(self, ids):
        if not (np.asarray(ids) == self.ids).all():
            raise ValueError("the recordings asked for are not the ones the models scored")
        return self.chances
