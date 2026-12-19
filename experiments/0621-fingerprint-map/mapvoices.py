"""0349's recordings as voices on 0331's hexagons, in four views, with their twins."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))

from fingerprints import ROOT, Fingerprint, Heard  # noqa: E402,F401  isort: skip

from guessing import Guesser  # noqa: E402
from hexvoices import Recordings  # noqa: E402
from redraw import SEED, Sheet  # noqa: E402
from regionset import NAMES, THREE  # noqa: E402

DIRECTIONS = 32
PITCH = NAMES.index("pitch")


class View:
    """One way of describing a voice: a row per voice, what each host's background added to its twin, and each twin laid at its donor."""

    def __init__(self, name, voices, added=None, carried=None):
        self.name, self.voices, self.added, self.carried = name, voices, added, carried


class Atlas:
    """Every recording's person, hexagon and side, folded into voices, and the views to be mapped."""

    def __init__(self):
        self.clips, at = Heard(), Recordings()
        if not (at.ids == np.array([r.id for r in self.clips.table.rows])).all():
            raise ValueError("0331's recordings no longer line up with 0326's table")
        c = self.clips
        self.people, who = np.unique(c.person, return_inverse=True)
        cells, where = np.unique(at.cell, axis=0, return_inverse=True)
        pairs, self.voice = np.unique(np.stack([who, where], 1), axis=0, return_inverse=True)
        self.sheet = Sheet(pairs[:, 0], pairs[:, 1], cells, self._sides(c.side, where, len(cells)))
        self.at = at
        self.donor_voice = np.where(c.twin_donor >= 0, self.voice[np.maximum(c.twin_donor, 0)], -1)

    @staticmethod
    def _sides(side, where, cells):
        """Each hexagon's side: the one most of its recordings are on."""
        tally = [Counter() for _ in range(cells)]
        for s, w in zip(side, where):
            tally[w][s] += 1
        return np.array([THREE.index(max(sorted(t), key=t.get)) for t in tally])

    def folded(self, rows, voice=None):
        """Rows averaged into voices; a voice with no finite row is left empty."""
        voice = self.voice if voice is None else voice
        have = (voice >= 0) & np.isfinite(rows).all(1)
        count = np.bincount(voice[have], minlength=len(self.sheet.cell))
        total = np.stack([np.bincount(voice[have], rows[have, k], len(count)) for k in range(rows.shape[1])], 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(count[:, None] > 0, total / count[:, None], np.nan)

    def _view(self, name, real, twin=None):
        scale = np.nanstd(real, 0) + 1e-12
        real = (real - np.nanmean(real, 0)) / scale
        if twin is None:
            return View(name, self.folded(real))
        donor = self.clips.twin_donor
        twin = (twin - np.nanmean(twin, 0)) / scale
        added = np.where((donor >= 0)[:, None], twin - real[np.maximum(donor, 0)], np.nan)
        return View(name, self.folded(real), self.folded(added), self.folded(twin, self.donor_voice))

    def views(self):
        c = self.clips
        middle = np.nanmedian(c.measures, 0)
        seven, twin_seven = (np.where(np.isfinite(m), m, middle) for m in (c.measures, c.twin_measured))
        twin_seven[~np.isfinite(c.twin_heard).all(1)] = np.nan
        cut = PCA(DIRECTIONS, random_state=SEED).fit(c.heard)
        gaps = PCA(DIRECTIONS, random_state=SEED).fit_transform(c.gaps)
        heard = c.table.without_conditions(cut.transform(c.heard), gaps)
        twins = np.full(heard.shape, np.nan)
        has = np.isfinite(c.twin_heard).all(1)
        twins[has] = cut.transform(c.twin_heard[has])
        return [
            self._view("pitch", seven[:, [PITCH]], twin_seven[:, [PITCH]]),
            self._view("seven_measures", seven, twin_seven),
            self._view("fingerprint", heard, c.table.without_conditions(twins, gaps)),
            self._view("quiet_gaps", gaps),
        ]

    def sounds_western(self):
        """Each voice's chance of West from a model that saw nothing of its state: 0349's fingerprint, and the seven measures."""
        c = self.clips
        task = c.tasks()[0]
        shown = {"fingerprint": (Fingerprint, c.heard), "seven_measures": (Guesser, c.measures)}
        out = {name: np.full((len(c.person), 1), np.nan) for name in shown}
        for state in sorted(set(c.state[task.kept])):
            test = task.kept & (c.state == state)
            train = task.kept & ~test & ~np.isin(c.person, c.person[test])
            for name, (kind, rows) in shown.items():
                out[name][test, 0] = kind().fit(rows[train], task.label[train]).chances(rows[test])[:, 0]
        return {name: self.folded(values)[:, 0] for name, values in out.items()}
