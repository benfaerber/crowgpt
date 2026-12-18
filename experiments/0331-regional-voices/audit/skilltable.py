"""Claims 2 and 3: the skill table rebuilt with the audit's own code, then attacked.

Attacks on the borderless map's lead: a buffer of hexagons left out of the
fitting around every held-out tile, stricter merging of people, looser
dropping of copies, other deals of the tiles, larger tiles, each fixed reach,
each measure and each tile left out. And one question the plan's rule does not
ask: does a smooth map still win when the hand-drawn borders are kept and the
smoothing is done inside them?
"""

import json
import sys
from collections import Counter
from pathlib import Path

import maincopies
import numpy as np
from crowtable import DATA, FOLDER, MEASURES, MainTable, Rows, km
from leftout import (
    REACHES, Borderless, CutMap, DataDrawn, FixedReach, HandDrawn, Skill, SmoothedCutMap,
    SmoothInsideSides, Trial, Voices,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

HERE = Path(__file__).resolve().parent
SIX, SIDES = "six hand-drawn regions", "hand-drawn West, East and Pacific Northwest"
NB = Borderless.name


class Tables:
    """The main table under each way of merging people and dropping copies."""

    def __init__(self):
        self.source = Rows()

    def voices(self, shared_days=2, lookalikes=False, within_km=1.0, copies=0.9, also_drop=()):
        table = MainTable(shared_days, lookalikes, within_km, source=self.source)
        drop = maincopies.later_of_each_pair(copies) | set(also_drop)
        table.keep(~np.isin(table.ids, list(drop)))
        self.last = table
        return Voices.of(table.person, table.cell, table.lat, table.lng, table.clean)

    def experiments_twenty(self):
        """Files the experiment dropped as copies under another name: in the audit's table, not in its cache."""
        import pickle

        theirs = pickle.loads((DATA / "experiments" / FOLDER.name / "recordings.pkl").read_bytes())["ids"]
        return set(self.last.ids.tolist()) - set(theirs.tolist())


class Scores:
    def __init__(self, voices, deals=range(5), hashed=True, buffer=0, tile_size=1, extra=(), block=1, apart_km=0):
        self.drawn, self.smoothed = DataDrawn(), DataDrawn(kind=SmoothedCutMap, label="smoothed groups")
        self.borderless = Borderless(hashed=hashed, buffer=buffer, apart_km=apart_km)
        self.fixed = FixedReach(300)
        models = [self.drawn, self.smoothed, HandDrawn(SIX, "region"), HandDrawn(SIDES, "side"), self.borderless, self.fixed]
        models += list(extra)
        self.trial = Trial(voices, models, deals, hashed, buffer, tile_size, apart_km)
        self.skill = Skill(self.trial, block=max(block, tile_size))

    def table(self):
        s = self.skill
        accepted = s.accepted(self.drawn)
        smooth_accepted = s.accepted(self.smoothed)
        return {
            "voices_scored": int((self.trial.tested > 0).sum()),
            "voices_fitted_on_average": round(float(np.mean(self.trial.fitted))),
            "skill": {name: s.of(name) for name in (NB, SIX, SIDES, "2 groups", "3 groups", "6 groups", "10 groups", "2 smoothed groups", "3 smoothed groups", "6 smoothed groups")},
            "steps": {f"{k} beyond {k - 1}": s.of(self.drawn.name(k), against=self.drawn.name(k - 1)) for k in range(2, 7)},
            "groups_accepted": accepted,
            "smoothed_steps": {f"{k} beyond {k - 1}": s.of(self.smoothed.name(k), against=self.smoothed.name(k - 1)) for k in range(2, 7)},
            "smoothed_groups_accepted": smooth_accepted,
            "two_groups_beyond_six_regions": s.of("2 groups", against=SIX),
            "six_groups_beyond_six_regions": s.of("6 groups", against=SIX),
            "three_groups_beyond_sides": s.of("3 groups", against=SIDES),
            "two_smoothed_beyond_six_regions": s.of("2 smoothed groups", against=SIX),
            "six_smoothed_beyond_six_regions": s.of("6 smoothed groups", against=SIX),
            "no_borders_beyond_six_regions": s.of(NB, against=SIX),
            "no_borders_beyond_sides": s.of(NB, against=SIDES),
            "no_borders_beyond_two_groups": s.of(NB, against="2 groups"),
            "six_regions_beyond_sides": s.of(SIX, against=SIDES),
            "reach_chosen_km": {str(k): v for k, v in sorted(Counter(self.borderless.picked).items())},
        }

    def brief(self):
        s = self.skill
        return {
            "voices_scored": int((self.trial.tested > 0).sum()),
            "voices_fitted_on_average": round(float(np.mean(self.trial.fitted))),
            "no_borders": s.of(NB),
            "six_regions": s.of(SIX),
            "two_groups": s.of("2 groups"),
            "no_borders_beyond_six_regions": s.of(NB, against=SIX),
            "no_borders_beyond_sides": s.of(NB, against=SIDES),
            "reach_chosen_km": {str(k): v for k, v in sorted(Counter(self.borderless.picked).items())},
            "reach_fixed_at_300_km_beyond_six_regions": s.of(self.fixed.name, against=SIX),
            "two_groups_beyond_six_regions": s.of("2 groups", against=SIX),
            "two_groups_beyond_one": s.of("2 groups", against="1 groups"),
            "three_groups_beyond_two": s.of("3 groups", against="2 groups"),
            "groups_accepted": s.accepted(self.drawn),
            "smoothed_groups_accepted": s.accepted(self.smoothed),
        }


class NearTheLine:
    """Voices within some distance of the hand-drawn West-East line (102 W east of the Rockies)."""

    LINE = -102.0

    def __init__(self, voices, within_km=300):
        per_degree = 111.2 * np.cos(np.radians(voices.lat))
        self.near = np.abs(voices.lng - self.LINE) * per_degree <= within_km

    def split(self, scores):
        trial = scores.trial
        out = {}
        for name, which in (("within 300 km of the line", self.near), ("farther away", ~self.near)):
            base = trial.base[which].sum()
            out[name] = {
                "voices": int((which & (trial.tested > 0)).sum()),
                "skill_no_borders": round(float(1 - trial.error[NB][which].sum() / base), 4),
                "skill_six_regions": round(float(1 - trial.error[SIX][which].sum() / base), 4),
                "share_of_the_whole_lead": round(
                    float(
                        (trial.error[SIX][which].sum() - trial.error[NB][which].sum())
                        / (trial.error[SIX].sum() - trial.error[NB].sum())
                    ),
                    2,
                ),
            }
        return out


class ByNearestOtherTile:
    """The borderless map's lead, split by how close a voice is to the nearest voice in another tile."""

    BANDS = ((0, 50), (50, 100), (100, 200), (200, 10000))

    def __init__(self, voices):
        self.away = np.full(len(voices), np.inf)
        for i in range(len(voices)):
            others = (voices.tile != voices.tile[i]).any(1) & (voices.person != voices.person[i])
            self.away[i] = km(voices.lat[i], voices.lng[i], voices.lat[others], voices.lng[others]).min()

    def split(self, scores):
        trial = scores.trial
        whole = trial.error[SIX].sum() - trial.error[NB].sum()
        out = {}
        for low, high in self.BANDS:
            which = (self.away >= low) & (self.away < high) & (trial.tested > 0)
            base = trial.base[which].sum()
            out[f"{low} to {high} km" if high < 10000 else f"over {low} km"] = {
                "voices": int(which.sum()),
                "skill_no_borders": round(float(1 - trial.error[NB][which].sum() / base), 4),
                "skill_six_regions": round(float(1 - trial.error[SIX][which].sum() / base), 4),
                "share_of_the_whole_lead": round(float((trial.error[SIX][which].sum() - trial.error[NB][which].sum()) / whole), 2),
            }
        return out


class SkillAudit:
    def __init__(self):
        self.tables = Tables()
        self.voices = self.tables.voices()
        self.table = self.tables.last
        self.twenty = self.tables.experiments_twenty()

    def rebuilt(self, stage=None):
        voices = self.voices
        inside = [SmoothInsideSides(300, "side"), SmoothInsideSides(300, "region")]
        fixed = [FixedReach(r) for r in REACHES if r != 300]
        scores = Scores(voices, extra=inside + fixed)
        fixed = sorted(fixed + [scores.fixed], key=lambda m: m.reach)
        s = scores.skill
        found = scores.table()
        found["counts"] = {
            "recordings": len(self.table.ids),
            "people": len(np.unique(voices.person)),
            "voices": len(voices),
            "hexagons": len(np.unique(voices.cell, axis=0)),
            "tiles": len(np.unique(voices.tile, axis=0)),
        }
        found["each_fixed_reach"] = {
            m.name: {"skill": s.of(m.name), "beyond_six_regions": s.of(m.name, against=SIX)} for m in fixed
        }
        found["no_borders_beyond_six_regions_by_measure"] = {
            name: s.of(NB, against=SIX, measures=[i]) for i, name in enumerate(MEASURES)
        }
        found["no_borders_beyond_six_regions_without_each_measure"] = {
            name: s.of(NB, against=SIX, measures=[j for j in range(len(MEASURES)) if j != i])
            for i, name in enumerate(MEASURES)
        }
        found["no_borders_skill_by_measure"] = {name: s.of(NB, measures=[i]) for i, name in enumerate(MEASURES)}
        found["two_groups_skill_by_measure"] = {name: s.of("2 groups", measures=[i]) for i, name in enumerate(MEASURES)}
        found["no_borders_beyond_six_regions_without_each_tile"] = s.without_each_unit(NB, SIX)
        found["borders_kept_and_smoothed_inside"] = {
            m.name: {
                "skill": s.of(m.name),
                "beyond_six_regions": s.of(m.name, against=SIX),
                "no_borders_beyond_it": s.of(NB, against=m.name),
            }
            for m in inside
        }
        found["near_the_west_east_line"] = NearTheLine(voices).split(scores)
        found["by_distance_to_the_nearest_voice_in_another_tile"] = ByNearestOtherTile(voices).split(scores)
        found["no_borders_beyond_each_count_of_groups"] = {
            name: s.of(NB, against=name)
            for drawn in (scores.drawn, scores.smoothed)
            for name in (drawn.name(k) for k in range(2, 11))
        }
        wide = Skill(scores.trial, block=2)
        found["intervals_from_drawing_blocks_of_four_tiles"] = {
            "no_borders_beyond_six_regions": wide.of(NB, against=SIX),
            "two_groups_beyond_six_regions": wide.of("2 groups", against=SIX),
            "two_groups_beyond_one": wide.of("2 groups", against="1 groups"),
            "three_groups_beyond_two": wide.of("3 groups", against="2 groups"),
        }
        return found

    def attacks(self, stage=None):
        voices = self.voices
        loose = lambda: Scores(self.tables.voices(copies=0.7, also_drop=self.twenty)).brief()  # noqa: E731
        plan = {
            "twenty other deals of the tiles": lambda: Scores(voices, deals=range(100, 120), hashed=False).brief(),
            "hexagons bordering a held-out tile left out of the fitting": lambda: Scores(voices, buffer=1).brief(),
            "two rings of hexagons left out": lambda: Scores(voices, buffer=2).brief(),
            "no fitting voice within 25 km of a held-out one": lambda: Scores(voices, apart_km=25).brief(),
            "no fitting voice within 50 km of a held-out one": lambda: Scores(voices, apart_km=50).brief(),
            "no fitting voice within 100 km of a held-out one": lambda: Scores(voices, apart_km=100).brief(),
            "no fitting voice within 150 km of a held-out one": lambda: Scores(voices, apart_km=150).brief(),
            "no fitting voice within 250 km of a held-out one": lambda: Scores(voices, apart_km=250).brief(),
            "tiles four times the size": lambda: Scores(voices, tile_size=2).brief(),
            "tiles four times the size and bordering hexagons left out": lambda: Scores(voices, tile_size=2, buffer=1).brief(),
            "people merged on one shared day or a look-alike name nearby": lambda: self._strict(1, True, 1.0),
            "people merged on one shared day within 5 km, or a look-alike name": lambda: self._strict(1, True, 5.0),
            "files dropped at a likeness of 0.7, and the experiment's twenty": loose,
        }
        found = {}
        for n, (name, work) in enumerate(plan.items(), 1):
            found[name] = work()
            if stage:
                stage.update(n, len(plan))
        return found

    def _strict(self, days, lookalikes, within_km):
        voices = self.tables.voices(days, lookalikes, within_km)
        return {"people": len(np.unique(voices.person))} | Scores(voices).brief()

    def borrowed_calls(self, stage=None):
        """The planned cut on strangers' calls mixed into each recording's own background."""
        table, out = self.table, []
        for n in range(3):
            drawn = DataDrawn()
            lent = Voices.of(table.person, table.cell, table.lat, table.lng, table.borrowed(n))
            skill = Skill(Trial(lent, [drawn]))
            out.append({"groups_accepted": skill.accepted(drawn), "skill_of_two_groups": skill.of("2 groups")})
        return out

    def counts_across_deals(self, stage=None, sets=20):
        """How many groups the plan's rule accepts under other sets of five deals of the same tiles."""
        planned, smoothed = Counter(), Counter()
        for n in range(sets):
            drawn, smooth = DataDrawn(), DataDrawn(kind=SmoothedCutMap, label="smoothed groups")
            skill = Skill(Trial(self.voices, [drawn, smooth], deals=range(1000 + 5 * n, 1005 + 5 * n), hashed=False))
            planned[skill.accepted(drawn)] += 1
            smoothed[skill.accepted(smooth)] += 1
        return {
            "sets_of_five_deals": sets,
            "planned_cut_groups_accepted": {str(k): v for k, v in sorted(planned.items())},
            "smoothed_cut_groups_accepted": {str(k): v for k, v in sorted(smoothed.items())},
        }

    def run(self, wanted=()):
        stages = {
            "rebuilt": self.rebuilt,
            "attacks": self.attacks,
            "groups_accepted_across_deals": self.counts_across_deals,
            "borrowed_calls": self.borrowed_calls,
        }
        wanted = list(wanted) or list(stages)
        run, results = Run("0331 audit: skill table", wanted), {}
        for name in wanted:
            with run.stage(name) as stage:
                results[name] = stages[name](stage)
        return results


def main():
    """With stage names as arguments, only those are run again and the rest of the stored result is kept."""
    target = HERE / "skill-audit.json"
    stored = json.loads(target.read_text()) if sys.argv[1:] and target.exists() else {}
    results = stored | SkillAudit().run(sys.argv[1:])
    target.write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results))


if __name__ == "__main__":
    main()
