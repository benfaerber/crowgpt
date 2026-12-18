"""Exploratory, after the planned cut did worse than hand-drawn regions: cut the smoothed map."""

import json

import numpy as np
from borders import Borders
from cuts import MOST_GROUPS, Cut, DataDrawn
from describe import Description
from hexvoices import HERE, NAMES, Recordings
from rivals import SIDES, SIX, Borderless, HandDrawn, Smooth
from scoring import Skill, Trial


class SmoothCut(Cut):
    """Hexagons start from the borderless map's value there, so chance in small ones cannot steer the joins."""

    REACH = 300

    def _starting_averages(self, voices, place, count, full):
        return Smooth(voices).predict(self.centres, self.REACH) - self.base


class SmoothDrawn(DataDrawn):
    LABEL, CUT = "smoothed groups", SmoothCut


def main():
    recordings = Recordings()
    voices = recordings.voices()
    models = [DataDrawn(), SmoothDrawn(), HandDrawn(SIX, "region"), HandDrawn(SIDES, "side"), Borderless()]
    skill = Skill(Trial(voices, models))
    accepted = skill.groups_accepted(drawn=SmoothDrawn)
    chosen = SmoothDrawn.name(accepted)
    results = {
        "skill": {SmoothDrawn.name(k): skill.of(SmoothDrawn.name(k)) for k in range(2, MOST_GROUPS + 1)},
        "steps": {f"{k} beyond {k - 1}": v for k, v in skill.steps(drawn=SmoothDrawn).items()},
        "groups_accepted": accepted,
        "accepted_beyond_planned_cut": skill.of(chosen, against=DataDrawn.name(2)),
        "accepted_beyond_six_regions": skill.of(chosen, against=SIX),
        "accepted_beyond_sides": skill.of(chosen, against=SIDES),
        "no_borders_beyond_accepted": skill.of(Borderless.NAME, against=chosen),
        "each_count_against_rivals": {
            SmoothDrawn.name(k): {
                "beyond_six_regions": skill.of(SmoothDrawn.name(k), against=SIX),
                "no_borders_beyond_it": skill.of(Borderless.NAME, against=SmoothDrawn.name(k)),
            }
            for k in range(2, MOST_GROUPS + 1)
        },
        "skill_by_measure": {m: skill.of(chosen, measure=i) for i, m in enumerate(NAMES)},
        "maps": {},
    }
    for groups in sorted({2, 3, 4, accepted} - {1}):
        borders = Borders(voices, groups, cut=SmoothCut)
        described = Description(recordings, voices, borders)
        results["maps"][str(groups)] = described.summary()
        (HERE / f"map-smoothed-{groups}.json").write_text(json.dumps(described.chart(), indent=1) + "\n")
    (HERE / "exploratory.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "maps"}, indent=1))
    for groups, found in results["maps"].items():
        print(groups, "groups:", {k: v for k, v in found.items() if k != "groups"})
        for g in found["groups"]:
            print("  ", g["group"], g["people"], g["hexagons"], g["settled_hexagons"], g["pitch_hz"], g["average_in_spreads"])
            print("      ", g["states"])


if __name__ == "__main__":
    main()
