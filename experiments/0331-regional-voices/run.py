"""Cut the map by the calls, score the cuts on left-out places, and check what the test can see."""

import json
import sys
import numpy as np
from borders import Borders
from controls import Controls
from cuts import DataDrawn
from describe import Description
from hexvoices import HERE, NAMES, ROOT, TWINS, Recordings
from rivals import FOLDS, SIDES, SIX, Borderless, HandDrawn
from scoring import DEALS, Skill, Trial

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["voices", "left-out places", "borders", "borrowed calls", "dealt and planted maps"]


class Counted:
    """Turns a stage into a callback that counts one more job done."""

    def __init__(self, stage, total):
        self.stage, self.total, self.done = stage, total, 0

    def __call__(self):
        self.done += 1
        self.stage.update(self.done, self.total)


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("voices"):
            self.recordings = Recordings()
            self.voices = self.recordings.voices()

    def counts(self):
        cells, people = np.unique(self.voices.cell, axis=0, return_counts=True)
        return {
            "recordings": len(self.recordings.person),
            "people": len(np.unique(self.voices.person)),
            "voices": len(self.voices),
            "hexagons": len(cells),
            "hexagons_with_three_people": int((people >= 3).sum()),
            "tiles": len(np.unique(self.voices.tile)),
        }

    def left_out_places(self):
        smooth = Borderless()
        models = [DataDrawn(), HandDrawn(SIX, "region"), HandDrawn(SIDES, "side"), smooth]
        with self.run.stage("left-out places") as stage:
            trial = Trial(self.voices, models, tick=Counted(stage, DEALS * FOLDS))
        self.skill = skill = Skill(trial)
        self.groups = skill.groups_accepted()
        chosen = DataDrawn.name(self.groups)
        return {
            "voices_scored": int((trial.tested > 0).sum()),
            "skill": {name: skill.of(name) for name in skill.error},
            "steps": {f"{k} groups beyond {k - 1}": v for k, v in skill.steps().items()},
            "groups_accepted": self.groups,
            "accepted_beyond_six_regions": skill.of(chosen, against=SIX),
            "accepted_beyond_sides": skill.of(chosen, against=SIDES),
            "six_regions_beyond_sides": skill.of(SIX, against=SIDES),
            "no_borders_beyond_accepted": skill.of(Borderless.NAME, against=chosen),
            "no_borders_beyond_six_regions": skill.of(Borderless.NAME, against=SIX),
            "reach_chosen_km": {str(k): v for k, v in sorted(smooth.chosen.items())},
            "skill_by_measure": {
                name: {m: skill.of(name, measure=i) for i, m in enumerate(NAMES)}
                for name in (chosen, SIX, SIDES, Borderless.NAME)
            },
        }

    def the_map(self):
        with self.run.stage("borders") as stage:
            borders = Borders(self.voices, self.groups, tick=Counted(stage, Borders.DRAWS))
        described = Description(self.recordings, self.voices, borders)
        (HERE / "map.json").write_text(json.dumps(described.chart(), indent=1) + "\n")
        return described.summary()

    def borrowed_calls(self):
        out = []
        with self.run.stage("borrowed calls") as stage:
            for n in range(TWINS):
                voices = self.recordings.voices(self.recordings.borrowed[n])
                skill = Skill(Trial(voices, [DataDrawn()]))
                out.append(
                    {
                        "groups_accepted": skill.groups_accepted(),
                        "skill_of_two_groups": skill.of(DataDrawn.name(2)),
                        "skill_at_the_real_count": skill.of(DataDrawn.name(max(self.groups, 2))),
                    }
                )
                stage.update(n + 1, TWINS)
        return out

    def dealt_and_planted(self):
        with self.run.stage("dealt and planted maps") as stage:
            controls = Controls()
            controls.tick = Counted(stage, controls.jobs)
            return controls.run()


def main():
    run = Run("0331 regional voices", STAGES)
    study = Study(run)
    results = {"counts": study.counts(), "left_out_places": study.left_out_places()}
    run.note(f"{study.groups} groups accepted")
    results["map"] = study.the_map()
    results["borrowed_calls"] = study.borrowed_calls()
    results["controls"] = study.dealt_and_planted()
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
