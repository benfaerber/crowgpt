"""Cut the map on pitch alone, score it on left-out places and across archives, and test each group."""

import json
import sys
from collections import Counter

import numpy as np
from pitchmap import HERE, ROOT, PitchRecordings, SmoothCut, SmoothDrawn, hertz  # isort: skip

from borders import Borders
from contrasts import AcrossArchives, Neighbours, PickedByEye
from hexvoices import HexGrid, side_of
from planted import Controls
from rivals import FOLDS, SIDES, SIX, Borderless, HandDrawn
from scoring import DEALS, Skill, Trial

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = [
    "voices",
    "left-out places",
    "borders",
    "across archives",
    "groups and places",
    "borrowed calls",
    "dealt and planted maps",
]
SETTLED = 0.8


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
            self.recordings = PitchRecordings()
            self.voices = self.recordings.voices()

    def counts(self):
        r = self.recordings
        return {
            "recordings": len(r.archive),
            "people": len(np.unique(r.all.person)),
            "voices": len(self.voices),
            "by_archive": {
                a: {
                    "recordings": int((r.archive == a).sum()),
                    "people": len(np.unique(r.all.person[r.archive == a])),
                }
                for a in sorted(set(r.archive))
            },
            "pitch_spread_semitones": round(float(self.voices.spread[0]), 3),
        }

    def _trial(self, voices, models, stage):
        with self.run.stage(stage) as progress:
            return Skill(Trial(voices, models, tick=Counted(progress, DEALS * FOLDS)))

    def left_out_places(self):
        smooth = Borderless()
        models = [SmoothDrawn(), HandDrawn(SIX, "region"), HandDrawn(SIDES, "side"), smooth]
        skill = self._trial(self.voices, models, "left-out places")
        self.groups = skill.groups_accepted(drawn=SmoothDrawn)
        chosen = SmoothDrawn.name(self.groups)
        return {
            "skill": {name: skill.of(name) for name in skill.error},
            "steps": {f"{k} groups beyond {k - 1}": v for k, v in skill.steps(drawn=SmoothDrawn).items()},
            "groups_accepted": self.groups,
            "accepted_beyond_six_regions": skill.of(chosen, against=SIX),
            "accepted_beyond_sides": skill.of(chosen, against=SIDES),
            "no_borders_beyond_accepted": skill.of(Borderless.NAME, against=chosen),
            "no_borders_beyond_six_regions": skill.of(Borderless.NAME, against=SIX),
            "reach_chosen_km": {str(k): v for k, v in sorted(smooth.chosen.items())},
        }

    def the_map(self):
        groups = max(self.groups, 2)
        with self.run.stage("borders") as stage:
            self.borders = Borders(self.voices, groups, tick=Counted(stage, Borders.DRAWS), cut=SmoothCut)
        cut, labels, settled = self.borders.cut, self.borders.labels, self.borders.settled
        chart = [
            {
                "q": int(q),
                "r": int(r),
                "x": round(float(x)),
                "y": round(float(-y)),
                "people": int(n),
                "group": int(g),
                "settled": round(float(s), 3),
            }
            for (q, r), (x, y), n, g, s in zip(cut.cells, cut.centres, cut.people, labels, settled)
        ]
        (HERE / "map.json").write_text(json.dumps({"groups": groups, "hexagons": chart}, indent=1) + "\n")
        return {
            "groups_drawn": groups,
            "same_group_when_people_drawn_again": round(float(np.mean(self.borders.alike)), 3),
            "groups": self._described(cut, labels, settled),
        }

    def _described(self, cut, labels, settled):
        r, grid = self.recordings, HexGrid()
        cells, back = np.unique(r.all.cell, axis=0, return_inverse=True)
        mine = labels[cut.nearest(np.array([grid.centre(tuple(c)) for c in cells]))][back]
        voice_group = labels[cut.home]
        out = []
        for g in range(int(labels.max()) + 1):
            here, full = mine == g, labels == g
            states = Counter(s for s, _ in {(s, p) for s, p in zip(r.all.state[here], r.all.person[here]) if s})
            out.append(
                {
                    "group": g,
                    "people": len(np.unique(r.all.person[here])),
                    "hexagons": int(full.sum()),
                    "settled_hexagons": int((settled[full] >= SETTLED).sum()),
                    "pitch_hz": round(hertz(r.level + float(self.voices.values[voice_group == g].mean()))),
                    "states_by_people": dict(states.most_common(8)),
                }
            )
        return out

    def across_archives(self):
        with self.run.stage("across archives"):
            return AcrossArchives(self.recordings, max(self.groups, 2)).scores()

    def groups_and_places(self):
        r = self.recordings
        with self.run.stage("groups and places"):
            east = np.array([side_of(a, b) == "East" for a, b in zip(r.all.lat, r.all.lng)])
            return {
                "each_group_against_its_neighbours": Neighbours(r, self.borders.cut, self.borders.labels).report(),
                "places_picked_by_eye": PickedByEye(r, east).report(),
            }

    def borrowed_calls(self):
        out = {}
        with self.run.stage("borrowed calls") as stage:
            tick = Counted(stage, DEALS * FOLDS * len(self.recordings.borrowed))
            for n, twin in enumerate(self.recordings.borrowed):
                voices = self.recordings.voices(measure=twin)
                skill = Skill(Trial(voices, [SmoothDrawn(), Borderless()], tick=tick))
                out[f"set {n + 1}"] = {
                    "groups_accepted": skill.groups_accepted(drawn=SmoothDrawn),
                    "skill_of_two_groups": skill.of(SmoothDrawn.name(2)),
                    "skill_of_no_borders": skill.of(Borderless.NAME),
                }
        return out

    def controls(self):
        with self.run.stage("dealt and planted maps") as stage:
            controls = Controls()
            controls.tick = Counted(stage, controls.jobs)
            return controls.run()


def main():
    results = {}
    study = Study(Run("0344 pitch regions", STAGES))
    for name, step in (
        ("counts", study.counts),
        ("left_out_places", study.left_out_places),
        ("map", study.the_map),
        ("across_archives", study.across_archives),
        ("tests", study.groups_and_places),
        ("borrowed_calls", study.borrowed_calls),
        ("controls", study.controls),
    ):
        results[name] = step()
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "map"}, indent=1))


if __name__ == "__main__":
    main()
