"""Does BirdNET's fingerprint of a call place a crow better than seven measures, and is the gain in the voice?"""

import json
import sys

import numpy as np
from fingerprints import ARCHIVES, HERE, ROOT, SIDES, Fingerprint, Gain, Heard, XenoHeard  # isort: skip

from guessing import SEED, Folds, Guesser, Levels
from strangers import Twins

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["recordings", "three guesses", "labels dealt", "twins", "across archives", "Xeno-canto"]
BASE, PRINT, LEFT = "seven_measures", "fingerprint", "leftover_fingerprint"
BEATS, WORTH_SHOWING = 0.03, 0.75


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.clips = Heard()
            self.tasks = self.clips.tasks()
            self.sides = self.tasks[0]
            self.views = self.clips.views()

    def _levels(self, task, chances):
        kept = task.kept
        return Levels(chances[kept], task.label[kept], self.clips.person[kept], task.classes)

    def counts(self):
        c = self.clips
        return {
            **c.counts(),
            "recordings_with_a_twin_birdnet_heard": int(np.isfinite(c.twin_heard).all(1).sum()),
            "west_and_east_by_archive": {
                a: [int(((c.archive == a) & (self.sides.label == k)).sum()) for k in range(len(SIDES))] for a in ARCHIVES
            },
        }

    def guesses(self, stage):
        """Every view on every task, and what each gains over the seven measures and over the fingerprint."""
        c, out, done = self.clips, {}, 0
        for task in self.tasks:
            folds, found = Folds(c.person, task.label), {}
            for view in self.views:
                found[view.name] = self._levels(task, folds.held_out(view.rows, task.label, c.person, view.kind))
                done += 1
                stage.update(done, len(self.tasks) * len(self.views))
            out[task.name] = {
                "classes": task.classes,
                "chance": round(task.chance, 3),
                "recordings": int(task.kept.sum()),
                "views": {name: levels.report() for name, levels in found.items()},
                "gain_over_seven_measures": {
                    name: Gain(levels, found[BASE]).report() for name, levels in found.items() if name != BASE
                },
                "gain_over_fingerprint": {
                    name: Gain(levels, found[PRINT]).report() for name, levels in found.items() if name not in (BASE, PRINT)
                },
                "recordists_right_by_class": {name: found[name].by_class() for name in (BASE, PRINT)},
            }
        return out

    def dealt(self):
        c, rng, out = self.clips, np.random.default_rng(SEED), {}
        for task in self.tasks:
            shuffled = task.dealt(c.person, rng)
            chances = Folds(c.person, shuffled.label).held_out(c.heard, shuffled.label, c.person, Fingerprint)
            out[task.name] = self._levels(shuffled, chances).report()
        return out

    def twins(self, stage):
        c, task = self.clips, self.sides
        twins, real = Twins(task.label, c.person, c.twin_donor, c.donor_person, Folds(c.person, task.label)), {}
        shown = [view for view in self.views if view.twins is not None]
        for n, view in enumerate(shown, 1):
            real[view.name] = self._levels(task, twins.hear(view)).report()
            stage.update(n, len(shown))
        return {"real_calls_same_models": real, **twins.report()}

    def across_archives(self):
        c, task, out = self.clips, self.sides, {}
        shown = [view for view in self.views if view.name in (BASE, PRINT, "quiet_gaps")]
        for source, target in (ARCHIVES, ARCHIVES[::-1]):
            train, test = c.fresh[source] & task.kept, c.fresh[target] & task.kept
            found = {}
            for view in shown:
                model = view.kind().fit(view.rows[train], task.label[train])
                found[view.name] = Levels(model.chances(view.rows[test]), task.label[test], c.person[test], task.classes)
            out[f"learned_on_{source}_scored_on_{target}"] = {
                "learned_from_recordists": len(set(c.person[train])),
                "scored_on_recordists": [len(set(c.person[test & (task.label == k)])) for k in range(len(SIDES))],
                "views": {name: levels.report() for name, levels in found.items()},
                "fingerprint_over_seven_measures": Gain(found[PRINT], found[BASE]).report(),
            }
        return out

    def xeno_canto(self):
        c, task, outside = self.clips, self.sides, XenoHeard()
        keep = np.isin(outside.side, SIDES)
        truth = np.array([SIDES.index(s) for s in outside.side[keep]])
        shown = {BASE: (Guesser, c.raw, outside.raw), PRINT: (Fingerprint, c.heard, outside.heard)}
        found = {}
        for name, (kind, rows, theirs) in shown.items():
            model = kind().fit(rows[task.kept], task.label[task.kept])
            found[name] = Levels(model.chances(theirs[keep]), truth, outside.person[keep], list(SIDES))
        return {
            "recordings": int(keep.sum()),
            "recordists_by_class": [len(set(outside.person[keep][truth == k])) for k in range(len(SIDES))],
            "views": {name: levels.report() for name, levels in found.items()},
            "fingerprint_over_seven_measures": Gain(found[PRINT], found[BASE]).report(),
        }


class Verdict:
    """The bars of PLAN.md read off the results."""

    def __init__(self, results):
        self.sides = results["guesses"]["west_or_east"]
        self.twins = results["twins"]

    def report(self):
        views, voice = self.sides["views"], self.twins["voice"]
        gain = self.sides["gain_over_seven_measures"][PRINT]["one_recording"]
        voice_gain = voice[f"{PRINT}_over_{BASE}"]
        beats, in_the_voice = gain[0] > BEATS and gain[1] > 0, voice_gain[1] > 0
        groups = [found for key, found in self.twins["background"][PRINT].items() if key != "average"]
        background = any(not (low <= 0.5 <= high) for _, low, high in groups)
        more = views[LEFT]["one_recording"][1] > 0.5 and voice[LEFT]["average"][1] > 0.5
        return {
            "beats_the_measures_by_over_3_points": bool(beats),
            "the_gain_is_in_the_voice": bool(in_the_voice),
            "the_fingerprint_places_a_crow_better": bool(beats and in_the_voice),
            "it_is_reading_the_background": bool(background),
            "more_to_an_accent_than_the_seven_measures": bool(more),
            "worth_showing_a_visitor": bool(views[PRINT]["one_recording"][0] >= WORTH_SHOWING and not background),
        }


def main():
    study, results = Study(Run("0349 fingerprint regions", STAGES)), {}

    def save():
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    results["counts"] = study.counts()
    with study.run.stage("three guesses") as stage:
        results["guesses"] = study.guesses(stage)
        save()
    with study.run.stage("labels dealt"):
        results["labels_dealt"] = study.dealt()
    with study.run.stage("twins") as stage:
        results["twins"] = study.twins(stage)
        save()
    with study.run.stage("across archives"):
        results["across_archives"] = study.across_archives()
    with study.run.stage("Xeno-canto"):
        results["xeno_canto"] = study.xeno_canto()
    results["verdict"] = Verdict(results).report()
    save()
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
