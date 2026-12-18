"""Audit of 0344: does the Appalachian piece clear the 80% bar when the redraws use another seed?

The experiment drew the people again 500 times with one seed and found 35 of the
piece's 43 hexagons settled, 81% against a bar of 80%. This repeats the same test,
with the experiment's own classes, for eight seeds at six pieces and at seven.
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

SEEDS = (331, 1, 2, 3, 4, 5, 6, 7)
PIECES = (6, 7)
BAR = 0.8
WORKERS = 8


class Redraws:
    voices = None

    @classmethod
    def load(cls):
        cls.voices = PitchRecordings().voices()

    @classmethod
    def shares(cls, job):
        pieces, seed = job
        found = Borders(cls.voices, pieces, seed=seed, cut=SmoothCut)
        return {
            "pieces": pieces,
            "seed": seed,
            "same_piece": round(float(np.mean(found.alike)), 3),
            "settled_share": [
                round(float((found.settled[found.labels == g] >= BAR).mean()), 3) for g in range(pieces)
            ],
            "hexagons": [int((found.labels == g).sum()) for g in range(pieces)],
        }


def main():
    jobs = [(pieces, seed) for pieces in PIECES for seed in SEEDS]
    run = Run("0344 audit, settled borders by seed", ["redraws"])
    out = []
    with run.stage("redraws") as stage, Pool(WORKERS, initializer=Redraws.load) as pool:
        for found in pool.imap_unordered(Redraws.shares, jobs):
            out.append(found)
            stage.update(len(out), len(jobs))
    out.sort(key=lambda found: (found["pieces"], SEEDS.index(found["seed"])))
    (HERE / "settled.json").write_text(json.dumps(out, indent=1) + "\n")
    for found in out:
        print(found["pieces"], "pieces, seed", found["seed"], found["same_piece"], found["settled_share"])


if __name__ == "__main__":
    main()
