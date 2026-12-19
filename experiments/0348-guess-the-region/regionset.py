"""0331's recordings as a guessing problem: what was measured, and the place each came from."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "0345-regional-raspiness"))

from callmap import ARCHIVES, NAMES, CallRecordings  # noqa: E402,F401  isort: skip

from hexvoices import EAST, PITCH, WEST, region  # noqa: E402
from measure import MEASURED, stored  # noqa: E402
from outside import Outsiders  # noqa: E402
from places import WholeMap  # noqa: E402

SIDES = ("West", "East")
THREE = ("West", "East", "Pacific Northwest")


class Task:
    """One thing to guess: a class for every row that has one, and -1 for the rest."""

    def __init__(self, name, classes, label):
        self.name, self.classes, self.label = name, list(classes), np.asarray(label)

    @classmethod
    def named(cls, name, classes, values):
        index = {c: k for k, c in enumerate(classes)}
        return cls(name, classes, [index.get(v, -1) for v in values])

    @property
    def kept(self):
        return self.label >= 0

    @property
    def chance(self):
        return 1 / len(self.classes)

    def dealt(self, person, rng):
        """The same labels handed to recordists at random, a recordist's rows keeping one label."""
        people = np.unique(person[self.kept])
        mine = {p: Counter(self.label[self.kept & (person == p)]).most_common(1)[0][0] for p in people}
        shuffled = dict(zip(people, rng.permutation([mine[p] for p in people])))
        return Task(f"{self.name}, labels dealt", self.classes, [shuffled.get(p, -1) if k else -1 for p, k in zip(person, self.kept)])


class Clips:
    """Every recording: its measures three ways, its conditions, its twins and where it was made."""

    def __init__(self):
        found, table = CallRecordings(), WholeMap()
        self.table = table
        if not (np.array([r.id for r in table.rows]) == found.all.ids).all():
            raise ValueError("0326's table no longer lines up with 0331's cached recordings")
        self.person, self.state, self.archive = found.person, found.state, found.archive
        self.measures, self.raw = found.all.calls, found.all.raw
        self.conditions = table.conditions
        self.side, self.piece = found.side, found.piece
        self.fresh = {archive: found.only_in(archive) for archive in ARCHIVES}
        self.twins = found.all.borrowed
        self.donor = self._donors(table)
        self.calls, self.call_of = self._calls(table)

    def _donors(self, table):
        """The row each twin's calls were borrowed from, or -1 when that recording is not in the table."""
        row = {r.id: i for i, r in enumerate(table.rows)}
        return np.array(
            [
                [row.get(item["twins"][n]["donor"], -1) if len(item["twins"]) > n else -1 for item in table.items]
                for n in range(len(self.twins))
            ]
        )

    def _calls(self, table):
        """Single calls, each shifted by what conditions took off its recording's median."""
        shift = np.where(np.isfinite(self.measures - self.raw), self.measures - self.raw, 0.0)
        calls = [np.asarray(item["measures"], float) + shift[i] for i, item in enumerate(table.items)]
        return np.vstack(calls), np.repeat(np.arange(len(calls)), [len(c) for c in calls])

    def tasks(self):
        return [
            Task.named("west_or_east", SIDES, self.side),
            Task.named("three_sides", THREE, self.side),
            Task("six_pieces", self.piece_names(), self.piece),
        ]

    def piece_names(self):
        """Each of 0344's six pieces by the states most of its recordists are in."""
        names = []
        for piece in range(int(self.piece.max()) + 1):
            mine = self.piece == piece
            tally = Counter(s for s, _ in {(s, p) for s, p in zip(self.state[mine], self.person[mine]) if s})
            names.append(", ".join(s for s, _ in tally.most_common(3)))
        return names

    def counts(self):
        return {
            "recordings": len(self.person),
            "recordists": len(set(self.person)),
            "single_calls": len(self.calls),
            "by_side": {s: [int((self.side == s).sum()), len(set(self.person[self.side == s]))] for s in THREE},
            "by_archive": {a: int((self.archive == a).sum()) for a in ARCHIVES},
        }


class XenoClips:
    """Recordings by people only Xeno-canto knows, as measured, with the side each was made on."""

    def __init__(self):
        outsiders, done = Outsiders(), stored(MEASURED)
        self.rows, self.person = outsiders.rows, outsiders.person
        self.raw = np.array([np.nanmedian(done[r.id]["measures"], 0) for r in outsiders.rows])
        name = [region(a, b) for a, b in zip(outsiders.lat, outsiders.lng)]
        self.side = np.array(["West" if n in WEST else "East" if n in EAST else n for n in name])
        self.pitch = PITCH
