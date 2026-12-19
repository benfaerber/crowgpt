"""Is place in BirdNET's fingerprint one dial or several, and is the interior West a blend of California and the East?"""

import json
import sys

import numpy as np
from dials import HERE, Between, Cleaned, Contest, Distances, Front  # isort: skip

from fingerprints import ROOT, SEED, Heard
from hexvoices import EAST, Recordings, region
from regionset import Task

sys.path.append(str(HERE.parent / "0621-fingerprint-map"))
sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402
from western import SoundsWestern  # noqa: E402

SIX = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
THREE = ("California", "Interior West", "East")
FOUR = ("California", "Interior West", "Pacific Northwest", "East")
STAGES = ["recordings", "contests", "labels dealt", "distances"]
DEALS = 3
CALLS, GAPS, CLEANED = "calls", "quiet_gaps", "calls_less_the_recording"
LEANS = (0.35, 0.65)


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.clips, at = Heard(), Recordings()
            if not (at.ids == np.array([r.id for r in self.clips.table.rows])).all():
                raise ValueError("0331's recordings no longer line up with 0326's table")
            name = [region(a, b) for a, b in zip(at.lat, at.lng)]
            pooled = ["East" if n in EAST else n for n in name]
            self.tasks = {
                "six_regions": Task.named("six_regions", SIX, name),
                "california_interior_east": Task.named("california_interior_east", THREE, pooled),
            }
            self.four = Task.named("four", FOUR, pooled)
            self.western = SoundsWestern().aligned(at.ids)
        c = self.clips
        known = c.conditions.shape[1] + c.gaps.shape[1]
        self.views = {
            CALLS: (Front, c.heard),
            GAPS: (Front, c.gaps),
            CLEANED: (Cleaned.knowing(c.conditions.shape[1], known), np.hstack([c.conditions, c.gaps, c.heard])),
        }

    def counts(self):
        c, six = self.clips, self.tasks["six_regions"]
        return {
            "recordings": len(c.person),
            "recordists": len(set(c.person)),
            "by_region": {
                name: [int((six.label == k).sum()), len(set(c.person[six.label == k]))] for k, name in enumerate(SIX)
            },
        }

    def contests(self, stage):
        out, self.held = {}, {}
        for done, (view, (front, rows)) in enumerate(self.views.items()):
            out[view] = {}
            for name, task in self.tasks.items():
                contest = Contest(self.clips.person, task.label, task.classes, front)
                out[view][name] = contest.report(rows)
                self.held[view, name] = contest
            stage.update(done + 1, len(self.views))
        return out

    def calls_over_gaps(self):
        """The gain from extra dials in the calls, less the same gain in the quiet gaps, over the same resamples."""
        out = {}
        for name in self.tasks:
            gains = []
            for view in (CALLS, GAPS):
                contest = self.held[view, name]
                first, last = contest.values[0], contest.values[-1]
                gains.append((last[0] - first[0], last[1] - first[1]))
            out[name] = self.held[CALLS, name].scored.gain(*gains)
        return out

    def dealt(self, stage):
        rng, out = np.random.default_rng(SEED), {}
        front, rows = self.views[CALLS]
        for done, (name, task) in enumerate(self.tasks.items()):
            found = [
                Contest(self.clips.person, task.dealt(self.clips.person, rng).label, task.classes, front).report(rows)
                for _ in range(DEALS)
            ]
            out[name] = {
                key: round(float(np.mean([f[key][0] for f in found])), 3)
                for key in found[0]
                if key.startswith("dials_") or key == "every_direction"
            }
            stage.update(done + 1, len(self.tasks))
        return out

    def distances(self, stage):
        out, person = {}, self.clips.person
        for done, view in enumerate((CALLS, GAPS)):
            front, rows = self.views[view]
            six = Distances(rows, person, self.tasks["six_regions"].label, SIX, front)
            three = Distances(rows, person, self.tasks["california_interior_east"].label, THREE, front)
            four = Distances(rows, person, self.four.label, FOUR, front)
            out[view] = {
                "share_of_the_distance_between_six_regions_by_dial": six.spread_by_dial(),
                "squared_distance_between_regions": {
                    a: {b: round(float(v), 2) for b, v in zip(SIX, row)} for a, row in zip(SIX, six.squared())
                },
                "interior_west_between_east_and_california": Between(three, "East", "California", "Interior West").report(),
                "not_planned_northwest_coast_between_east_and_california": Between(
                    four, "East", "California", "Pacific Northwest"
                ).report(),
            }
            stage.update(done + 1, 2)
        return out

    def leanings(self):
        """Not planned. Each recordist's average chance of West from 0621's model: in between, or some western and some eastern?"""
        task, person, out = self.tasks["california_interior_east"], self.clips.person, {}
        for k, name in enumerate(THREE):
            mine = task.label == k
            people, who = np.unique(person[mine], return_inverse=True)
            mean = np.bincount(who, self.western[mine]) / np.bincount(who)
            low, high = LEANS
            out[name] = {
                "recordists": len(people),
                "sound_eastern": round(float((mean < low).mean()), 3),
                "in_between": round(float(((mean >= low) & (mean <= high)).mean()), 3),
                "sound_western": round(float((mean > high).mean()), 3),
            }
        return out


class Verdict:
    """The plan's bars, applied as written."""

    def __init__(self, found):
        self.found = found

    @staticmethod
    def _clear(gain, bar):
        return gain[0] > bar and gain[1] > 0

    def report(self):
        f = self.found
        six, three = (f["contests"][CALLS][name] for name in ("six_regions", "california_interior_east"))
        dealt = f["labels_dealt"]["six_regions"]
        several = (
            self._clear(six["all_over_one"], 0.05)
            and self._clear(six["two_over_one"], 0.02)
            and all(abs(v - 1 / len(SIX)) < 0.03 for v in dealt.values())
        )
        second = self._clear(three["two_over_one"], 0.03)
        off = f["distances"][CALLS]["interior_west_between_east_and_california"]["off_the_line_squared"][1] > 0
        low, high = f["extra_dials_in_calls_over_quiet_gaps"]["six_regions"][1:]
        return {
            "place_has_more_than_one_dial": several,
            "a_second_dial_finds_the_interior_west": second,
            "the_interior_west_is_off_the_line": off,
            "the_interior_west_is_its_own_thing": "yes" if second and off else "mixed" if second or off else "no",
            "it_could_be_the_place": low <= 0 <= high,
        }


def main():
    study, results = Study(Run("0623 one dial or several", STAGES)), {}
    results["counts"] = study.counts()
    with study.run.stage("contests") as stage:
        results["contests"] = study.contests(stage)
    results["extra_dials_in_calls_over_quiet_gaps"] = study.calls_over_gaps()
    with study.run.stage("labels dealt") as stage:
        results["labels_dealt"] = study.dealt(stage)
    with study.run.stage("distances") as stage:
        results["distances"] = study.distances(stage)
    results["not_planned_leanings"] = study.leanings()
    results["verdict"] = Verdict(results).report()
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
