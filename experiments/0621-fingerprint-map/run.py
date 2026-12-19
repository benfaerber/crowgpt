"""Does a map drawn from BirdNET's fingerprint repeat better than the pitch map, inside a side, among neighbours, and for the calls?"""

import json
import sys

import numpy as np
from mapvoices import HERE, ROOT, THREE, Atlas  # isort: skip

from redraw import FEWEST, KEPT, SEED, Frame, Halves, Redraw

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

STAGES = ["recordings", "views", "redrawing", "dealt", "the map"]
DEALS = 60
BASE, PRINT, INSIDE = "pitch", "fingerprint", "within_a_side"
KINDS = ("agreement", "neighbours", "background_added", "twins_at_donor")


class Study:
    def __init__(self, run):
        self.run = run
        with run.stage("recordings"):
            self.atlas = Atlas()
        with run.stage("views"):
            self.views = self.atlas.views()
        sheet = self.atlas.sheet
        self.halves = Halves(len(self.atlas.people))
        self.frames = [
            Frame("continent", sheet),
            Frame(INSIDE, sheet, by_side=True),
            Frame("east_alone", sheet, only=THREE.index("East")),
            Frame("west_alone", sheet, only=THREE.index("West")),
        ]

    def counts(self):
        sheet = self.atlas.sheet
        voices = np.bincount(sheet.cell, minlength=len(sheet.cells))
        return {
            "recordings": len(self.atlas.voice),
            "recordists": len(self.atlas.people),
            "voices": len(sheet.cell),
            "hexagons": len(sheet.cells),
            "hexagons_with_8_voices_by_side": {s: int(((voices >= 2 * FEWEST) & (sheet.side == k)).sum()) for k, s in enumerate(THREE)},
        }

    def redrawn(self, stage):
        out, done = {}, 0
        redraw = Redraw(self.atlas.sheet, self.halves)
        for frame in self.frames:
            drawn = {view.name: redraw.of(frame, view.voices, view.added, view.carried) for view in self.views}
            out[frame.name] = {"hexagons_in_a_split": round(drawn[BASE].hexagons, 1)}
            for name, found in drawn.items():
                out[frame.name][name] = {kind: found.report(kind) for kind in KINDS if found.report(kind)}
                done += 1
                stage.update(done, len(self.frames) * len(self.views))
            out[frame.name]["over_pitch"] = {
                name: {kind: drawn[name].over(drawn[BASE], kind) for kind in ("agreement", "neighbours")}
                for name in drawn
                if name != BASE
            }
        return out

    def dealt(self, stage):
        """The same test with every voice handed to a hexagon at random, the agreement of the first direction."""
        rng, out = np.random.default_rng(SEED), {}
        halves = Halves(len(self.atlas.people), splits=1)
        for n, frame in enumerate(self.frames, 1):
            found = {view.name: [] for view in self.views}
            for _ in range(DEALS):
                redraw = Redraw(self.atlas.sheet.dealt(rng, frame.dealing), halves)
                halves = Halves(len(self.atlas.people), splits=1, seed=int(rng.integers(1 << 31)))
                for view in self.views:
                    found[view.name].append(redraw.of(frame, view.voices).value("agreement")[0])
            out[frame.name] = {
                name: [round(float(v), 3) for v in (np.nanmean(r), *np.nanpercentile(r, [2.5, 97.5]))] for name, r in found.items()
            }
            stage.update(n, len(self.frames))
        return out

    def chart(self):
        """Every hexagon with eight or more voices: pitch, the fingerprint's own directions, and how western it sounds."""
        sheet, views = self.atlas.sheet, {view.name: view for view in self.views}
        everyone = np.ones(len(sheet.cell), bool)
        heard, count = sheet.means(views[PRINT].voices, everyone)
        shown = count >= 2 * FEWEST
        frame = self.frames[0]
        axes = np.linalg.svd(frame.centred(heard, shown)[shown], full_matrices=False)[2][:KEPT]
        layers = {"pitch": sheet.means(views[BASE].voices, everyone)[0][:, 0]}
        layers |= {f"fingerprint_{k + 1}": frame.centred(heard, shown) @ axis for k, axis in enumerate(axes)}
        inside = self.frames[1]
        residual = inside.centred(heard, shown)
        within = np.linalg.svd(residual[shown], full_matrices=False)[2][:KEPT]
        layers |= {f"fingerprint_within_side_{k + 1}": residual @ axis for k, axis in enumerate(within)}
        for name, chance in self.atlas.sounds_western().items():
            values, having = sheet.means(chance[:, None], everyone)
            layers[f"sounds_western_{name}"] = np.where(having >= FEWEST, values[:, 0], np.nan)
        return {
            "layers": list(layers),
            "hexagons": [
                {"q": int(q), "r": int(r), "side": THREE[sheet.side[i]], "voices": int(count[i])}
                | {name: round(float(values[i]), 4) if np.isfinite(values[i]) else None for name, values in layers.items()}
                for i, (q, r) in enumerate(sheet.cells)
                if shown[i]
            ],
        }


class Verdict:
    """The bar of PLAN.md read off the results."""

    def __init__(self, results):
        self.inside = results["redrawn"][INSIDE]

    def report(self):
        more = self.inside["over_pitch"][PRINT]["agreement"][1] > 0
        neighbours = self.inside[PRINT]["neighbours"][0][1] > 0
        _, low, high = self.inside[PRINT]["background_added"][0]
        clean = low <= 0 <= high
        return {
            "repeats_better_than_pitch_inside_a_side": bool(more),
            "neighbours_agree_inside_a_side": bool(neighbours),
            "the_background_does_not_redraw_it": bool(clean),
            "the_fingerprint_draws_a_better_map": bool(more and neighbours and clean),
        }


def main():
    study, results = Study(Run("0621 fingerprint map", STAGES)), {}
    if "--map" in sys.argv:
        with study.run.stage("the map"):
            (HERE / "map.json").write_text(json.dumps(study.chart(), indent=1) + "\n")
        return
    results["counts"] = study.counts()
    with study.run.stage("redrawing") as stage:
        results["redrawn"] = study.redrawn(stage)
    with study.run.stage("dealt") as stage:
        results["dealt"] = study.dealt(stage)
    results["verdict"] = Verdict(results).report()
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    with study.run.stage("the map"):
        (HERE / "map.json").write_text(json.dumps(study.chart(), indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
