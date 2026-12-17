"""From the heard clips to moments worth filming: calls that break at least
three quiet seconds with birds in view, and quiet moments in the same clips.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/events.py
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from functools import cached_property

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from paths import OUT_DIR, manifest, save
from prompts import WHICH_ANIMAL, PromptBank
from tracks import ClipIndex, Tracker

FRAMES_PER_S = 100


@dataclass(frozen=True)
class Rules:
    quiet_s: float = 3.0
    clean_after_s: float = 1.7
    margin_db: float = 8.0
    fall_db: float = 12.0
    shortest_s: float = 0.06
    longest_s: float = 0.8
    corvid: float = 0.25
    before_s: float = 2.0
    after_s: float = 3.0
    present_before_s: float = 1.6
    min_size: float = 0.04
    corvid_share: float = 0.5
    controls_per_clip: int = 10
    control_spacing_s: float = 1.2


@dataclass(frozen=True)
class Call:
    onset: float
    offset: float
    peak_db: float
    rise_db: float
    corvid: float
    human: float


@dataclass
class Moment:
    id: str
    clip: str
    uploader: str
    kind: str
    at: float
    birds: list[list[float]]
    others: list[list[float]]
    call: dict = field(default_factory=dict)


class Soundtrack:
    """One clip's level and BirdNET windows, asked about quiet and calls."""

    def __init__(self, level: np.ndarray, windows: np.ndarray, rules: Rules = Rules()):
        self.level = uniform_filter1d(level, 3)
        self.windows = windows
        self.rules = rules
        self.seconds = len(level) / FRAMES_PER_S

    @classmethod
    def of(cls, key: str, rules: Rules = Rules()) -> "Soundtrack | None":
        path = OUT_DIR / "sounds" / f"{key}.npz"
        if not path.exists():
            return None
        with np.load(path) as heard:
            return cls(heard["crow"], heard["windows"], rules)

    def loudest(self, start_s: float, end_s: float) -> float:
        first, last = max(0, int(start_s * FRAMES_PER_S)), int(end_s * FRAMES_PER_S)
        return float(self.level[first:last].max(initial=-120.0))

    def confidence(self, start_s: float, end_s: float, column: int = 1, whole: bool = False) -> float:
        """The strongest answer among windows touching, or wholly inside, a span."""
        starts = self.windows[:, 0]
        inside = ((starts >= start_s) & (starts + 3 <= end_s)) if whole else (
            (starts < end_s) & (starts + 3 > start_s))
        return float(self.windows[inside, column].max(initial=0.0))

    def isolated_calls(self) -> list[Call]:
        rules = self.rules
        quiet = int(rules.quiet_s * FRAMES_PER_S)
        peaks = np.flatnonzero((self.level == maximum_filter1d(self.level, 31))
                               & (np.arange(len(self.level)) > quiet))
        calls, busy_until = [], 0.0
        for peak in peaks:
            call = self._call_at(peak)
            if call and call.onset >= busy_until:
                calls.append(call)
                busy_until = call.offset + rules.quiet_s
        return calls

    def _call_at(self, peak: int) -> Call | None:
        rules = self.rules
        top = self.level[peak]
        below = np.flatnonzero(self.level[:peak] < top - rules.fall_db)
        after = np.flatnonzero(self.level[peak:] < top - rules.fall_db)
        if not len(below) or not len(after):
            return None
        onset, offset = (below[-1] + 1) / FRAMES_PER_S, (peak + after[0]) / FRAMES_PER_S
        before = self.loudest(onset - rules.quiet_s, onset - 0.06)
        if onset < rules.quiet_s or before > top - rules.margin_db:
            return None
        if not rules.shortest_s <= offset - onset <= rules.longest_s:
            return None
        corvid = self.confidence(onset - 0.1, offset)
        earlier = self.confidence(onset - rules.quiet_s - 1.5, onset + 0.1, whole=True)
        if corvid < rules.corvid or earlier >= rules.corvid:
            return None
        return Call(round(onset, 3), round(offset, 3), round(float(top), 1), round(float(top - before), 1),
                    round(corvid, 3), round(self.confidence(onset - 0.1, offset, column=2), 3))

    def is_quiet(self, at: float, ceiling_db: float) -> bool:
        rules = self.rules
        start, end = at - rules.quiet_s, at + rules.clean_after_s
        return (start >= 0 and end <= self.seconds and self.loudest(start, end) <= ceiling_db
                and self.confidence(start, end) < rules.corvid)


class AnySound(Soundtrack):
    """The same search with nobody asked whether a crow made the sound."""

    def __init__(self, level: np.ndarray):
        super().__init__(level, np.zeros((1, 4)))

    def confidence(self, start_s: float, end_s: float, column: int = 1, whole: bool = False) -> float:
        return 0.0 if whole else 1.0


