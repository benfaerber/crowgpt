"""Audit of 0344: are the six pieces' contrasts an echo of the cut that drew them?

The experiment cut the map from both archives pooled and then asked, in each
archive, whether each piece differs from its neighbours. The cut is made to find
pieces that differ, and both archives fed it. Three checks, all with the
experiment's own classes:

1. Pieces drawn from one archive, tested on the other archive's own people.
2. Pieces drawn without a tenth of the people, tested on that tenth, all ten
   tenths gathered and read per archive.
3. Maps with no geography (each person's average pitch dealt to another person of
   the same archive), cut into six pieces and put through the experiment's test:
   how many pieces pass "same sign in both archives, both intervals clear of zero"?
"""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pitchmap import ARCHIVES, ROOT, PitchRecordings, SmoothCut, states_by_people  # noqa: E402  isort: skip

import contrasts  # noqa: E402
from contrasts import Contrast, Neighbours, same_sign_in_both  # noqa: E402
from cuts import HexGraph  # noqa: E402
from scipy.optimize import linear_sum_assignment  # noqa: E402

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

PIECES = 6
FOLDS = 10
DEALT_MAPS = 200
DEALT_DRAWS = 1000
WORKERS = 8
NAMES = [
    "Pacific Northwest coast", "The West", "The broad East",
    "Appalachia and the mid-Atlantic", "Quebec to Nova Scotia", "Florida",
]


def named(piece):
    return NAMES[piece] if piece >= 0 else "a piece with no counterpart"


def touching(cut, labels, bridges=True):
    """Which pieces touch: through any edge of the cut's graph, or only through hexagons within two steps."""
    dq = cut.cells[:, None, 0] - cut.cells[None, :, 0]
    dr = cut.cells[:, None, 1] - cut.cells[None, :, 1]
    steps = (np.abs(dq) + np.abs(dr) + np.abs(dq + dr)) // 2
    found = defaultdict(set)
    for a, b in HexGraph(cut.cells, cut.centres).edges:
        if labels[a] != labels[b] and (bridges or steps[a, b] <= HexGraph.REACH):
            found[int(labels[a])].add(int(labels[b]))
            found[int(labels[b])].add(int(labels[a]))
    return found


def matched(reference, reference_labels, other, other_labels):
    """Each of another cut's pieces renamed to the reference piece it shares most people's hexagons with, or -1 for none."""
    index = {tuple(c): i for i, c in enumerate(reference.cells)}
    overlap = np.zeros((PIECES, PIECES))
    for j, cell in enumerate(other.cells):
        if tuple(cell) in index:
            i = index[tuple(cell)]
            overlap[other_labels[j], reference_labels[i]] += reference.people[i]
    rows, columns = linear_sum_assignment(-overlap)
    rename = np.full(PIECES, -1)
    rename[rows] = np.where(overlap[rows, columns] > 0, columns, -1)
    return rename[other_labels]


def kept_share(reference, reference_labels, other, renamed):
    """Of each reference piece's people, the share whose hexagon the other cut files under the same piece."""
    index = {tuple(c): j for j, c in enumerate(other.cells)}
    same, total = np.zeros(PIECES), np.zeros(PIECES)
    for i, cell in enumerate(reference.cells):
        total[reference_labels[i]] += reference.people[i]
        if tuple(cell) in index and renamed[index[tuple(cell)]] == reference_labels[i]:
            same[reference_labels[i]] += reference.people[i]
    return [round(float(v), 2) for v in same / total]


class Pooled:
    """The six pieces as the experiment drew them."""

    def __init__(self, recordings):
        self.recordings = recordings
        self.cut = SmoothCut(recordings.voices())
        self.labels = self.cut.labels(PIECES)
        self.touches = touching(self.cut, self.labels)
        self.adjacent = touching(self.cut, self.labels, bridges=False)


