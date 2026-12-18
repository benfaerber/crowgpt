"""Is harmonic contrast regional in each archive, in which places, and apart from pitch?"""

import json
import sys

import numpy as np
from callmap import HARMONIC, HERE, NAMES, REACH_KM, ROOT, SHAPE, CallRecordings, HexGrid  # isort: skip

from dealtmaps import Controls
from rivals import Smooth
from tests import (
    AcrossArchives,
    LeftOutTiles,
    Places,
    TwoMeasures,
    Unexplained,
    excludes_zero,
    same_sign_in_both,
)
from xeno import XenoCanto

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = [
    "recordings",
    "pitch as a check",
    "whole map",
    "borrowed calls",
    "close recordings",
    "pitch removed",
    "Xeno-canto",
    "dealt and planted maps",
]
PITCH_PLACES = [
    "West against East",
    "Florida against the rest of the East",
    "New England, the Maritimes and Quebec against the rest of the East",
    "Georgia, the Carolinas, Alabama and Tennessee against the rest of the East",
]
THIRD = 1 / 3


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.recordings = r = CallRecordings()
            self.harmonic = r.measure(HARMONIC)
            self.across, self.tiles, self.places = AcrossArchives(r), LeftOutTiles(r), Places(r)

    def _all_three(self, values, keep=None):
        return {
            "across_archives": self.across.scores(values, keep),
            "left_out_tiles": self.tiles.skill(values, keep),
            "places": self.places.report(values, keep),
        }

    def counts(self):
        r = self.recordings
        voices = r.voices_of(self.harmonic)
        column = r.all.raw[:, NAMES.index(HARMONIC)]
        return {
            "recordings": len(r.person),
            "people": len(np.unique(r.person)),
            "voices": len(voices),
            "average_as_measured_db": round(float(np.nanmean(column)), 2),
            "spread_between_people_in_one_hexagon_db": round(float(voices.spread[0]), 3),
        }

    def pitch_check(self):
        with self.run.stage("pitch as a check"):
            return self.across.scores(self.recordings.measure("pitch"))

    def whole_map(self):
        with self.run.stage("whole map"):
            return self._all_three(self.harmonic)

    def borrowed(self):
        twins = self.recordings.borrowed_measure(HARMONIC)
        with self.run.stage("borrowed calls") as stage:
            out = {}
            for n, twin in enumerate(twins):
                out[f"set {n + 1}"] = self._all_three(twin)
                stage.update(n + 1, len(twins))
        return out

    def close(self):
        keep = self.recordings.close()
        with self.run.stage("close recordings"):
            return {
                "recordings": int(keep.sum()),
                "people": len(np.unique(self.recordings.person[keep])),
            } | self._all_three(self.harmonic, keep)

    def apart_from_pitch(self):
        left = Unexplained(self.recordings)
        with self.run.stage("pitch removed"):
            harmonic, pitch = left.of(HARMONIC, SHAPE), left.of("pitch", [HARMONIC])
            together = TwoMeasures(self.recordings, "pitch", HARMONIC)
            return {
                "harmonics_without_pitch_and_shape": {
                    "share_of_variance_explained": left.share_explained(HARMONIC, SHAPE),
                }
                | self._all_three(harmonic),
                "pitch_without_harmonics": {
                    "share_of_variance_explained": left.share_explained("pitch", [HARMONIC]),
                    "across_archives": self.across.scores(pitch),
                    "places": {name: self.places.one(name, pitch) for name in PITCH_PLACES},
                    "places_as_published": {
                        name: self.places.one(name, self.recordings.measure("pitch")) for name in PITCH_PLACES
                    },
                },
                "pitch_and_harmonics_together": {
                    "across_people_inside_one_hexagon": together.inside_hexagons(),
                    "between_the_two_maps": together.between_maps(),
                },
            }, harmonic

    def xeno_canto(self):
        with self.run.stage("Xeno-canto"):
            outside = XenoCanto(self.recordings)
            return {name: outside.report(name) for name in (HARMONIC, "pitch")}

    def controls(self):
        with self.run.stage("dealt and planted maps") as stage:
            controls, done = Controls(), [0]

            def tick():
                done[0] += 1
                stage.update(done[0], controls.jobs)

            controls.tick = tick
            return controls.run()

    def chart(self, without_pitch):
        r, grid = self.recordings, HexGrid()
        layers = {
            "harmonic_db": r.voices_of(self.harmonic),
            "close_db": r.voices_of(self.harmonic, r.close()),
            "without_pitch_db": r.voices_of(without_pitch),
        }
        full = layers["harmonic_db"]
        cells, place = np.unique(full.cell, axis=0, return_inverse=True)
        centres = np.array([grid.centre(tuple(c)) for c in cells])
        people = np.array([len(set(full.person[place == i])) for i in range(len(cells))])
        drawn = {name: self._drawn(voices, centres) for name, voices in layers.items()}
        return {
            "reach_km": REACH_KM,
            "hexagons": [
                {"q": int(q), "r": int(s), "x": round(float(x)), "y": round(float(-y)), "people": int(n)}
                | {name: round(float(values[i]), 3) for name, values in drawn.items()}
                for i, ((q, s), (x, y), n) in enumerate(zip(cells, centres, people))
                if n >= 3
            ],
        }

    @staticmethod
    def _drawn(voices, centres):
        smooth = Smooth(voices)
        return smooth.predict(centres, REACH_KM)[:, 0] - smooth.base[0]


