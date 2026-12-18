"""Two of the audit's findings, run again through the experiment's own code.

Everything else in this folder is the audit's own. This file is the exception,
so that the two results that change the write-up do not rest on the audit's
rebuild alone:

1. The planted-group control with the western group alone. The experiment
   always raised the South in the same maps.
2. The borderless map against the six regions, with fitting voices near the
   held-out ones left out.
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import rivals  # noqa: E402
import scoring  # noqa: E402
from controls import THIRD, WEST_SHIFT, Maps  # noqa: E402
from hexvoices import PITCH, Recordings  # noqa: E402
from rivals import SIX, Borderless, HandDrawn  # noqa: E402

WORKERS = 6
MAPS = 50


class PlantedWest:
    """The experiment's planted maps, with and without its southern group."""

    SOUTH = (0.0, 0.2, 0.5)

    @staticmethod
    def accepted(spec):
        seed, south = spec
        voices = Maps.voices.dealt(np.random.default_rng([332, seed]))
        voices = voices.shifted(voices.side == "West", PITCH, WEST_SHIFT)
        if south:
            voices = voices.shifted(voices.region == THIRD, PITCH, south)
        return south, Maps.accepted(voices)

    def run(self):
        specs = [(seed, south) for south in self.SOUTH for seed in range(MAPS)]
        with Pool(WORKERS, initializer=Maps.load) as pool:
            rows = pool.map(self.accepted, specs)
        out = {}
        for south in self.SOUTH:
            groups = np.array([k for s, k in rows if s == south])
            name = "western group alone" if not south else f"with the South raised by {south}"
            out[name] = {"maps": len(groups), "two_or_more_groups_accepted": round(float((groups >= 2).mean()), 2)}
        return out


class KeptApart(rivals.Folds):
    """The experiment's folds, with fitting voices near the held-out ones left out."""

    km, steps = 0, 0

    def __init__(self, voices, deal, count=rivals.FOLDS):
        super().__init__(voices, deal, count)
        self.voices = voices

    def __iter__(self):
        v = self.voices
        for fit, held in super().__iter__():
            fit = fit.copy()
            if self.km:
                rows = np.flatnonzero(fit)
                close = np.zeros(len(rows), bool)
                for lat, lng in zip(v.lat[held], v.lng[held]):
                    close |= self.distance(lat, lng, v.lat[rows], v.lng[rows]) < self.km
                fit[rows[close]] = False
            if self.steps:
                out = np.unique(v.cell[self.place == self.place[held][0]], axis=0)
                dq = v.cell[:, None, 0] - out[None, :, 0]
                dr = v.cell[:, None, 1] - out[None, :, 1]
                fit &= ~(((np.abs(dq) + np.abs(dr) + np.abs(dq + dr)) // 2) <= self.steps).any(1)
            yield fit, held

    @staticmethod
    def distance(lat, lng, lats, lngs):
        a, b = np.radians(lat), np.radians(lats)
        inner = np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(np.radians(lngs - lng))
        return 6371.0 * np.arccos(np.clip(inner, -1, 1))


class BufferedLead:
    SETTINGS = {
        "as published": (0, 0),
        "no fitting voice within 100 km of a held-out one": (100, 0),
        "hexagons bordering a held-out tile left out": (0, 1),
    }

    def run(self):
        rivals.Folds = scoring.Folds = KeptApart
        voices = Recordings().voices()
        out = {}
        for name, (apart_km, rings) in self.SETTINGS.items():
            KeptApart.km, KeptApart.steps = apart_km, rings
            smooth = Borderless()
            skill = scoring.Skill(scoring.Trial(voices, [HandDrawn(SIX, "region"), smooth]))
            out[name] = {
                "no_borders": skill.of(Borderless.NAME),
                "six_regions": skill.of(SIX),
                "no_borders_beyond_six_regions": skill.of(Borderless.NAME, against=SIX),
                "reach_chosen_km": {str(k): v for k, v in sorted(smooth.chosen.items())},
            }
        return out


def main():
    results = {"planted_western_group": PlantedWest().run(), "borderless_lead": BufferedLead().run()}
    (HERE / "crosscheck.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
