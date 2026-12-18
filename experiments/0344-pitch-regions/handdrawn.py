"""The Pacific Northwest coast against the West, both as 0326 drew them by hand.

Added after the audit. The Accents page lights 0326's hand-drawn regions for
these two places, and the six-piece cut's coast and West are slightly
different sets of people, so the figure the page quotes has to be measured on
the regions it draws. Same contrast as the planned test 5: one average per
person, conditions removed, each archive on its own and then both.
"""

import json
from pathlib import Path

import numpy as np

from pitchmap import ARCHIVES, PitchRecordings  # isort: skip
from contrasts import Contrast
from hexvoices import region, side_of

HERE = Path(__file__).parent
COAST = "Pacific Northwest"


class HandDrawn:
    def __init__(self, recordings):
        self.recordings = r = recordings
        places = list(zip(r.all.lat, r.all.lng))
        self.coast = np.array([region(lat, lng) == COAST for lat, lng in places])
        self.west = np.array([side_of(lat, lng) == "West" for lat, lng in places])

    def report(self):
        return {archive: self._contrast(archive) for archive in ARCHIVES + ("both",)}

    def _contrast(self, archive):
        values = self.recordings.pitch[:, 0]
        keep = np.isfinite(values)
        if archive != "both":
            keep &= self.recordings.archive == archive
        person = self.recordings.all.person[keep]
        return Contrast(person, values[keep], self.coast[keep], self.west[keep]).report()


if __name__ == "__main__":
    found = {"coast_against_the_west": HandDrawn(PitchRecordings()).report()}
    (HERE / "handdrawn.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