class AcrossArchives:
    """Pieces drawn from one archive and tested on people found only in the other."""

    def __init__(self, pooled):
        self.pooled, self.r = pooled, pooled.recordings

    def report(self):
        return {f"drawn from {fit}, tested on {held}": self._one(fit, held) for fit, held in (ARCHIVES, ARCHIVES[::-1])}

    def _one(self, fit, held):
        r = self.r
        cut = SmoothCut(r.voices(keep=r.archive == fit))
        labels = matched(self.pooled.cut, self.pooled.labels, cut, cut.labels(PIECES))
        near = touching(cut, labels)
        out = {}
        for where, keep in (("in the archive that drew it", r.archive == fit), ("in the other archive", r.only_in(held))):
            voices = r.voices(keep=keep)
            mine = labels[cut.nearest(voices.centre)]
            for piece in range(PIECES):
                here, there = mine == piece, np.isin(mine, sorted(near[piece]))
                row = out.setdefault(NAMES[piece], {"touches": [named(g) for g in sorted(near[piece])]})
                row[where] = Contrast(voices.person, voices.values[:, 0], here, there).report()
        cells, back = np.unique(r.all.cell[r.archive == fit], axis=0, return_inverse=True)
        from hexvoices import HexGrid

        grid = HexGrid()
        home = labels[cut.nearest(np.array([grid.centre(tuple(c)) for c in cells]))][back]
        state, person = r.all.state[r.archive == fit], r.all.person[r.archive == fit]
        for piece in range(PIECES):
            out[NAMES[piece]]["states_by_people"] = states_by_people(state[home == piece], person[home == piece], 5)
        return out


class LeftOutPeople:
    """Every person's voices filed by a map that was cut without that person."""

    def __init__(self, pooled):
        self.pooled, self.r = pooled, pooled.recordings

    @staticmethod
    def fold_of(person):
        return int(hashlib.sha256(f"0344 audit|{person}".encode()).hexdigest()[:8], 16) % FOLDS

    def report(self, bridges=True):
        r = self.r
        fold = np.array([self.fold_of(p) for p in r.all.person])
        gathered = {a: [] for a in ARCHIVES + ("both",)}
        self.kept = []
        for f in range(FOLDS):
            cut = SmoothCut(r.voices(keep=fold != f))
            labels = matched(self.pooled.cut, self.pooled.labels, cut, cut.labels(PIECES))
            self.kept.append(kept_share(self.pooled.cut, self.pooled.labels, cut, labels))
            for archive in gathered:
                keep = (fold == f) if archive == "both" else (fold == f) & (r.archive == archive)
                voices = r.voices(keep=keep)
                gathered[archive].append((voices.person, voices.values[:, 0], labels[cut.nearest(voices.centre)]))
        near = self.pooled.touches if bridges else self.pooled.adjacent
        out = {}
        for piece in range(PIECES):
            row = {"touches": [NAMES[g] for g in sorted(near[piece])]}
            for archive, parts in gathered.items():
                person, values, mine = (np.concatenate([p[i] for p in parts]) for i in range(3))
                here, there = mine == piece, np.isin(mine, sorted(near[piece]))
                row[archive] = Contrast(person, values, here, there).report()
            row["same_sign_in_both_archives"] = same_sign_in_both(row)
            out[NAMES[piece]] = row
        return out


