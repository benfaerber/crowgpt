"""Audit of 0344: the across-archives scores rerun, and again with the 96 two-archive people out of the fitting too.

The experiment fits on everything in one archive and scores on people found only
in the other, so nobody is on both sides; the second run also keeps the shared
people's recordings out of the archive the map is cut from. The borderless row is
given at the experiment's fixed reach and at the other reaches 0331 chose among.
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pitchmap import ARCHIVES, PitchRecordings, SmoothCut  # noqa: E402  isort: skip

from contrasts import AcrossArchives  # noqa: E402
from rivals import Borderless, Smooth, squared_error  # noqa: E402

MOST = 7


class Disjoint(AcrossArchives):
    """The same scores with the fitting archive stripped of anyone who is in both."""

    def _one(self, fit, held):
        r = self.recordings
        inside = r.voices(keep=r.only_in(fit))
        outside = r.voices(keep=r.only_in(held))
        cut, level = SmoothCut(inside), outside.values.mean(0)
        base = squared_error(outside.values, level).sum()
        out = {}
        for k in range(2, self.most + 1):
            guess = cut.predict(k, outside.centre)
            out[f"{k} groups"] = round(float(1 - squared_error(outside.values, guess - guess.mean(0) + level).sum() / base), 4)
        for reach in Borderless.REACHES:
            guess = Smooth(inside).predict(outside.centre, reach)
            out[f"no borders, reach {reach} km"] = round(
                float(1 - squared_error(outside.values, guess - guess.mean(0) + level).sum() / base), 4
            )
        return out


def main():
    recordings = PitchRecordings()
    rerun = AcrossArchives(recordings, MOST).scores()
    committed = json.loads((HERE.parent / "second-6.json").read_text())["across_archives"]
    out = {
        "rerun_equals_committed": rerun == committed,
        "without two-archive people in the fitting": Disjoint(recordings, MOST).scores(),
    }
    (HERE / "across.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
