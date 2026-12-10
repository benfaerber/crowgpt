"""What the index says about a stretch of a clip, as numbers a label can be
scored against. Every reading takes a clip's index and a window in seconds.

The settings in `Settings` were chosen on the development half of the
labelled clips and frozen before the held-out half was scored.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np

from prompts import FLYING, FOOD, SKY, WHICH_ANIMAL, PromptBank
from tracks import BirdsInView, Camera, ClipIndex, Track, Tracker

RAPTORS = ("owl", "hawk", "eagle", "falcon")


@dataclass(frozen=True)
class Settings:
    min_score: float = 0.6
    min_length: int = 3
    count_quantile: float = 0.9
    one_bird: float = 0.5
    several_birds: float = 1.5


class ClipReading:
    def __init__(self, index: ClipIndex, bank: PromptBank, settings: Settings = Settings()):
        self.index = index
        self.bank = bank
        self.settings = settings
        self.camera = Camera(index)

    @cached_property
    def tracks(self) -> list[Track]:
        return Tracker(self.settings.min_score, self.settings.min_length).tracks(self.index)

    @cached_property
    def in_view(self) -> BirdsInView:
        return BirdsInView(self.index, self.tracks)

    @cached_property
    def crop_frame(self) -> np.ndarray:
        return self.index.det_frame[self.index.crop_det]

    @cached_property
    def animal(self) -> np.ndarray:
        return self.bank.answer(WHICH_ANIMAL, self.index.crop_taxonomic)

    def birds(self, start_s, end_s) -> float:
        return self.in_view.count(start_s, end_s, self.settings.count_quantile)

    def crows_in_view(self, start_s, end_s) -> str:
        birds = self.birds(start_s, end_s)
        if birds < self.settings.one_bird:
            return "0"
        return "1" if birds < self.settings.several_birds else "2+"

    def any_bird(self, start_s, end_s) -> float:
        """The share of the window with a tracked bird in shot."""
        first, last = self.index.span(start_s, end_s)
        return float((self.in_view.per_frame[first:last] > 0).mean()) if last > first else 0.0

    def bird_size(self, start_s, end_s) -> float:
        """The largest bird's typical size, as a fraction of the frame's side."""
        first, last = self.index.span(start_s, end_s)
        sizes = [np.median(track.sizes()[inside]) for track in self.tracks
                 if (inside := track.within(first, last)).any()]
        return float(max(sizes, default=0.0))

    def speed(self, start_s, end_s) -> float:
        """How fast the fastest bird moves, in its own body lengths a frame,
        the camera's movement already taken out."""
        first, last = self.index.span(start_s, end_s)
        speeds = [np.quantile(np.array(track.steps)[inside], 0.75) for track in self.tracks
                  if (inside := track.within(first, last)).sum() >= 3]
        return float(max(speeds, default=0.0))

    def looks_flying(self, start_s, end_s) -> float:
        return self._crop_share(FLYING, "flying", start_s, end_s, np.mean)

    def pan(self, start_s, end_s) -> float:
        """Camera travel in frame widths a second."""
        first, last = self.index.span(start_s, end_s)
        return self.camera.travel(first, last) / max((last - first) / self.index.fps, 1e-6)

    def raptor(self, start_s, end_s) -> float:
        """The strongest sustained raptor reading among the animals in shot:
        the 90th percentile over crops, so one odd frame does not decide it."""
        inside = self._crops_in(start_s, end_s)
        if not inside.any():
            return 0.0
        groups = list(WHICH_ANIMAL.groups)
        mass = self.animal[inside][:, [groups.index(name) for name in RAPTORS]].sum(axis=1)
        return float(np.quantile(mass, 0.9))

    def raptor_kind(self, start_s, end_s) -> str:
        inside = self._crops_in(start_s, end_s)
        if not inside.any():
            return "none"
        groups = list(WHICH_ANIMAL.groups)
        columns = [groups.index(name) for name in RAPTORS]
        mass = self.animal[inside][:, columns]
        strongest = mass[mass.sum(axis=1) >= np.quantile(mass.sum(axis=1), 0.9)]
        return RAPTORS[int(strongest.mean(axis=0).argmax())]

    def food(self, start_s, end_s) -> float:
        return self._scene_share(FOOD, "food", start_s, end_s)

    def sky(self, start_s, end_s) -> float:
        return self._crop_share(SKY, "sky", start_s, end_s, np.mean)

    def sky_scene(self, start_s, end_s) -> float:
        return self._scene_share(SKY, "sky", start_s, end_s)

    def arrival(self, call_s: float) -> float:
        """Birds in shot after the call, less before it."""
        before = self.in_view.per_frame[slice(*self.index.span(max(0.0, call_s - 4), call_s - 1))]
        after = self.in_view.per_frame[slice(*self.index.span(call_s + 1, call_s + 10))]
        if not len(before) or not len(after):
            return 0.0
        return float(after.max() - np.median(before))

    def _crops_in(self, start_s, end_s) -> np.ndarray:
        first, last = self.index.span(start_s, end_s)
        return (self.crop_frame >= first) & (self.crop_frame < last)

    def _crop_share(self, question, group, start_s, end_s, pool) -> float:
        inside = self._crops_in(start_s, end_s)
        if not inside.any():
            return 0.0
        answers = self.bank.answer(question, self.index.crop_general[inside])
        return float(pool(answers[:, list(question.groups).index(group)]))

    def _scene_share(self, question, group, start_s, end_s) -> float:
        first, last = self.index.span(start_s, end_s)
        inside = (self.index.scene_frame >= first) & (self.index.scene_frame < last)
        if not inside.any():
            return 0.0
        answers = self.bank.answer(question, self.index.scene_general[inside])
        return float(answers[:, list(question.groups).index(group)].mean())
