"""Audit of 0344: why the stopping rule misses the planted West, and whether two deals stand in for five.

The planted control ran the rule with two deals of the folds; the planned test on
the real map used five. This replays the experiment's fifty planted maps (same
seeds) both ways, and for each map records where the first cut fell and how wide
the first step's interval was.
"""

import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pitchmap import ROOT, PitchRecordings, SmoothCut, SmoothDrawn  # noqa: E402  isort: skip

from planted import FLORIDA_SPREADS, WEST_SPREADS, Maps  # noqa: E402
from scoring import Skill, Trial  # noqa: E402

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

MAPS = 50
DEALS = (2, 5)
WORKERS = 8


class Replay(Maps):
    @classmethod
    def one(cls, job):
        seed, deals = job
        voices = cls.voices.dealt(np.random.default_rng([345, seed]))
        voices = voices.shifted(voices.side == "West", 0, WEST_SPREADS * cls.spread)
        voices = voices.shifted(cls.florida, 0, FLORIDA_SPREADS * cls.spread)
        skill = Skill(Trial(voices, [SmoothDrawn()], deals=deals))
        first = skill.steps(drawn=SmoothDrawn)[2]
        return {
            "seed": seed,
            "deals": deals,
            "accepted": skill.groups_accepted(drawn=SmoothDrawn),
            "first_step": first,
            "first_cut": cls.first_cut(voices),
        }

    @classmethod
    def first_cut(cls, voices):
        """Where two groups fall: the planted West alone, the West with the unshifted coast, or somewhere else."""
        cut = SmoothCut(voices)
        mine, side = cut.labels(2)[cut.home], voices.side
        west = int(np.round(mine[side == "West"].mean()))
        coast = float((mine[side == "Pacific Northwest"] == west).mean())
        east = float((mine[side == "East"] == west).mean())
        whole = float((mine[side == "West"] == west).mean())
        if whole < 0.9 or east > 0.1:
            return "elsewhere"
        return "the West with the coast" if coast > 0.5 else "the West alone"


def main():
    jobs = [(seed, deals) for deals in DEALS for seed in range(MAPS)]
    run = Run("0344 audit, planted maps replayed", ["maps"])
    found = []
    with run.stage("maps") as stage, Pool(WORKERS, initializer=Replay.load) as pool:
        for one in pool.imap_unordered(Replay.one, jobs):
            found.append(one)
            stage.update(len(found), len(jobs))
    out = {"west_lowered_semitones": round(WEST_SPREADS * 2.073, 2), "florida_lowered_semitones": round(FLORIDA_SPREADS * 2.073, 2)}
    for deals in DEALS:
        mine = sorted((f for f in found if f["deals"] == deals), key=lambda f: f["seed"])
        tally = Counter(f["accepted"] for f in mine)
        by_cut = Counter(f["first_cut"] for f in mine)
        out[f"{deals} deals"] = {
            "groups_accepted": {str(k): tally[k] for k in sorted(tally)},
            "one_group": tally[1],
            "first_cut": dict(by_cut),
            "one_group_by_first_cut": dict(Counter(f["first_cut"] for f in mine if f["accepted"] == 1)),
            "first_step_median": round(float(np.median([f["first_step"][0] for f in mine])), 4),
            "first_step_interval_half_width_median": round(
                float(np.median([(f["first_step"][2] - f["first_step"][1]) / 2 for f in mine])), 4
            ),
        }
    (HERE / "plantedcheck.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
