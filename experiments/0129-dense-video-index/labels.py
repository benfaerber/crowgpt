"""What earlier experiments already wrote down about these clips by eye.

Four experiments coded contact sheets blind, each for its own question, on
clips this corpus still holds (0104 kept five frames a clip and no video, so
it cannot be joined). Together they are a test set nobody has to label again. Each sitting
becomes a `Sighting`: one clip, the moment the sheet was centred on when it
had one, and the fields as that experiment recorded them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from corpus import DATA_DIR, HERE, Clip, Corpus

EXPERIMENTS = HERE.parent
SHEET_BEFORE_S = 4.0
SHEET_AFTER_S = 14.0


@dataclass(frozen=True)
class Sighting:
    source: str
    clip: Clip
    fields: dict
    t_call: float | None = None

    @property
    def window(self) -> tuple[float, float]:
        """The seconds of the clip the coder was shown."""
        if self.t_call is None:
            return 0.0, min(self.clip.duration_s, 300.0)
        return max(0.0, self.t_call - SHEET_BEFORE_S), min(self.clip.duration_s, self.t_call + SHEET_AFTER_S)

    @property
    def clean(self) -> bool:
        return bool(self.fields.get("clean_clip", self.fields.get("clean_wildlife", True)))

    @property
    def crow_count(self) -> str | None:
        """None, one, or several crows in view: the one scale all sittings share."""
        raw = self.fields.get("corvus_visible_at_call") or self.fields.get("corvus_count")
        if raw is None:
            return None
        return raw if raw in ("0", "1") else "2+"

    @property
    def predator(self) -> str | None:
        """owl, hawk, eagle, falcon or none, where the sitting looked for one."""
        if "predator_group" not in self.fields or self.fields["predator_state"] == "not_visible":
            return None
        return self.fields["predator_group"]


class PriorLabels:
    """Every earlier sitting whose clip is in the corpus."""

    def __init__(self, corpus: Corpus):
        self.corpus = corpus
        self.by_stem = {Path(clip.video).stem: clip for clip in corpus.clips}
        self.sightings = [*self._fixed_cam(),
                          *self._sheets("0126", "0126-video-summon-call", "0126-video-summon-call"),
                          *self._sheets("0127", "0127-food-here-call", "0127-food-here-call"),
                          *self._sheets("0128", "0128-flying-vs-perched-caller", "0128-flying-vs-perched")]

    def of(self, source: str, held_out: bool | None = None, clean: bool = True) -> list[Sighting]:
        return [s for s in self.sightings
                if s.source == source and (not clean or s.clean)
                and (held_out is None or s.clip.held_out == held_out)]

    def clips(self) -> list[Clip]:
        return sorted({s.clip.key: s.clip for s in self.sightings}.values(), key=lambda clip: clip.key)

    def _fixed_cam(self):
        videos = {row["key"]: row["video"] for row in self._data("0123-fixed-cam-posture", "manifest.json")}
        for key, row in self._labels("0123-fixed-cam-posture-and-transitions").items():
            clip = self.corpus.by_video.get(videos.get(key, ""))
            if clip:
                yield Sighting("0123", clip, row)

    def _sheets(self, source, folder, data_folder):
        videos = {row["key"]: row["video"] for row in self._data("0126-video-summon-call", "manifest.json")}
        calls = {row["key"]: row["t_call"] for row in self._data(data_folder, "blind_index.json")}
        for key, row in self._labels(folder).items():
            clip = self.corpus.by_video.get(videos.get(key, ""))
            if clip:
                yield Sighting(source, clip, row, calls.get(key))

    @staticmethod
    def _labels(folder):
        return json.loads((EXPERIMENTS / folder / "labels.json").read_text())

    @staticmethod
    def _data(folder, name):
        return json.loads((DATA_DIR / "experiments" / folder / name).read_text())


if __name__ == "__main__":
    from collections import Counter

    labels = PriorLabels(Corpus.load())
    print(Counter((s.source, "held out" if s.clip.held_out else "development") for s in labels.sightings))
    print(len(labels.clips()), "labelled clips")
