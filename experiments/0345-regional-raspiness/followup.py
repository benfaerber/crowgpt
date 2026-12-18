"""Exploratory, after the planned results: is the rough Pacific Northwest coast young birds, and where on the coast is it?

Decided after seeing that the coast is 2.6 dB rougher than the East. Nothing here was planned.
"""

import json
import sqlite3

import numpy as np
from callmap import ARCHIVES, HARMONIC, HERE, ROOT, CallRecordings  # isort: skip

from tests import Gap

WINTER, SUMMER = (11, 12, 1, 2), (5, 6, 7, 8)
COAST = "Pacific Northwest"
NORTH = 42
INLAND = ("Washington", "Oregon", "British Columbia", "Idaho", "Montana", "Alberta")


class FollowUp:
    def __init__(self):
        self.recordings = r = CallRecordings()
        self.harmonic = r.measure(HARMONIC)
        self.month = self._months()
        self.coast, self.east, self.west = r.region == COAST, r.side == "East", r.side == "West"

    def _months(self):
        db = sqlite3.connect(f"file:{ROOT}/data/corvid.db?mode=ro", uri=True)
        day = dict(db.execute("select id, date from recordings where slug = 'american-crow'"))
        db.close()
        return np.array([int(day[int(i)][5:7]) for i in self.recordings.all.ids])

    def _gap(self, values, here, there, keep=None):
        r, out = self.recordings, {}
        for archive in ARCHIVES + ("both",):
            use = np.isfinite(values) if keep is None else keep & np.isfinite(values)
            if archive != "both":
                use = use & (r.archive == archive)
            out[archive] = Gap(r.person[use], values[use], here[use], there[use]).report()
        return out

    def by_season(self):
        out = {}
        for name, months in (("November to February", WINTER), ("May to August", SUMMER)):
            keep = np.isin(self.month, months)
            out[name] = {
                "coast against the East": self._gap(self.harmonic, self.coast, self.east, keep),
                "coast against the West": self._gap(self.harmonic, self.coast, self.west, keep),
                "West against East": self._gap(self.harmonic, self.west, self.east, keep),
            }
        return out

    def along_the_coast(self):
        r = self.recordings
        out = {}
        for state in ("Oregon", "Washington", "British Columbia", "Alaska"):
            out[f"{state}, coast side"] = self._gap(self.harmonic, self.coast & (r.state == state), self.east)
        inland = (r.region == "Interior West") & (r.all.lat >= NORTH) & np.isin(r.state, INLAND)
        out["inland at the same latitudes"] = self._gap(self.harmonic, inland, self.east)
        out["coast against inland at the same latitudes"] = self._gap(self.harmonic, self.coast, inland)
        out["California"] = self._gap(self.harmonic, r.region == "California", self.east)
        return out

    def other_measures_on_the_coast(self):
        r = self.recordings
        return {
            name: {
                "coast against the East": self._gap(r.measure(name), self.coast, self.east),
                "coast against the West": self._gap(r.measure(name), self.coast, self.west),
            }
            for name in ("duration", "pitch", "pitch_rise", "pitch_fall", "peak_position", "onset_spacing")
        }


if __name__ == "__main__":
    study = FollowUp()
    found = {
        "by_season": study.by_season(),
        "along_the_coast": study.along_the_coast(),
        "other_measures_on_the_coast": study.other_measures_on_the_coast(),
    }
    (HERE / "exploratory.json").write_text(json.dumps(found, indent=1) + "\n")

    def row(f):
        return "none" if f["gap"] is None else f"{f['gap']:+.2f} ({f['low']:+.2f} to {f['high']:+.2f}) n={f['people']}"

    for section, tests in found.items():
        print("##", section)
        for name, test in tests.items():
            if "both" in test:
                print(f"  {name}: both {row(test['both'])} | A {row(test['A'])} | B {row(test['B'])}")
            else:
                for inner, t in test.items():
                    print(f"  {name} / {inner}: both {row(t['both'])} | A {row(t['A'])} | B {row(t['B'])}")