class Scene:
    """The birds standing in shot around a moment, from the 0129 tracks."""

    OVERLAP = 0.1
    GROW = 1.25
    CORVID = list(WHICH_ANIMAL.groups).index("corvid")

    def __init__(self, key: str, rules: Rules = Rules()):
        self.index = ClipIndex.of(key)
        self.rules = rules
        self.tracks = Tracker(0.6, 3).tracks(self.index) if self.index and self.index.readable else []

    @cached_property
    def corvid_share(self) -> list[float]:
        """How much each track's crops read as a corvid; a track nobody
        cropped takes the clip's own average."""
        readings = PromptBank().answer(WHICH_ANIMAL, self.index.crop_taxonomic)[:, self.CORVID]
        by_detection = dict(zip(self.index.crop_det.tolist(), readings.tolist()))
        found = [[by_detection[d] for d in track.detections if d in by_detection] for track in self.tracks]
        usual = [value for values in found for value in values]
        return [float(np.mean(values or usual or [0.0])) for values in found]

    def holds(self, at: float) -> bool:
        if not self.tracks:
            return False
        first, last = (int(round((at + shift) * self.index.fps)) for shift in (-self.rules.before_s, self.rules.after_s))
        return first >= 1 and last < self.index.frames and not self.index.cuts[first:last + 1].any()

    def birds(self, at: float) -> tuple[list, list]:
        """Boxes of birds present since 1.6 s before, and of everything else seen."""
        frame = int(round(at * self.index.fps))
        earliest = frame - int(self.rules.present_before_s * self.index.fps)
        present, rest = [], []
        for track, corvid in zip(self.tracks, self.corvid_share):
            if track.last < earliest or track.first > frame + self.rules.after_s * self.index.fps:
                continue
            near = int(np.argmin(np.abs(np.array(track.frames) - frame)))
            box = [round(float(value), 4) for value in track.boxes[near]]
            settled = (track.first <= earliest and track.last >= frame - 1
                       and np.median(track.sizes()) >= self.rules.min_size
                       and abs(track.frames[near] - frame) <= 2 and corvid >= self.rules.corvid_share)
            (present if settled else rest).append(box)
        return self._apart(present, rest), rest

    def _apart(self, boxes: list, rest: list) -> list:
        kept = []
        for box in sorted(boxes, key=self._area, reverse=True):
            if all(self._overlap(box, other) < self.OVERLAP for other in kept):
                kept.append(box)
            else:
                rest.append(box)
        return kept

    def _overlap(self, a, b) -> float:
        a, b = self.grown(a), self.grown(b)
        width, height = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
        return max(0.0, width) * max(0.0, height) / min(self._area(a), self._area(b))

    @staticmethod
    def _area(box) -> float:
        return max(1e-9, (box[2] - box[0]) * (box[3] - box[1]))

    @classmethod
    def grown(cls, box) -> list[float]:
        half = (cls.GROW - 1) / 2
        width, height = box[2] - box[0], box[3] - box[1]
        return [box[0] - half * width, box[1] - half * height, box[2] + half * width, box[3] + half * height]


class Casting:
    """Chooses the moments of one clip: its isolated calls and its quiet controls."""

    def __init__(self, clip: dict, rules: Rules = Rules()):
        self.clip = clip
        self.rules = rules
        self.sound = Soundtrack.of(clip["key"], rules)

    def moments(self) -> list[Moment]:
        calls = self.sound.isolated_calls() if self.sound else []
        if not calls:
            return []
        scene = Scene(self.clip["key"], self.rules)
        chosen = [self._moment("call", call.onset, scene, asdict(call)) for call in calls if scene.holds(call.onset)]
        chosen = [moment for moment in chosen if moment.birds]
        if not chosen:
            return []
        return chosen + self._controls(chosen, scene)

    def _controls(self, calls: list[Moment], scene: Scene) -> list[Moment]:
        ceiling = float(np.median([moment.call["peak_db"] for moment in calls])) - self.rules.margin_db
        wanted = float(np.median([len(moment.birds) for moment in calls]))
        offered = []
        for at in np.arange(self.rules.quiet_s, self.sound.seconds - self.rules.after_s, 0.25):
            if self.sound.is_quiet(at, ceiling) and scene.holds(at):
                moment = self._moment("quiet", float(at), scene)
                if moment.birds and (len(moment.birds) >= 2) == (wanted >= 2):
                    offered.append(moment)
        order = np.random.default_rng(int(self.clip["key"], 16)).permutation(len(offered))
        ranked = sorted(order, key=lambda i: abs(len(offered[i].birds) - wanted))
        kept = []
        for i in ranked:
            if all(abs(offered[i].at - other.at) >= self.rules.control_spacing_s for other in kept):
                kept.append(offered[i])
            if len(kept) == self.rules.controls_per_clip:
                break
        return kept

    def _moment(self, kind: str, at: float, scene: Scene, call: dict | None = None) -> Moment:
        birds, others = scene.birds(at)
        name = hashlib.sha256(f"{self.clip['key']}:{kind}:{at:.3f}:{birds}".encode()).hexdigest()[:10]
        return Moment(name, self.clip["key"], self.clip["uploader"], kind, round(at, 3), birds, others, call or {})


def cast(key: str) -> list[dict]:
    return [asdict(moment) for moment in Casting(manifest()[key] if not _CLIPS else _CLIPS[key]).moments()]


_CLIPS: dict[str, dict] = {}


def main():
    from concurrent.futures import ProcessPoolExecutor

    from paths import WORKERS

    _CLIPS.update(manifest())
    heard = sorted(path.stem for path in (OUT_DIR / "sounds").glob("*.npz"))
    with ProcessPoolExecutor(WORKERS) as pool:
        moments = [moment for found in pool.map(cast, heard, chunksize=20) for moment in found]
    save("moments.json", moments)
    for label, test in (("solo", lambda n: n == 1), ("two or more", lambda n: n >= 2)):
        calls = [m for m in moments if m["kind"] == "call" and test(len(m["birds"]))]
        quiet = {m["clip"] for m in moments if m["kind"] == "quiet" and test(len(m["birds"]))}
        both = [m for m in calls if m["clip"] in quiet]
        print(f"{label}: {len(calls)} calls, {len({m['uploader'] for m in calls})} uploaders; "
              f"with a quiet control {len(both)} calls, {len({m['uploader'] for m in both})} uploaders")


if __name__ == "__main__":
    main()