class NoGeography:
    """Maps on which each person's average pitch has been dealt to someone else of the same archive."""

    recordings = pitch = None

    @classmethod
    def load(cls):
        cls.recordings = PitchRecordings()
        cls.pitch = cls.recordings.pitch.copy()
        contrasts.DRAWS = DEALT_DRAWS

    @classmethod
    def dealt(cls, seed):
        r, rng = cls.recordings, np.random.default_rng([344, 99, seed])
        people, who = np.unique(r.all.person, return_inverse=True)
        mean = np.bincount(who, cls.pitch[:, 0]) / np.bincount(who)
        in_a = np.bincount(who, r.archive == "A") > 0
        in_b = np.bincount(who, r.archive == "B") > 0
        swapped = mean.copy()
        for kind in {(a, b) for a, b in zip(in_a, in_b)}:
            deck = np.flatnonzero((in_a == kind[0]) & (in_b == kind[1]))
            swapped[deck] = mean[rng.permutation(deck)]
        r.pitch = cls.pitch - mean[who, None] + swapped[who, None]
        cut = SmoothCut(r.voices())
        labels = cut.labels(PIECES)
        found = Neighbours(r, cut, labels).report()
        return [cls.strength(row) for row in found.values()]

    @staticmethod
    def strength(row):
        """How far each archive's gap stands clear of zero: the gap over half its interval, the weaker archive's."""
        if any(row[a]["gap_semitones"] is None for a in ARCHIVES):
            return {"passes": False, "clear_by": 0.0, "gap": row["both"]["gap_semitones"], "people": row["both"]["people"][0]}
        ratios = [row[a]["gap_semitones"] / ((row[a]["high"] - row[a]["low"]) / 2) for a in ARCHIVES]
        agree = ratios[0] * ratios[1] > 0
        return {
            "passes": bool(row["same_sign_in_both_archives"]),
            "clear_by": round(float(min(abs(v) for v in ratios)) if agree else 0.0, 3),
            "gap": row["both"]["gap_semitones"],
            "people": row["both"]["people"][0],
        }


def main():
    run = Run("0344 audit, pieces tested off the cut", ["across archives", "left-out people", "no geography"])
    pooled = Pooled(PitchRecordings())
    out = {
        "pieces_touching_only_through_an_added_edge": sorted(
            f"{NAMES[a]} / {NAMES[b]}"
            for a in pooled.touches
            for b in pooled.touches[a] - pooled.adjacent[a]
            if a < b
        )
    }
    with run.stage("across archives"):
        out["pieces drawn from one archive"] = AcrossArchives(pooled).report()
    with run.stage("left-out people"):
        left = LeftOutPeople(pooled)
        out["pieces drawn without the people tested"] = left.report()
        out["share of each pooled piece kept, fold by fold"] = {
            NAMES[g]: [fold[g] for fold in left.kept] for g in range(PIECES)
        }
        out["the same, neighbours within two hexagons only"] = left.report(bridges=False)
    with run.stage("no geography") as stage, Pool(WORKERS, initializer=NoGeography.load) as pool:
        dealt = []
        for found in pool.imap_unordered(NoGeography.dealt, range(DEALT_MAPS)):
            dealt.append(found)
            stage.update(len(dealt), DEALT_MAPS)
    real = {
        NAMES[int(g)]: NoGeography.strength(row)
        for g, row in Neighbours(pooled.recordings, pooled.cut, pooled.labels).report().items()
    }
    weakest = min(row["clear_by"] for row in real.values())
    passing = Counter(sum(piece["passes"] for piece in pieces) for pieces in dealt)
    every = [piece for pieces in dealt for piece in pieces]
    passed = [piece for piece in every if piece["passes"]]
    out["the real pieces, by the experiment's test"] = real
    out["no geography"] = {
        "maps": len(dealt),
        "pieces_passing_per_map": {str(k): passing[k] for k in sorted(passing)},
        "pieces": len(every),
        "pieces_passing": len(passed),
        "passing_pieces_people_median": float(np.median([p["people"] for p in passed])),
        "passing_pieces_gap_median": round(float(np.median([abs(p["gap"]) for p in passed])), 2),
        "passing_pieces_gap_largest": round(float(max(abs(p["gap"]) for p in passed)), 2),
        "weakest_real_piece_clear_by": weakest,
        "pieces_clear_by_as_much_as_the_weakest_real_piece": int(sum(p["clear_by"] >= weakest for p in every)),
        "maps_with_such_a_piece": int(sum(any(p["clear_by"] >= weakest for p in pieces) for pieces in dealt)),
        "maps_with_a_piece_clear_by_2": int(sum(any(p["clear_by"] >= 2 for p in pieces) for pieces in dealt)),
        "largest_clear_by": round(float(max(p["clear_by"] for p in every)), 2),
    }
    (HERE / "crossfit.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
