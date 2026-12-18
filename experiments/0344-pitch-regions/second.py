"""The second stage: the seven-piece map across archives, its borders, and each piece against its neighbours.

    second.py        the seven-piece map the second plan names
    second.py 6      the same tests on the six-piece map, run after seeing the seven-piece result
"""

import json
import sys

import numpy as np
from pitchmap import HERE, ROOT, PitchRecordings, SmoothCut, hertz, states_by_people  # isort: skip

from borders import Borders
from contrasts import AcrossArchives, Neighbours
from hexvoices import HexGrid

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

PLANNED = 7
SETTLED = 0.8
STAGES = ["voices", "across archives", "borders", "pieces against neighbours"]


class SecondStage:
    def __init__(self, run, pieces):
        self.run, self.count = run, pieces
        with run.stage("voices"):
            self.recordings = PitchRecordings()
            self.voices = self.recordings.voices()

    def across_archives(self):
        with self.run.stage("across archives"):
            return AcrossArchives(self.recordings, PLANNED).scores()

    def borders(self):
        with self.run.stage("borders") as stage:
            done = [0]

            def tick():
                done[0] += 1
                stage.update(done[0], Borders.DRAWS)

            self.found = Borders(self.voices, self.count, tick=tick, cut=SmoothCut)
        return round(float(np.mean(self.found.alike)), 3)

    def pieces(self):
        cut, labels, settled = self.found.cut, self.found.labels, self.found.settled
        with self.run.stage("pieces against neighbours"):
            against = Neighbours(self.recordings, cut, labels).report()
        r, grid = self.recordings, HexGrid()
        cells, back = np.unique(r.all.cell, axis=0, return_inverse=True)
        mine = labels[cut.nearest(np.array([grid.centre(tuple(c)) for c in cells]))][back]
        voice = labels[cut.home]
        out = []
        for g in range(self.count):
            full, here = labels == g, mine == g
            share = float((settled[full] >= SETTLED).mean())
            out.append(
                {
                    "piece": g,
                    "people": len(np.unique(r.all.person[here])),
                    "hexagons": int(full.sum()),
                    "settled_share": round(share, 3),
                    "pitch_hz": round(hertz(r.level + float(self.voices.values[voice == g].mean()))),
                    "states_by_people": states_by_people(r.all.state[here], r.all.person[here]),
                    "against_neighbours": against[str(g)],
                    "named": bool(share >= SETTLED and against[str(g)]["same_sign_in_both_archives"]),
                }
            )
        return out

    def chart(self):
        cut = self.found.cut
        return {
            "groups": self.count,
            "hexagons": [
                {
                    "q": int(q),
                    "r": int(r),
                    "x": round(float(x)),
                    "y": round(float(-y)),
                    "people": int(n),
                    "group": int(g),
                    "settled": round(float(s), 3),
                }
                for (q, r), (x, y), n, g, s in zip(
                    cut.cells, cut.centres, cut.people, self.found.labels, self.found.settled
                )
            ],
        }


def main():
    pieces = int(sys.argv[1]) if len(sys.argv) > 1 else PLANNED
    stage = SecondStage(Run(f"0344 pitch regions, {pieces} pieces", STAGES), pieces)
    results = {"across_archives": stage.across_archives()}
    results["same_piece_when_people_drawn_again"] = stage.borders()
    results["pieces"] = stage.pieces()
    name = "second.json" if pieces == PLANNED else f"second-{pieces}.json"
    (HERE / name).write_text(json.dumps(results, indent=1) + "\n")
    (HERE / f"map-{pieces}.json").write_text(json.dumps(stage.chart(), indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
