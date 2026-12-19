"""Attack 6: is the fingerprint hearing another species in the cut-out, or a misfiled one, and not an American Crow's voice?

BirdNET's species scores are one straight-line layer on top of the stored fingerprint, so they can be read off
without running the network again. Run with CUDA_VISIBLE_DEVICES="" so nothing goes near the GPU.
"""

import contextlib
import json
import os

import numpy as np
from audit0349_common import HERE, Rows
from audit0349_score import EAST, WEST, Judge, Reader, Splits, labels

WEIGHTS, BIAS = "model/CLASS_DENSE_LAYER/MatMul", "model/CLASS_DENSE_LAYER/BiasAdd/ReadVariableOp/resource"
CORVIDS = (
    "American Crow", "Fish Crow", "Common Raven", "Chihuahuan Raven", "Blue Jay", "Steller's Jay",
    "California Scrub-Jay", "Woodhouse's Scrub-Jay", "Black-billed Magpie", "Yellow-billed Magpie",
    "Pinyon Jay", "Clark's Nutcracker", "Canada Jay", "Tamaulipas Crow", "Northwestern Crow",
)


class Head:
    """BirdNET's last layer, taken out of the model file."""

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
            model = Analyzer()
        named = {d["name"]: d["index"] for d in model.interpreter.get_tensor_details()}
        self.weights = model.interpreter.get_tensor(named[WEIGHTS]).astype("f8")
        self.bias = model.interpreter.get_tensor(named[BIAS]).astype("f8")
        self.names = [label.split("_", 1)[1] for label in model.labels]
        self.crows = np.array([label.startswith("Corvus ") for label in model.labels])

    def scores(self, heard):
        return heard @ self.weights.T + self.bias

    def column(self, name):
        return self.names.index(name)


def chance(score):
    return 1 / (1 + np.exp(-np.clip(score, -15, 15)))


