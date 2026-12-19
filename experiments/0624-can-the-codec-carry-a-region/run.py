"""0624: is there enough of each region to teach the generator one, and does its codec keep the regional voice?"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from throughcodec import VERSIONS, Sample, Versions  # noqa: E402  isort: skip

from boutcount import SIX, Bouts  # noqa: E402
from fingerprints import Heard  # noqa: E402
from gatereading import Reading, Untaught, Verdict  # noqa: E402
from hexvoices import Recordings, region  # noqa: E402
from regionset import SIDES, Task  # noqa: E402

COAST = "Pacific Northwest"


class Gate:
    """0349's recordings, the sampled ones heard again six ways, and how well each way still gives the place away."""

    def __init__(self):
        self.clips = Heard()
        self.ids = np.array([r.id for r in self.clips.table.rows])
        self.versions = Versions(self.ids, Sample(self.clips.side).rows)
        self.sampled = np.isfinite(self.versions.heard["again"]).all(1)

    def sides(self):
        return self._reading(Task.named("west_or_east", SIDES, self.clips.side))

    def six(self):
        at = Recordings()
        if not (at.ids == self.ids).all():
            raise ValueError("0331's recordings no longer line up with 0326's table")
        return self._reading(Task.named("six_regions", SIX, [region(a, b) for a, b in zip(at.lat, at.lng)]))

    def _reading(self, task):
        clips = self.clips
        return Reading(clips.person, task.label, task.classes, clips.heard, self.versions.heard, self.sampled)

    def untouched(self):
        """How far my copy of the embedding path is from the stored fingerprints."""
        apart = np.abs(self.versions.heard["again"][self.sampled] - self.clips.heard[self.sampled])
        return {"largest_difference_from_the_stored_fingerprint": float(apart.max())}

    def alike(self):
        """Each version's fingerprint beside the stored one of the same recording: the median cosine."""
        stored = self.clips.heard[self.sampled]
        out = {}
        for version in VERSIONS:
            heard = self.versions.heard[version][self.sampled]
            cosine = (heard * stored).sum(1) / (np.linalg.norm(heard, axis=1) * np.linalg.norm(stored, axis=1))
            out[version] = round(float(np.median(cosine)), 3)
        return out

    def coast(self):
        """The coast the West-or-East model is never taught: how often each version of it is called western."""
        clips = self.clips
        there = self.sampled & (np.asarray(clips.side) == COAST)
        label = Task.named("west_or_east", SIDES, clips.side).label
        untaught = Untaught(clips.person, label, clips.heard, there)
        heard = {"stored": clips.heard, **self.versions.heard}
        return {"recordings": int(there.sum()), **{name: untaught.called_first(rows) for name, rows in heard.items()}}

    def report(self):
        sides, six = self.sides(), self.six()
        report = sides.report()
        return {
            "recordings_heard_six_ways": int(self.sampled.sum()),
            "lost_their_calls": len(self.versions.lost),
            **self.untouched(),
            "median_cosine_with_the_stored_fingerprint": self.alike(),
            "west_or_east": report,
            "six_regions": six.report(),
            "coast_called_western_not_planned": self.coast(),
            "verdict": Verdict(report).report(),
        }


def main():
    results = {"bouts": Bouts().report(), "gate": Gate().report()}
    (HERE / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    gate = results["gate"]
    print(json.dumps(gate["verdict"], indent=2))
    for name, value in gate["west_or_east"]["right"].items():
        print(f"  {name:10s} West or East {value}   six regions {gate['six_regions']['right'][name]}")


if __name__ == "__main__":
    main()
