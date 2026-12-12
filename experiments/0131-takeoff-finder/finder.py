"""A take-off is a bird that stood somewhere, moved off, and left the place
empty. A landing is the same thing run backwards.

0129 read take-offs from a change in how one crop looked; 0130 found that six
in a hundred of those were real. This reads them from where the boxes are
instead: a track holds still, then travels, and afterwards no bird box sits
where it stood. A neighbour picked up by the tracker fails the last part,
because the first bird is still in its place.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0131-takeoff-finder"

sys.path.insert(0, str(REPO / "experiments" / "0129-dense-video-index"))
from prompts import FLYING, PromptBank  # noqa: E402
from tracks import ClipIndex, Track, Tracker  # noqa: E402


@dataclass(frozen=True)
class Rules:
    track_score: float = 0.6
    seen_score: float = 0.3
    still_s: float = 1.6
    still_looks: int = 5
    still_reach: float = 0.5
    leave_s: float = 1.6
    leave_by: float = 2.0
    gone_counts: bool = False
    empty_from_s: float = 0.6
    empty_s: float = 2.0
    empty_share: float = 0.2
    overlap: float = 0.3
    flying_rise: float | None = 0.0
    fastest: float = 1.0
    smallest: float = 0.03


@dataclass
class Event:
    kind: str
    t: float
    place: list[float]
    travelled: float
    fastest: float
    size: float
    still_occupied: float
    flying_rise: float | None
    trail: list[list[float]]


class Boxes:
    @staticmethod
    def centres(boxes: np.ndarray) -> np.ndarray:
        return np.c_[(boxes[:, 0] + boxes[:, 2]) / 2, (boxes[:, 1] + boxes[:, 3]) / 2]

    @staticmethod
    def size(box: np.ndarray) -> float:
        return max(float(np.sqrt((box[2] - box[0]) * (box[3] - box[1]))), 0.02)

    @staticmethod
    def overlap(box: np.ndarray, others: np.ndarray) -> np.ndarray:
        width = np.minimum(box[2], others[:, 2]) - np.maximum(box[0], others[:, 0])
        height = np.minimum(box[3], others[:, 3]) - np.maximum(box[1], others[:, 1])
        both = np.clip(width, 0, None) * np.clip(height, 0, None)
        areas = (box[2] - box[0]) * (box[3] - box[1]) + (others[:, 2] - others[:, 0]) * (others[:, 3] - others[:, 1])
        return both / np.maximum(areas - both, 1e-9)


class Clock:
    """Frame numbers as the finder sees them: forwards for take-offs, and
    negated for landings so that the same rule reads the clip backwards."""

    def __init__(self, sign: int):
        self.sign = sign

    def of(self, track: Track) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        frames = self.sign * np.array(track.frames)
        order = np.argsort(frames)
        return frames[order], np.array(track.boxes)[order], np.array(track.detections)[order]

    def real(self, first: int, last: int) -> tuple[int, int]:
        return (first, last) if self.sign > 0 else (-last, -first)


class EventFinder:
    TRAIL_S = 4.0

    def __init__(self, bank: PromptBank, rules: Rules = Rules()):
        self.bank = bank
        self.rules = rules

    def events(self, index: ClipIndex) -> list[Event]:
        clip = Seen(index, self.bank, self.rules)
        tracks = Tracker(self.rules.track_score, self.rules.still_looks).tracks(index)
        found = []
        for kind, clock in (("takeoff", Clock(1)), ("landing", Clock(-1))):
            for track in tracks:
                found += [self._event(kind, clock, clip, track, *leaving) for leaving in self._leavings(clock, clip, track)]
        return sorted(self._distinct(found), key=lambda event: event.t)

    def _leavings(self, clock: Clock, clip: "Seen", track: Track):
        rules, fps = self.rules, clip.index.fps
        frames, boxes, detections = clock.of(track)
        centres = Boxes.centres(boxes)
        at = rules.still_looks - 1
        while at < len(frames):
            still = (frames > frames[at] - rules.still_s * fps) & (frames <= frames[at])
            later = (frames > frames[at]) & (frames <= frames[at] + rules.leave_s * fps)
            place = np.median(boxes[still], axis=0)
            size = Boxes.size(place)
            centre = Boxes.centres(place[None])[0]
            held = still.sum() >= rules.still_looks and (
                np.linalg.norm(centres[still] - centre, axis=1).max() <= rules.still_reach * size)
            travelled = float(np.linalg.norm(centres[later] - centre, axis=1).max() / size) if later.any() else 0.0
            next_still = at + 1 < len(frames) and (
                np.linalg.norm(centres[at + 1] - centre) <= rules.still_reach * size)
            gone = rules.gone_counts and not later.any()
            if held and not next_still and (travelled >= rules.leave_by or gone):
                occupied = clip.occupied(place, *clock.real(
                    int(frames[at] + rules.empty_from_s * fps), int(frames[at] + (rules.empty_from_s + rules.empty_s) * fps)))
                rise = clip.flying(detections[later]) - clip.flying(detections[still])
                fastest = self._fastest(frames, centres, at, later) / size
                if (occupied is not None and occupied <= rules.empty_share and self._rises(rise)
                        and fastest >= rules.fastest and size >= rules.smallest):
                    yield int(frames[at]), place, travelled, fastest, occupied, rise
                    at += int(rules.still_s * fps)
                    continue
            at += 1

    @staticmethod
    def _fastest(frames, centres, at, later) -> float:
        """The longest step between two looks, per frame, as the bird leaves."""
        last = int(np.flatnonzero(later)[-1]) if later.any() else at
        steps = np.linalg.norm(np.diff(centres[at:last + 1], axis=0), axis=1) / np.diff(frames[at:last + 1])
        return float(steps.max(initial=0.0))

    def _rises(self, rise: float) -> bool:
        return self.rules.flying_rise is None or (not np.isnan(rise) and rise >= self.rules.flying_rise)

    def _event(self, kind, clock, clip, track, frame, place, travelled, fastest, occupied, rise) -> Event:
        fps = clip.index.fps
        t = (clock.sign * frame + clock.sign * 0.5) / fps
        first, last = (t - self.TRAIL_S) * fps, (t + self.TRAIL_S) * fps
        trail = [[f / fps, *(round(float(edge), 4) for edge in box)]
                 for f, box in zip(track.frames, track.boxes) if first <= f <= last]
        return Event(kind, round(t, 1), [round(float(edge), 4) for edge in place], round(travelled, 2),
                     round(fastest, 2), round(Boxes.size(place), 3), round(occupied, 2), None if np.isnan(rise) else round(float(rise), 3), trail)

    def _distinct(self, events: list[Event]) -> list[Event]:
        """Two tracks on one bird report one event."""
        kept = []
        for event in sorted(events, key=lambda event: -event.travelled):
            same = [other for other in kept if other.kind == event.kind and abs(other.t - event.t) <= 1.0
                    and Boxes.overlap(np.array(event.place), np.array([other.place]))[0] >= self.rules.overlap]
            if not same:
                kept.append(event)
        return kept


class Seen:
    """Every bird box in a clip, by frame, whether or not a track holds it."""

    def __init__(self, index: ClipIndex, bank: PromptBank, rules: Rules):
        self.index = index
        self.rules = rules
        keep = np.flatnonzero(index.labelled(Tracker.BIRDS) & (index.det_score >= rules.seen_score))
        self.by_frame = {}
        for detection in keep:
            self.by_frame.setdefault(int(index.det_frame[detection]), []).append(detection)
        self.bank = bank

    @cached_property
    def looks_flying(self) -> dict[int, float]:
        if not len(self.index.crop_det):
            return {}
        share = self.bank.answer(FLYING, self.index.crop_general)[:, 0]
        return dict(zip(self.index.crop_det.tolist(), share.tolist()))

    def flying(self, detections: np.ndarray) -> float:
        read = [self.looks_flying[d] for d in detections.tolist() if d in self.looks_flying]
        return float(np.mean(read)) if read else float("nan")

    def occupied(self, place: np.ndarray, first: int, last: int) -> float | None:
        """The share of frames with a bird box on the place, or None when the
        clip does not run that far."""
        if first < 0 or last >= self.index.frames or last <= first:
            return None
        hits = [bool(self.by_frame.get(frame)) and
                bool((Boxes.overlap(place, self.index.det_box[self.by_frame[frame]]) >= self.rules.overlap).any())
                for frame in range(first, last + 1)]
        return float(np.mean(hits))
