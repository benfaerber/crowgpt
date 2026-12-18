"""Not in the plan, run after the planned result: what the deeper cuts separate, and how they compare with no borders."""

import json
from collections import Counter

import numpy as np
from pitchmap import HERE, PitchRecordings, SmoothCut, SmoothDrawn, hertz  # isort: skip

from hexvoices import HexGrid
from rivals import SIDES, Borderless, HandDrawn
from scoring import Skill, Trial

DEEPEST = 7


class DeeperCuts:
    def __init__(self):
        self.recordings = PitchRecordings()
        self.voices = self.recordings.voices()
        self.cut = SmoothCut(self.voices)

    def scores(self):
        skill = Skill(Trial(self.voices, [SmoothDrawn(), HandDrawn(SIDES, "side"), Borderless()]))
        return {
            f"{k} groups": {
                "skill": skill.of(SmoothDrawn.name(k)),
                "no_borders_beyond_it": skill.of(Borderless.NAME, against=SmoothDrawn.name(k)),
                "beyond_hand_drawn_sides": skill.of(SmoothDrawn.name(k), against=SIDES),
            }
            for k in range(2, 11)
        }

    def maps(self):
        r, grid = self.recordings, HexGrid()
        cells, back = np.unique(r.all.cell, axis=0, return_inverse=True)
        nearest = self.cut.nearest(np.array([grid.centre(tuple(c)) for c in cells]))[back]
        out = {}
        for k in range(2, DEEPEST + 1):
            labels = self.cut.labels(k)
            mine, voice = labels[nearest], labels[self.cut.home]
            out[f"{k} groups"] = [
                {
                    "people": len(np.unique(r.all.person[mine == g])),
                    "hexagons": int((labels == g).sum()),
                    "pitch_hz": round(hertz(r.level + float(self.voices.values[voice == g].mean()))),
                    "states_by_people": dict(
                        Counter(
                            s for s, _ in {(s, p) for s, p in zip(r.all.state[mine == g], r.all.person[mine == g]) if s}
                        ).most_common(6)
                    ),
                }
                for g in range(k)
            ]
        return out


def main():
    cuts = DeeperCuts()
    found = {"scores": cuts.scores(), "maps": cuts.maps()}
    (HERE / "exploratory.json").write_text(json.dumps(found, indent=1) + "\n")
    for name, score in found["scores"].items():
        print(name, score)
    for name, groups in found["maps"].items():
        print(name)
        for g in groups:
            print("   ", g["people"], g["hexagons"], g["pitch_hz"], g["states_by_people"])


if __name__ == "__main__":
    main()
