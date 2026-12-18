"""Is the high-pitched Appalachian piece Fish Crows filed as American Crows?"""

import json
import sys
from collections import Counter

import numpy as np
from patchgap import HERE, NAMES, PUBLISHED, ROOT, Sample  # isort: skip

from birdlists import Checklists
from callmap import SixPieces
from catalogue import Catalogue
from checks import Checks, Verdict
from extract import Detections
from hexvoices import Albers, HexGrid
from knownfish import MEASURES, FiledAsFishCrow, FishAgainstAmerican
from plantedtruth import Planted

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["sample", "checklists and tests", "recordings filed as Fish Crow", "refusals", "planted answers"]
EXPECTED = {"A": 0.73, "B": 0.65, "both": 0.67}
PIECES = {"patch": (3,), "around": (2, 5)}


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("sample"):
            self.sample = Sample()
            self.pitch = self.sample.pitch[:, 0]
            self.heard = Detections()

    def same_numbers_first(self):
        found = self.sample.patch_gap(self.pitch)
        for archive, expected in EXPECTED.items():
            if abs(found[archive]["gap"] - expected) > 0.011:
                raise SystemExit(f"published contrast not reproduced: {archive} {found[archive]}")
        return found

    def tests(self):
        with self.run.stage("checklists and tests"):
            self.lists = Checklists()
            self.checks = checks = Checks(self.sample, self.lists, self.heard)
            found = checks.all(self.pitch)
            found["by_place"]["slope_inside_the_patch"] = checks.slope(self.pitch)
            borrowed = {
                f"set {n + 1}": checks.by_place(twin[:, 0])["clear_hexagons_only"]
                for n, twin in enumerate(self.sample.borrowed)
            }
            return {
                "checklists_on_disk": len(self.lists.complete),
                "complete": int(sum(self.lists.complete.values())),
                "naming_fish_crow": int(sum(self.lists.names.values())),
                "sizes": checks.sizes(),
            }, found, borrowed

    def known_fish_crows(self):
        with self.run.stage("recordings filed as Fish Crow") as stage:
            filed = FiledAsFishCrow(tick=stage.update)
            against = FishAgainstAmerican(filed).report()
        s = self.sample
        patch = {name: s.patch_gap(s.measure(name), archives=("both",))["both"] for name in MEASURES}
        needed = {}
        for name in MEASURES:
            gap = against["gap"][name]["gap"][0]
            needed[name] = {
                "patch_gap": patch[name],
                "fish_minus_american": against["gap"][name]["gap"],
                "share_of_fish_crows_needed": round(patch[name]["gap"] / gap, 3) if gap else None,
            }
        return {"slipping_through": filed.slipping_through(), "measured": against, "share_needed": needed}

    def refusals(self):
        """Of American Crow recordings with a confident crow, the share 0326 refused for a Fish Crow, by piece."""
        with self.run.stage("refusals"):
            project, grid, pieces = Albers(), HexGrid(), SixPieces()
            rows = [r for r in Catalogue().recordings if r.archive in "AB"]
            piece = pieces.of(np.array([grid.cell(*project(r.lat, r.lng)) for r in rows]))
            reason = np.array([self.heard.refusal(r.id) or "kept" for r in rows])
            person = np.array([r.person for r in rows])
        out = {}
        for name, groups in PIECES.items():
            here = np.isin(piece, groups) & (reason != "no confident American Crow")
            refused = here & (reason == "Fish Crow present")
            out[name] = {
                "recordings_with_a_confident_american_crow": int(here.sum()),
                "refused_for_a_fish_crow": int(refused.sum()),
                "share": round(float(refused.sum() / here.sum()), 4),
                "people": len(np.unique(person[here])),
                "people_with_a_refusal": len(np.unique(person[refused])),
                "reasons": dict(Counter(reason[np.isin(piece, groups)]).most_common()),
            }
        return out

    def planted(self):
        with self.run.stage("planted answers") as stage:
            planted, done = Planted(), [0]

            def tick():
                done[0] += 1
                stage.update(done[0], planted.jobs)

            planted.tick = tick
            return planted.run()


def main():
    study, results = Study(Run("0346 Fish Crows in Appalachia", STAGES)), {}

    def save():
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    results["published_contrast_reproduced"] = study.same_numbers_first()
    results["checklists"], results["tests"], results["borrowed_calls_in_clear_hexagons"] = study.tests()
    verdict = Verdict(results["tests"])
    results["verdict"] = {"reading": verdict.reading(), "parts": verdict.parts(), "published_gap": PUBLISHED}
    save()
    results["recordings_filed_as_fish_crow"] = study.known_fish_crows()
    results["refused_for_a_fish_crow"] = study.refusals()
    save()
    results["planted_answers"] = study.planted()
    save()
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
