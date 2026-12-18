"""Audit of 0344: the three test-5 contrasts recomputed from the cached recordings, sharing no code with the experiment.

Reads the two pickles 0331 and 0344 cached, and nothing else. Every variant is one
average per person, people drawn again for the interval.
"""

import json
import pickle
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / "data" / "experiments"
PITCH = 2
DRAWS = 4000
EAST_OF = -102.0

PLACES = {
    "Florida": {"Florida"},
    "New England, the Maritimes and Quebec": {
        "Maine", "New Hampshire", "Vermont", "Massachusetts", "Rhode Island", "Connecticut",
        "New Brunswick", "Nova Scotia", "Prince Edward Island", "Québec", "Quebec",
    },
    "Georgia, the Carolinas, Alabama and Tennessee": {
        "Georgia", "South Carolina", "North Carolina", "Alabama", "Tennessee",
    },
}


class Cached:
    """The recordings as 0331 cached them, with 0344's archive letters."""

    def __init__(self):
        found = pickle.loads((CACHE / "0331-regional-voices" / "recordings.pkl").read_bytes())
        self.person, self.state = found["person"], found["state"]
        self.lat, self.lng, self.cell = found["lat"], found["lng"], found["cell"]
        self.pitch, self.raw = found["calls"][:, PITCH], found["raw"][:, PITCH]
        self.borrowed = [twin[:, PITCH] for twin in found["borrowed"]]
        self.archive = pickle.loads((CACHE / "0344-pitch-regions" / "archive.pkl").read_bytes())
        self.east = self.lng >= EAST_OF
        in_a, in_b = (set(self.person[self.archive == a]) for a in "AB")
        self.in_both = np.isin(self.person, sorted(in_a & in_b))


class PeopleGap:
    """Mean of people's averages here minus mean of people's averages there."""

    def __init__(self, person, values, here, there, seed=20261217):
        have = np.isfinite(values)
        self.sides = [self._averages(person[have & side], values[have & side]) for side in (here, there)]
        self.everyone = sorted(set(self.sides[0]) | set(self.sides[1]))
        self.rng = np.random.default_rng(seed)

    @staticmethod
    def _averages(person, values):
        total, count = {}, {}
        for who, value in zip(person, values):
            total[who] = total.get(who, 0.0) + value
            count[who] = count.get(who, 0) + 1
        return {who: total[who] / count[who] for who in total}

    def _columns(self):
        return [np.array([side.get(who, np.nan) for who in self.everyone]) for side in self.sides]

    def report(self, centre=np.nanmean):
        here, there = self._columns()
        picks = self.rng.integers(0, len(self.everyone), (DRAWS, len(self.everyone)))
        draws = centre(here[picks], 1) - centre(there[picks], 1)
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return {
            "people": [len(self.sides[0]), len(self.sides[1])],
            "on_both_sides": len(set(self.sides[0]) & set(self.sides[1])),
            "gap": round(float(centre(here) - centre(there)), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }


class Recomputed:
    def __init__(self):
        self.r = Cached()

    def _rows(self, values, here, there, keep):
        r, out = self.r, {}
        for archive in ("A", "B", "both"):
            mask = keep if archive == "both" else keep & (r.archive == archive)
            out[archive] = PeopleGap(r.person[mask], values[mask], here[mask], there[mask]).report()
        return out

    def place(self, states):
        r = self.r
        here = r.east & np.isin(r.state, sorted(states))
        there = r.east & ~here
        everyone = np.ones(len(r.person), bool)
        both_sides = np.isin(r.person, sorted(set(r.person[here]) & set(r.person[there])))
        out = {
            "as the experiment": self._rows(r.pitch, here, there, everyone),
            "as measured": self._rows(r.raw, here, there, everyone),
            "without people in both archives": self._rows(r.pitch, here, there, ~r.in_both),
            "without people on both sides": self._rows(r.pitch, here, there, ~both_sides),
        }
        for n, twin in enumerate(r.borrowed):
            out[f"borrowed calls, set {n + 1}"] = self._rows(twin, here, there, everyone)
        return out

    def report(self):
        r = self.r
        return {
            "recordings": len(r.person),
            "people": len(set(r.person)),
            "people_in_both_archives": len(set(r.person[r.in_both])),
            "recordings_by_people_in_both_archives": int(r.in_both.sum()),
            "places": {name: self.place(states) for name, states in PLACES.items()},
        }


def main():
    found = Recomputed().report()
    (HERE / "recompute.json").write_text(json.dumps(found, indent=1) + "\n")
    for name, kinds in found["places"].items():
        print(name)
        for kind, rows in kinds.items():
            line = "  ".join(
                f"{a} {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f}) n={v['people']} x{v['on_both_sides']}"
                for a, v in rows.items()
            )
            print(f"   {kind:34s} {line}")


if __name__ == "__main__":
    main()
