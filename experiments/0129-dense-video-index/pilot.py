"""Which detector counts crows the way the blind coders did, on the
development half only. Also where the count settings come from.

    data/venvs/video-index/bin/python experiments/0129-dense-video-index/pilot.py
"""

from __future__ import annotations

import itertools
import json

import numpy as np
from sklearn.metrics import roc_auc_score

from corpus import OUT_DIR, Corpus
from labels import PriorLabels
from tracks import BirdsInView, ClipIndex, Tracker

SOURCES = ("0126", "0127", "0128")
SCORES = (0.3, 0.4, 0.5, 0.6)
LENGTHS = (3, 5, 10)
QUANTILES = (0.5, 0.75, 0.9, 1.0)
CUTS = ((0.5, 1.5), (0.5, 2.0), (1.0, 2.0))


class CountPilot:
    def __init__(self, folder: str):
        self.folder = folder
        labels = PriorLabels(Corpus.load())
        self.sightings = [s for source in SOURCES for s in labels.of(source, held_out=False) if s.crow_count]
        self.indexes = {s.clip.key: ClipIndex.of(s.clip.key, folder) for s in self.sightings}
        self.sightings = [s for s in self.sightings if self.indexes[s.clip.key] and self.indexes[s.clip.key].readable]

    def sweep(self) -> list[dict]:
        rows = []
        for score, length in itertools.product(SCORES, LENGTHS):
            tracker = Tracker(score, length)
            views = {key: BirdsInView(index, tracker.tracks(index)) for key, index in self.indexes.items() if index}
            for quantile in QUANTILES:
                counts = np.array([views[s.clip.key].count(*s.window, quantile) for s in self.sightings])
                truth = np.array([s.crow_count for s in self.sightings])
                for one, several in CUTS:
                    called = np.where(counts < one, "0", np.where(counts < several, "1", "2+"))
                    rows.append({"min_score": score, "min_length": length, "quantile": quantile,
                                 "one_bird": one, "several_birds": several,
                                 "accuracy": float((called == truth).mean()),
                                 "none_auc": float(roc_auc_score(truth != "0", counts))})
        return sorted(rows, key=lambda row: -row["accuracy"])


if __name__ == "__main__":
    report = {}
    for folder in ("pilot-rtdetr", "pilot-omdet"):
        pilot = CountPilot(folder)
        best = pilot.sweep()[0]
        report[folder] = {"sightings": len(pilot.sightings), "best": best}
        print(folder, len(pilot.sightings), json.dumps(best))
    (OUT_DIR / "pilot.json").write_text(json.dumps(report, indent=1) + "\n")