class Verdict:
    """The plan's bars, read off the results."""

    def __init__(self, results):
        self.results = results

    @staticmethod
    def _passes(across):
        return all(found["skill"][1] > 0 for found in across.values())

    def _borrowed_quiet(self):
        real = self.results["whole_map"]["across_archives"]
        for found in self.results["borrowed_calls"].values():
            for direction, score in found["across_archives"].items():
                skill, low, _ = score["skill"]
                if low > 0 and skill >= THIRD * real[direction]["skill"][0]:
                    return False
        return True

    def _place(self, name):
        real = self.results["whole_map"]["places"][name]
        lower = (real["both"]["gap"] or 0) < 0
        borrowed = [found["places"][name]["both"] for found in self.results["borrowed_calls"].values()]
        quiet = all(b["gap"] is None or (b["high"] >= 0 if lower else b["low"] <= 0) for b in borrowed)
        holds = same_sign_in_both(real) and quiet
        near = self.results["close_recordings"]["places"][name]["both"]
        same_side = near["gap"] is not None and (near["gap"] < 0) == lower
        return {"holds": bool(holds), "robust": bool(holds and excludes_zero(near) and same_side)}

    def report(self):
        results = self.results
        parts = {
            "map_passes_across_archives": self._passes(results["whole_map"]["across_archives"]),
            "borrowed_calls_give_no_such_skill": self._borrowed_quiet(),
            "close_recordings_keep_the_map": results["close_recordings"]["left_out_tiles"][1] > 0,
        }
        apart = results["apart_from_pitch"]["harmonics_without_pitch_and_shape"]["across_archives"]
        return parts | {
            "raspiness_is_regional": all(parts.values()),
            "a_second_thing": self._passes(apart),
            "places": {name: self._place(name) for name in results["whole_map"]["places"]},
        }


def main():
    study, results = Study(Run("0345 regional raspiness", STAGES)), {}

    def save():
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")

    results["counts"] = study.counts()
    results["check_pitch_across_archives"] = study.pitch_check()
    print(json.dumps(results, indent=1), flush=True)
    for name, step in (
        ("whole_map", study.whole_map),
        ("borrowed_calls", study.borrowed),
        ("close_recordings", study.close),
    ):
        results[name] = step()
        save()
    results["apart_from_pitch"], without_pitch = study.apart_from_pitch()
    results["xeno_canto"] = study.xeno_canto()
    save()
    results["controls"] = study.controls()
    results["verdict"] = Verdict(results).report()
    save()
    (HERE / "map.json").write_text(json.dumps(study.chart(without_pitch), indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
