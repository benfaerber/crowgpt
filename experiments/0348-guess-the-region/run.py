"""Can a model guess where a crow was recorded from its measured calls, and is it the crow it is reading?"""

import json
import sys
from collections import Counter

import numpy as np
from regionset import ARCHIVES, HERE, NAMES, ROOT, SIDES, Clips, XenoClips  # isort: skip

from guessing import DRAWS, SEED, Boosted, Folds, Guesser, PerRecordist, Scored

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["recordings", "three tasks", "single calls", "across archives", "borrowed calls", "Xeno-canto", "state by state"]
PITCH = NAMES.index("pitch")
FEWEST_IN_A_STATE = 20
EXISTS, ACROSS, WORTH_SHOWING = 0.60, 0.55, 0.75


class Levels:
    """The same held-out chances scored for one recording and for one recordist."""

    def __init__(self, chances, truth, person, classes):
        self.chances, self.truth, self.person, self.classes = chances, truth, person, classes
        self.folded = PerRecordist(chances, truth, person)

    def report(self):
        one = Scored(self.truth, self.person, self.classes)
        many = Scored(self.folded.truth, self.folded.person, self.classes)
        out = {
            "one_recording": one.balanced(self.chances.argmax(1)),
            "one_recordist": many.balanced(self.folded.chances.argmax(1)),
        }
        if len(self.classes) == 2:
            out["first_class_recordist_scores_higher"] = one.ranked(self.chances[:, 0])
        return out

    def by_class(self):
        """Share of each class's recordists guessed right, one recordist one vote."""
        guess = self.folded.chances.argmax(1)
        return {
            name: round(float((guess[self.folded.truth == c] == c).mean()), 3)
            for c, name in enumerate(self.classes)
        }


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.clips = Clips()
            self.tasks = self.clips.tasks()
            self.sides = self.tasks[0]

    def _held_out(self, task, x, kind=Guesser):
        c, kept = self.clips, task.kept
        chances = Folds(c.person, task.label).held_out(x, task.label, c.person, kind)
        return Levels(chances[kept], task.label[kept], c.person[kept], task.classes)

    def task(self, task):
        c = self.clips
        people = [len(set(c.person[task.label == k])) for k in range(len(task.classes))]
        headline = self._held_out(task, c.measures)
        dealt = task.dealt(c.person, np.random.default_rng(SEED))
        return {
            "classes": task.classes,
            "chance": round(task.chance, 3),
            "recordings": int(task.kept.sum()),
            "recordists_by_class": people,
            "logistic": headline.report(),
            "recordists_right_by_class": headline.by_class(),
            "boosted": self._held_out(task, c.measures, Boosted).report(),
            "pitch_alone": self._held_out(task, c.measures[:, [PITCH]]).report(),
            "as_measured": self._held_out(task, c.raw).report(),
            "conditions_alone": self._held_out(task, c.conditions).report(),
            "labels_dealt": self._held_out(dealt, c.measures).report(),
        }

    def single_calls(self, task):
        c = self.clips
        label, person = task.label[c.call_of], c.person[c.call_of]
        weight = 1 / np.bincount(c.call_of, minlength=len(c.person))[c.call_of]
        chances = Folds(c.person, task.label).held_out(c.calls, label, person, weight=weight)
        kept = label >= 0
        scored = Scored(label[kept], person[kept], task.classes)
        return {"calls": int(kept.sum()), "one_call": scored.balanced(chances[kept].argmax(1), weight[kept])}

    def across_archives(self):
        c, task, out = self.clips, self.sides, {}
        for source, target in (ARCHIVES, ARCHIVES[::-1]):
            train, test = c.fresh[source] & task.kept, c.fresh[target] & task.kept
            model = Guesser().fit(c.measures[train], task.label[train])
            levels = Levels(model.chances(c.measures[test]), task.label[test], c.person[test], task.classes)
            out[f"learned_on_{source}_scored_on_{target}"] = {
                "learned_from_recordists": len(set(c.person[train])),
                "scored_on_recordists": [len(set(c.person[test & (task.label == k)])) for k in range(2)],
                **levels.report(),
            }
        return out

    def borrowed(self):
        """Twins scored by the model that never saw their host: whose side do they give away?"""
        c, task = self.clips, self.sides
        folds = Folds(c.person, task.label)
        real, *twins = folds.held_out(c.measures, task.label, c.person, also=[(twin, c.person) for twin in c.twins])
        west = np.concatenate([twin[:, 0] for twin in twins])
        host = np.tile(task.label, len(twins))
        person = np.tile(c.person, len(twins))
        donor = np.concatenate([np.where(rows >= 0, task.label[rows], -1) for rows in c.donor])
        usable = np.isfinite(west) & (host >= 0)
        known = usable & (donor >= 0)
        out = {
            "twins": int(usable.sum()),
            "twins_with_a_donor_on_either_side": int(known.sum()),
            "real_calls_same_recordings": Scored(task.label[task.kept], c.person[task.kept], SIDES).ranked(real[task.kept, 0]),
            "donor_side_from_the_twin": Scored(donor[known], person[known], SIDES).ranked(west[known]),
            "host_side_from_the_twin": Scored(host[usable], person[usable], SIDES).ranked(west[usable]),
            "host_side_donors_from_one_side": {},
        }
        for k, side in enumerate(SIDES):
            mine = known & (donor == k)
            out["host_side_donors_from_one_side"][f"{side} donors"] = {
                "twins_in_western_and_eastern_backgrounds": [int((mine & (host == h)).sum()) for h in range(2)],
                "western_background_scores_more_western": Scored(host[mine], person[mine], SIDES).ranked(west[mine]),
            }
        return out

    def xeno_canto(self):
        c, task, outside = self.clips, self.sides, XenoClips()
        model = Guesser().fit(c.raw[task.kept], task.label[task.kept])
        keep = np.isin(outside.side, SIDES)
        truth = np.array([SIDES.index(s) for s in outside.side[keep]])
        levels = Levels(model.chances(outside.raw[keep]), truth, outside.person[keep], list(SIDES))
        return {
            "recordings": int(keep.sum()),
            "recordists_by_class": [len(set(outside.person[keep][truth == k])) for k in range(2)],
            **levels.report(),
        }

    def states(self):
        """Per state, the share of its recordists guessed western, and whether states on one side differ."""
        c, task = self.clips, self.sides
        kept = task.kept
        levels = self._held_out(task, c.measures)
        folded = levels.folded
        home = self._home_states(c.state[kept], c.person[kept], task.label[kept])
        state = np.array([home[p, t] for p, t in zip(folded.person, folded.truth)])
        west = folded.chances[:, 0]
        table, spread = {}, {}
        rng = np.random.default_rng(SEED)
        for k, side in enumerate(SIDES):
            tally = Counter(state[(folded.truth == k) & (state != "")])
            enough = sorted(s for s, n in tally.items() if n >= FEWEST_IN_A_STATE)
            mine = (folded.truth == k) & np.isin(state, enough)
            for s in enough:
                here = mine & (state == s)
                table[s] = {
                    "side": side,
                    "recordists": int(here.sum()),
                    "guessed_west": round(float((west[here] > 0.5).mean()), 3),
                    "mean_chance_of_west": round(float(west[here].mean()), 3),
                }
            found = self._spread(west[mine], state[mine])
            dealt = np.array([self._spread(west[mine], rng.permutation(state[mine])) for _ in range(DRAWS)])
            spread[side] = {
                "states": len(enough),
                "recordists": int(mine.sum()),
                "spread_of_state_averages": round(found, 4),
                "spread_with_recordists_dealt_among_states": round(float(dealt.mean()), 4),
                "p": round(float((1 + (dealt >= found).sum()) / (1 + DRAWS)), 4),
            }
        return {"by_state": dict(sorted(table.items(), key=lambda item: -item[1]["mean_chance_of_west"])), "between_states_on_one_side": spread}

    @staticmethod
    def _home_states(state, person, truth):
        tally = {}
        for s, p, t in zip(state, person, truth):
            tally.setdefault((p, int(t)), Counter())[s] += 1
        return {key: max(sorted(found), key=found.get) for key, found in tally.items()}

    @staticmethod
    def _spread(values, group):
        names, index = np.unique(group, return_inverse=True)
        count = np.bincount(index)
        mean = np.bincount(index, values) / count
        return float(np.sqrt((count * (mean - values.mean()) ** 2).sum() / count.sum()))