class Species:
    def __init__(self):
        self.r = r = Rows()
        self.y = labels(r.side)
        self.kept = self.y >= 0
        self.head = Head()
        self.scores = self.head.scores(r.heard)
        self.crow = self.head.column("American Crow")

    def head_is_right(self):
        """Where one call was heard, the stored crow score must be this layer's reading of the stored fingerprint."""
        one = np.isfinite(self.r.span_frames).sum(1) == 1
        mine = chance(self.scores[one, self.crow])
        return {
            "recordings_with_one_call": int(one.sum()),
            "largest_gap_from_the_stored_crow_score": round(float(np.abs(mine - self.r.crow[one]).max()), 5),
        }

    def leanings(self, most=12):
        """The species whose scores differ most between western and eastern recordists' calls, in spreads."""
        r, rows = self.r, self.kept
        people, code = np.unique(np.char.add(np.char.add(r.person[rows], "|"), self.y[rows].astype(str)), return_inverse=True)
        mean = np.stack([np.bincount(code, column, len(people)) for column in self.scores[rows].T], 1) / np.bincount(code)[:, None]
        side = np.array([int(p.split("|")[1]) for p in people])
        gap = (mean[side == WEST].mean(0) - mean[side == EAST].mean(0)) / (mean.std(0) + 1e-9)
        level = chance(self.scores[rows]).mean(0)
        order = np.argsort(gap)

        def row(k):
            return {"species": self.head.names[k], "west_minus_east_in_spreads": round(float(gap[k]), 2), "mean_chance": round(float(level[k]), 4)}

        return {
            "lean_west": [row(k) for k in order[::-1][:most]],
            "lean_east": [row(k) for k in order[:most]],
            "corvids": [row(self.head.column(n)) for n in CORVIDS if n in self.head.names],
        }

    def something_else(self):
        """The strongest species other than American Crow in each recording's cut-outs, and the strongest that is no crow at all."""
        rows, out = self.kept, {}
        others = self.scores.copy()
        others[:, self.crow] = -np.inf
        outside = self.scores.copy()
        outside[:, self.head.crows] = -np.inf
        self.loudest, self.outside = chance(others.max(1)), chance(outside.max(1))
        for label, strongest, which in (
            ("any_other_species", self.loudest, others.argmax(1)),
            ("a_species_that_is_no_crow", self.outside, outside.argmax(1)),
        ):
            out[label] = {
                f"share_above_{cut}": {
                    name: round(float((strongest[rows & (self.y == side)] > cut).mean()), 3)
                    for side, name in ((WEST, "West"), (EAST, "East"))
                }
                for cut in (0.5, 0.1, 0.03, 0.01)
            }
            for side, name in ((WEST, "West"), (EAST, "East")):
                mine = rows & (self.y == side) & (strongest > 0.1)
                found, count = np.unique(which[mine], return_counts=True)
                out[label][f"commonest_above_0.1_{name}"] = {
                    self.head.names[k]: int(n) for k, n in sorted(zip(found, count), key=lambda item: -item[1])[:6]
                }
        return out

    def _score(self, rows, x=None, make=Reader, draws=300):
        x = self.r.heard if x is None else x
        y, person = self.y[rows], self.r.person[rows]
        west = Splits(person, y, seed=0).held_out(x[rows], y, make)
        judge = Judge(y, person, draws=draws)
        return {
            "recordings_west_east": [int((y == k).sum()) for k in (WEST, EAST)],
            "balanced": judge.balanced(west),
            "ranked": judge.ranked(west),
        }

    def only_clean_crows(self):
        """Recordings whose cut-outs BirdNET calls an American Crow and little else, scored by the ordinary held-out model.

        Slices with a few hundred western recordings are also taught and scored alone.
        """
        crow = chance(self.scores[:, self.crow])
        fish = chance(self.scores[:, self.head.column("Fish Crow")])
        y, person = self.y[self.kept], self.r.person[self.kept]
        whole = np.full(len(self.y), np.nan)
        whole[self.kept] = Splits(person, y, seed=0).held_out(self.r.heard[self.kept], y)
        out = {}
        for name, rows in (
            ("every recording", np.ones(len(self.y), bool)),
            ("crow at least 0.9", crow >= 0.9),
            ("no species that is no crow above 0.01", self.outside <= 0.01),
            ("Fish Crow under 0.03", fish < 0.03),
            ("crow at least 0.9, Fish Crow under 0.03, nothing that is no crow above 0.01", (crow >= 0.9) & (fish < 0.03) & (self.outside <= 0.01)),
            ("crow under 0.5 (the doubtful ones)", crow < 0.5),
        ):
            rows = self.kept & rows
            judge = Judge(self.y[rows], self.r.person[rows], draws=300)
            out[name] = {
                "recordings_west_east": [int((self.y[rows] == k).sum()) for k in (WEST, EAST)],
                "by_the_ordinary_model": {"balanced": judge.balanced(whole[rows]), "ranked": judge.ranked(whole[rows])},
            }
            if (self.y[rows] == WEST).sum() >= 250 and not rows.all():
                alone = self._score(rows)
                out[name]["taught_and_scored_alone"] = {"balanced": alone["balanced"], "ranked": alone["ranked"]}
        return out

    def from_species_scores(self):
        """How far a few species scores go on their own."""
        columns = [self.head.column(n) for n in CORVIDS if n in self.head.names]
        plain = lambda: Reader(directions=0)  # noqa: E731
        return {
            "american_crow_score_alone": self._score(self.kept, self.scores[:, [self.crow]], plain),
            "crow_fish_crow_and_two_ravens": self._score(
                self.kept, self.scores[:, [self.head.column(n) for n in ("American Crow", "Fish Crow", "Common Raven", "Chihuahuan Raven")]], plain
            ),
            "all_the_corvids_listed": self._score(self.kept, self.scores[:, columns], plain),
        }


if __name__ == "__main__":
    species, results = Species(), {}
    results["head"] = species.head_is_right()
    results["leanings"] = species.leanings()
    results["something_else_in_the_cut"] = species.something_else()
    results["only_clean_crows"] = species.only_clean_crows()
    results["from_species_scores"] = species.from_species_scores()
    (HERE / "species.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
