"""Claim 3: what the plan's rules say on maps whose truth is known.

People are dealt at random among the places, so geography is gone. Then either
nothing is planted, or the hand-drawn West is lowered in pitch by 0.64 of a
person-to-person spread with a sharp edge, the size 0326 found. Asked of each
map: how many groups does each cut accept, with five deals as in the real test
and with two as in the experiment's controls, and does the borderless map
"beat" groups even though the planted border is perfectly sharp?

Two more kinds make a fair pair. One has no border at all: pitch falls in
proportion from 92 degrees west to 112 degrees west, by the same 0.64 in
total. The other lowers everything west of 102 degrees west by 0.64 at once.
They shift the same part of the map, one gradually and one sharply.

The experiment's own control always raised the South as well. Those maps are
made here too, to show how much of its "western group accepted" came from that.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import maincopies
import numpy as np
from crowtable import PITCH, ROOT, MainTable
from leftout import Borderless, DataDrawn, HandDrawn, Skill, SmoothedCutMap, Trial, Voices

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

HERE = Path(__file__).resolve().parent
WORKERS = 6
MAPS = 100
WEST_SHIFT = -0.64
SIX = "six hand-drawn regions"
RAMP = "ramp with no border"
RAMP_FROM, RAMP_TO = -92.0, -112.0
LINE = "sharp line at 102 degrees west"
LINE_AT = -102.0
FULL = ("no geography", "sharp west", RAMP, LINE)
SOUTH_TOO = {"sharp west, and the South raised by 0.2": 0.2, "sharp west, and the South raised by 0.5": 0.5}


class Worker:
    voices = None

    @classmethod
    def load(cls):
        table = MainTable()
        table.keep(~np.isin(table.ids, list(maincopies.later_of_each_pair(0.9))))
        cls.voices = Voices.of(table.person, table.cell, table.lat, table.lng, table.clean)

    @classmethod
    def made(cls, kind, seed):
        voices = cls.voices.dealt(np.random.default_rng([4242, seed]))
        if kind == RAMP:
            along = np.clip((RAMP_FROM - voices.lng) / (RAMP_FROM - RAMP_TO), 0, 1)
            values = voices.values.copy()
            values[:, PITCH] += WEST_SHIFT * along
            return voices.with_values(values)
        if kind == LINE:
            return voices.shifted(voices.lng < LINE_AT, PITCH, WEST_SHIFT)
        if kind != "no geography":
            voices = voices.shifted(voices.side == "West", PITCH, WEST_SHIFT)
        if kind in SOUTH_TOO:
            voices = voices.shifted(voices.region == "South", PITCH, SOUTH_TOO[kind])
        return voices

    @classmethod
    def job(cls, spec):
        kind, seed = spec
        voices = cls.made(kind, seed)
        out = {"kind": kind}
        for deals in (2,) if kind in SOUTH_TOO else (2, 5):
            planned, smoothed = DataDrawn(), DataDrawn(kind=SmoothedCutMap, label="smoothed groups")
            models = [planned, smoothed]
            if deals == 5:
                models += [HandDrawn(SIX, "region"), Borderless()]
            skill = Skill(Trial(voices, models, deals=range(deals)))
            out[f"planned_{deals}"] = skill.accepted(planned)
            out[f"smoothed_{deals}"] = skill.accepted(smoothed)
            if deals == 5:
                accepted = planned.name(max(out["planned_5"], 2))
                lead = skill.of(Borderless.name, against=SIX)
                out["borderless_beats_two_groups"] = skill.of(Borderless.name, against=accepted)[1] > 0
                out["borderless_beats_six_regions"] = lead[1] > 0
                out["six_regions_beat_borderless"] = lead[2] < 0
                out["two_groups_worse_than_six_regions"] = skill.of(accepted, against=SIX)[2] < 0
                out["lead"] = lead[0]
                out["borderless"] = skill.of(Borderless.name)[0]
                out["six"] = skill.of(SIX)[0]
        return out


def share(rows, key, test=bool):
    return round(float(np.mean([test(r[key]) for r in rows])), 2)


def middle(rows, key):
    return round(float(np.median([r[key] for r in rows])), 4)


def summary(kind, rows):
    two_or_more = lambda k: k >= 2  # noqa: E731
    if kind in SOUTH_TOO:
        return {
            "maps": len(rows),
            "planned_cut_accepts_two_or_more_with_two_deals": share(rows, "planned_2", two_or_more),
            "planned_cut_accepts_three_or_more_with_two_deals": share(rows, "planned_2", lambda k: k >= 3),
        }
    return {
        "maps": len(rows),
        "planned_cut_accepts_two_or_more_with_two_deals": share(rows, "planned_2", two_or_more),
        "planned_cut_accepts_two_or_more_with_five_deals": share(rows, "planned_5", two_or_more),
        "planned_cut_accepts_three_or_more_with_five_deals": share(rows, "planned_5", lambda k: k >= 3),
        "smoothed_cut_accepts_two_or_more_with_two_deals": share(rows, "smoothed_2", two_or_more),
        "smoothed_cut_accepts_two_or_more_with_five_deals": share(rows, "smoothed_5", two_or_more),
        "smoothed_cut_accepts_three_or_more_with_five_deals": share(rows, "smoothed_5", lambda k: k >= 3),
        "borderless_beats_the_two_data_drawn_groups": share(rows, "borderless_beats_two_groups"),
        "borderless_beats_six_regions": share(rows, "borderless_beats_six_regions"),
        "six_regions_beat_borderless": share(rows, "six_regions_beat_borderless"),
        "two_data_drawn_groups_worse_than_six_regions": share(rows, "two_groups_worse_than_six_regions"),
        "median_skill_of_the_borderless_map": middle(rows, "borderless"),
        "median_skill_of_six_regions": middle(rows, "six"),
        "median_lead_of_borderless_over_six_regions": middle(rows, "lead"),
    }


def main():
    """With kinds of map as arguments, only those are made again and the rest of the stored result is kept."""
    target = HERE / "planted-audit.json"
    kinds = sys.argv[1:] or [*FULL, *SOUTH_TOO]
    results = json.loads(target.read_text()) if sys.argv[1:] and target.exists() else {}
    specs = [(kind, seed) for kind in kinds for seed in range(MAPS // 2 if kind in SOUTH_TOO else MAPS)]
    rows = []
    with (
        Run("0331 audit: planted maps", ["maps"]).stage("maps") as stage,
        ProcessPoolExecutor(WORKERS, initializer=Worker.load) as pool,
    ):
        for n, row in enumerate(pool.map(Worker.job, specs), 1):
            rows.append(row)
            stage.update(n, len(specs))
    for kind in kinds:
        results[kind] = summary(kind, [r for r in rows if r["kind"] == kind])
    target.write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
