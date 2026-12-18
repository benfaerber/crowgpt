"""0331's recordings one call measure at a time, with the archive, the signal above the noise and 0344's pieces."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PITCH_STUDY = ROOT / "experiments" / "0344-pitch-regions"
sys.path.insert(0, str(PITCH_STUDY))

from pitchmap import ARCHIVES, REACH_KM, PitchRecordings  # noqa: E402,F401  isort: skip

from hexvoices import NAMES, HexGrid, region, side_of  # noqa: E402,F401
from measure import MEASURED, stored  # noqa: E402

HARMONIC = "harmonic_contrast"
SHAPE = ("pitch", "pitch_rise", "pitch_fall", "duration")
APPALACHIA, AROUND_IT = 3, (2, 5)


class SixPieces:
    """0344's six-piece map as committed: the piece each recording's hexagon falls in."""

    def __init__(self):
        chart = json.loads((PITCH_STUDY / "map-6.json").read_text())["hexagons"]
        grid = HexGrid()
        self.centres = np.array([grid.centre((h["q"], h["r"])) for h in chart])
        self.group = np.array([h["group"] for h in chart])

    def of(self, cells):
        grid = HexGrid()
        found, back = np.unique(cells, axis=0, return_inverse=True)
        centres = np.array([grid.centre(tuple(c)) for c in found])
        gap = centres[:, None] - self.centres[None]
        return self.group[np.hypot(gap[..., 0], gap[..., 1]).argmin(1)][back]


class CallRecordings(PitchRecordings):
    """Every recording's measures with conditions removed, and what is needed to pick recordings out."""

    def __init__(self):
        super().__init__()
        done = stored(MEASURED)
        r = self.all
        self.person, self.state = r.person, r.state
        self.snr = np.array([done[i]["snr"] for i in r.ids])
        self.region = np.array([region(a, b) for a, b in zip(r.lat, r.lng)])
        self.side = np.array([side_of(a, b) for a, b in zip(r.lat, r.lng)])
        self.piece = SixPieces().of(r.cell)

    def measure(self, name):
        return self.all.calls[:, NAMES.index(name)]

    def borrowed_measure(self, name):
        return [twin[:, NAMES.index(name)] for twin in self.all.borrowed]

    def close(self):
        """The half of each archive's recordings whose calls stand furthest above the noise."""
        keep = np.zeros(len(self.snr), bool)
        for archive in ARCHIVES:
            mine = self.archive == archive
            keep |= mine & (self.snr >= np.median(self.snr[mine]))
        return keep

    def voices_of(self, values, keep=None):
        return self.voices(measure=values[:, None], keep=keep)
