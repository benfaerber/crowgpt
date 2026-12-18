"""Audit of 0344: when the people are drawn again, does a "settled" piece keep its outline or only its core?

The experiment calls a hexagon settled if it keeps its piece in 80% of redraws.
That asks whether a piece's own hexagons stay, not whether the piece stays the
same size: a piece can keep every hexagon while swallowing its neighbour's. For
each piece this gives, over the same kind of redraw, how much of the piece is kept,
how large the redrawn piece is beside the original, and the overlap of the two
(shared people over people in either).
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pitchmap import ROOT, PitchRecordings, SmoothCut  # noqa: E402  isort: skip

from borders import Borders  # noqa: E402

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

REDRAWS = 400
WORKERS = 8
NAMES = {
    6: ["Pacific Northwest coast", "The West", "The broad East", "Appalachia and the mid-Atlantic", "Quebec to Nova Scotia", "Florida"],
    7: ["Pacific Northwest coast", "California", "Interior West", "The broad East", "Appalachia and the mid-Atlantic", "Quebec to Nova Scotia", "Florida"],
}


class Outline:
    voices = cut = None

    @classmethod
    def load(cls):
        cls.voices = PitchRecordings().voices()
        cls.cut = SmoothCut(cls.voices)

    @classmethod
    def redraw(cls, seed):
        again = SmoothCut(cls.voices.drawn_again(np.random.default_rng([344, 7, seed])))
        index = {tuple(c): i for i, c in enumerate(cls.cut.cells)}
        mine, other = np.array([(index[tuple(c)], j) for j, c in enumerate(again.cells) if tuple(c) in index]).T
        people = cls.cut.people[mine]
        out = {}
        for pieces in NAMES:
            labels, theirs = cls.cut.labels(pieces)[mine], again.labels(pieces)[other]
            renamed = Borders._match(labels, theirs, people, pieces)[theirs]
            rows = []
            for g in range(pieces):
                was, now = labels == g, renamed == g
                rows.append(
                    (
                        people[was & now].sum() / people[was].sum(),
                        people[now].sum() / people[was].sum(),
                        people[was & now].sum() / people[was | now].sum(),
                    )
                )
            out[pieces] = rows
        return out


def main():
    run = Run("0344 audit, outlines under redraws", ["redraws"])
    found = []
    with run.stage("redraws") as stage, Pool(WORKERS, initializer=Outline.load) as pool:
        for one in pool.imap_unordered(Outline.redraw, range(REDRAWS)):
            found.append(one)
            stage.update(len(found), REDRAWS)
    out = {}
    for pieces, names in NAMES.items():
        table = np.array([one[pieces] for one in found])
        out[f"{pieces} pieces"] = {
            name: {
                "kept_median": round(float(np.median(table[:, g, 0])), 2),
                "size_beside_original_median": round(float(np.median(table[:, g, 1])), 2),
                "size_beside_original_middle_80": [round(float(v), 2) for v in np.percentile(table[:, g, 1], [10, 90])],
                "overlap_median": round(float(np.median(table[:, g, 2])), 2),
                "redraws_with_overlap_of_0.8": round(float((table[:, g, 2] >= 0.8).mean()), 2),
            }
            for g, name in enumerate(names)
        }
    (HERE / "edges.json").write_text(json.dumps(out, indent=1) + "\n")
    for pieces, rows in out.items():
        print(pieces)
        for name, row in rows.items():
            print(f"   {name:32s}", row)


if __name__ == "__main__":
    main()
