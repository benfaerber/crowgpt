"""Audit of 0344: what "conditions removed" takes out of a place's contrast, and whether it could make or hide one.

Needs conditions.py to have run. Four questions, each per archive:

1. Which conditions move a place's gap, and by how much? (what the fitted model
   predicts for the place against the rest of the East, block by block)
2. Does the gap change when the model is fitted without the place?
3. Does it change when the place is in the model beside the conditions?
4. What does the place's own background do to a stranger's call, measured against
   that same call in the stranger's own recording?
"""

import json
import pickle
from pathlib import Path

import numpy as np
from recompute import CACHE, PLACES, Cached, PeopleGap
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
KEPT = CACHE / "0344-pitch-regions" / "audit" / "conditions.pkl"
RIDGE = 300.0
FOLDS = 10
BLOCKS = {
    "background spectrum": lambda n: n.startswith("bed band"),
    "noise floor and loudness": lambda n: n.startswith(("noise floor", "loudness over noise")),
    "season": lambda n: n.startswith("season"),
    "hour": lambda n: n.startswith("hour"),
    "file format": lambda n: n.startswith("format"),
}


class Removal:
    """0326's removal written out again: within one archive, ten folds of people, ridge on standardised conditions."""

    def __init__(self, recordings, kept):
        self.r, self.x, self.columns = recordings, kept["conditions"], kept["columns"]
        self.blocks = {
            name: np.array([belongs(c) for c in self.columns]) for name, belongs in BLOCKS.items()
        }
        assert np.all(sum(self.blocks.values()) == 1)

    def _scaled(self, mine):
        return (self.x[mine] - self.x[mine].mean(0)) / (self.x[mine].std(0) + 1e-9)

    def as_published(self):
        """The residual, and what each block of conditions contributed to the fitted value."""
        r = self.r
        residual = np.full(len(r.raw), np.nan)
        parts = {name: np.zeros(len(r.raw)) for name in self.blocks}
        for archive in "AB":
            mine = np.flatnonzero(r.archive == archive)
            z, y = self._scaled(mine), r.raw[mine]
            for train, test in GroupKFold(FOLDS).split(z, y, r.person[mine]):
                model = Ridge(alpha=RIDGE).fit(z[train], y[train])
                residual[mine[test]] = y[test] - model.predict(z[test])
                for name, block in self.blocks.items():
                    parts[name][mine[test]] = z[test][:, block] @ model.coef_[block]
        return residual, parts

    def fitted_elsewhere(self, here):
        """The residual when no recording of the place, and nobody who recorded there, is in the fitting."""
        r = self.r
        residual = np.full(len(r.raw), np.nan)
        locals_ = np.isin(r.person, sorted(set(r.person[here])))
        for archive in "AB":
            mine = np.flatnonzero(r.archive == archive)
            z, y = self._scaled(mine), r.raw[mine]
            away, near = ~locals_[mine], locals_[mine]
            residual[mine[near]] = y[near] - Ridge(alpha=RIDGE).fit(z[away], y[away]).predict(z[near])
            rows = np.flatnonzero(away)
            for train, test in GroupKFold(FOLDS).split(z[rows], y[rows], r.person[mine[rows]]):
                model = Ridge(alpha=RIDGE).fit(z[rows[train]], y[rows[train]])
                residual[mine[rows[test]]] = y[rows[test]] - model.predict(z[rows[test]])
        return residual

    def with_the_place(self, here, there):
        """The place's coefficient when it sits in one model with the conditions, people drawn again."""
        r, out = self.r, {}
        for archive in "AB":
            mine = np.flatnonzero((r.archive == archive) & (here | there))
            z, y, place = self._scaled(mine), r.raw[mine], here[mine].astype(float)
            people, who = np.unique(r.person[mine], return_inverse=True)
            weight = 1 / np.bincount(who)[who]
            design = np.column_stack([place, z, np.ones(len(mine))])
            rng = np.random.default_rng(20261217)
            rows_of = [np.flatnonzero(who == p) for p in range(len(people))]
            draws = []
            for _ in range(400):
                rows = np.concatenate([rows_of[p] for p in rng.integers(0, len(people), len(people))])
                draws.append(self._place_coefficient(design[rows], y[rows], weight[rows]))
            low, high = np.percentile(draws, [2.5, 97.5])
            out[archive] = {
                "gap": round(self._place_coefficient(design, y, weight), 3),
                "low": round(float(low), 3),
                "high": round(float(high), 3),
            }
        return out

    @staticmethod
    def _place_coefficient(design, y, weight):
        root = np.sqrt(weight)
        penalty = np.sqrt(RIDGE * weight.sum() / len(weight)) * np.eye(design.shape[1])
        penalty[0, 0] = penalty[-1, -1] = 0
        solved = np.linalg.lstsq(
            np.vstack([design * root[:, None], penalty]), np.r_[y * root, np.zeros(design.shape[1])], rcond=None
        )
        return float(solved[0][0])


class Audit:
    def __init__(self):
        self.r = Cached()
        self.kept = pickle.loads(KEPT.read_bytes())
        self.removal = Removal(self.r, self.kept)
        self.residual, self.parts = self.removal.as_published()

    def _gaps(self, values, here, there):
        r, out = self.r, {}
        for archive in ("A", "B", "both"):
            mask = np.ones(len(r.person), bool) if archive == "both" else r.archive == archive
            out[archive] = PeopleGap(r.person[mask], values[mask], here[mask], there[mask]).report()
        return out

    def place(self, states):
        r = self.r
        here = r.east & np.isin(r.state, sorted(states))
        there = r.east & ~here
        out = {
            "as measured": self._gaps(r.raw, here, there),
            "conditions removed, cached": self._gaps(r.pitch, here, there),
            "conditions removed, fitted without the place": self._gaps(
                self.removal.fitted_elsewhere(here), here, there
            ),
            "place and conditions in one model": self.removal.with_the_place(here, there),
            "what the model predicts, by block": {
                name: self._gaps(part, here, there) for name, part in self.parts.items()
            },
        }
        for n, twin in enumerate(self.kept["twins"]):
            out[f"borrowed call in this background minus in its own, set {n + 1}"] = self._gaps(
                twin["heard"] - twin["own"], here, there
            )
            out[f"borrowed call in its own recording, set {n + 1}"] = self._gaps(twin["own"], here, there)
        return out

    def report(self):
        return {
            "removal_rebuilt_matches_cache": bool(np.allclose(self.residual, self.r.pitch, atol=1e-9)),
            "largest_difference_from_cache": float(np.abs(self.residual - self.r.pitch).max()),
            "places": {name: self.place(states) for name, states in PLACES.items()},
        }


def show(rows, indent="   "):
    for kind, found in rows.items():
        if "gap" in next(iter(found.values())):
            line = "  ".join(
                f"{a} {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f})" for a, v in found.items()
            )
            print(f"{indent}{kind:62s} {line}")
        else:
            print(f"{indent}{kind}")
            show(found, indent + "   ")


def main():
    found = Audit().report()
    (HERE / "removed.json").write_text(json.dumps(found, indent=1) + "\n")
    print("rebuilt removal equals the cache:", found["removal_rebuilt_matches_cache"], found["largest_difference_from_cache"])
    for name, rows in found["places"].items():
        print(name)
        show(rows)


if __name__ == "__main__":
    main()