class Verdict:
    """The two bars of PLAN.md read off the results."""

    def __init__(self, results):
        self.sides = results["tasks"]["west_or_east"]
        self.across = results["across_archives"]
        self.borrowed = results["borrowed_calls"]

    def report(self):
        one = self.sides["logistic"]["one_recording"]
        across = [found["one_recording"][0] for found in self.across.values()]
        hosts = [found["western_background_scores_more_western"] for found in self.borrowed["host_side_donors_from_one_side"].values()]
        return {
            "a_guesser_exists": bool(one[1] > EXISTS and min(across) > ACROSS),
            "one_recording_interval_above_60": bool(one[1] > EXISTS),
            "above_55_across_archives_both_ways": bool(min(across) > ACROSS),
            "worth_showing_a_visitor": bool(one[0] >= WORTH_SHOWING),
            "background_gives_nothing_away": bool(all(low <= 0.5 <= high for _, low, high in hosts)),
            "conditions_alone_guess_as_well_as_the_calls": bool(
                self.sides["conditions_alone"]["one_recording"][0] >= one[0]
            ),
        }


def main():
    study, results = Study(Run("0348 guess the region", STAGES)), {}

    def save():
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    results["counts"] = study.clips.counts()
    with study.run.stage("three tasks"):
        results["tasks"] = {task.name: study.task(task) for task in study.tasks}
        save()
    with study.run.stage("single calls"):
        for task in study.tasks:
            results["tasks"][task.name] |= study.single_calls(task)
        save()
    with study.run.stage("across archives"):
        results["across_archives"] = study.across_archives()
    with study.run.stage("borrowed calls"):
        results["borrowed_calls"] = study.borrowed()
        save()
    with study.run.stage("Xeno-canto"):
        results["xeno_canto"] = study.xeno_canto()
    with study.run.stage("state by state"):
        results["states"] = study.states()
    results["verdict"] = Verdict(results).report()
    save()
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
