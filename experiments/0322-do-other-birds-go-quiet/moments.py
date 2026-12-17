"""Cut one recording into moments, and measure the songbirds on each side without comparing them.

    pipelines/representation/.venv-birdnet/bin/python experiments/0322-do-other-birds-go-quiet/moments.py development|test

Writes moments_<half>.joblib: one row per crow bout or call-free moment, every
window and sound kept, so that each rule in PLAN.md is applied later in score.py.
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field

import joblib
import numpy as np
from corpus import HOP_S, OUT, SR, WINDOW_S, Corpus, CrowTrack, Run, Stretch
from caws import EventFinder, Gate, Sound
from scan import WORKERS, BirdNet, Scanner
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

GUARD_S = 0.3
SPANS_S = (3.0, 6.0, 9.0)
OFFSETS = 5
CAW = 0.2
SONG_BAND = (2500.0, 10000.0)
SHAMS = 4
SPLICE_DB, SPLICE_FRAMES = -100.0, 4


@dataclass
class Moment:
    rid: int
    who: str
    slug: str
    kind: str
    on: float
    off: float
    duration: float
    windows: dict = field(default_factory=dict)
    song: dict = field(default_factory=dict)
    caws: np.ndarray | None = None
    vectors: np.ndarray | None = None
    facts: dict = field(default_factory=dict)

    def judged(self) -> np.ndarray:
        return self.caws[:, 5] >= CAW

    def within(self) -> np.ndarray:
        """Judged caws that belong to the bout. Their edges move by a few ms between the two passes."""
        peak = self.caws[:, 2]
        return self.judged() & (peak >= self.on - GUARD_S) & (peak <= self.off + GUARD_S)

    def stray(self, span: float) -> np.ndarray:
        """Judged caws that reach into the measured seconds on either side."""
        start, end = self.caws[:, 0], self.caws[:, 1]
        before = (start < self.on - GUARD_S) & (end > self.on - GUARD_S - span)
        after = (end > self.off + GUARD_S) & (start < self.off + GUARD_S + span)
        return self.judged() & (before | after)


class Ear:
    """BirdNET on a 3 s window, or on one sound alone in silence."""

    def __init__(self, corpus: Corpus):
        self.net = BirdNet()
        self.species = corpus.species

    def window(self, audio: np.ndarray, start: float) -> np.ndarray:
        a = int(round(start * SR))
        piece = audio[a:a + int(WINDOW_S * SR)]
        return self.net(np.pad(piece, (0, int(WINDOW_S * SR) - len(piece))))[0]

    def alone(self, sound: Sound, start: float, end: float) -> tuple[np.ndarray, np.ndarray]:
        piece = sound.cut(start, end)
        window = np.zeros(int(WINDOW_S * SR), np.float32)
        at = (len(window) - len(piece)) // 2
        window[at:at + len(piece)] = piece
        return self.net(window)


class SongBand:
    """How busy 2.5-10 kHz is, against the background of the same side."""

    OVER_DB, PROMINENCE_DB, SPACING = 6.0, 6.0, 8

    def __init__(self, sound: Sound):
        self.sound = sound
        self.envelope = uniform_filter1d(sound.envelope(SONG_BAND), 2)

    def __call__(self, t0: float, t1: float) -> dict[str, float]:
        env = self.envelope[self.sound.frame(t0):self.sound.frame(t1)]
        line = np.percentile(env, 10) + self.OVER_DB
        peaks, _ = find_peaks(env, height=line, prominence=self.PROMINENCE_DB, distance=self.SPACING)
        return {"busy": float(np.mean(env > line)), "notes": len(peaks) / (t1 - t0)}


class Dissector:
    """Finds the caws of a bout, then measures both sides of it."""

    def __init__(self, corpus: Corpus, ear: Ear):
        self.corpus, self.ear = corpus, ear
        self.finder = EventFinder(Gate())

    def caws(self, sound: Sound, t0: float, t1: float) -> tuple[np.ndarray, np.ndarray]:
        rows, vectors = [], []
        for start, end, peak, level, over in self.finder(sound, (t0, t1), [(t0, t1)]):
            scores, vector = self.ear.alone(sound, start, end)
            rows.append((start, end, peak, level, over, scores[self.ear.species.corvus].max()))
            vectors.append(vector.astype(np.float16))
        return np.array(rows).reshape(-1, 6), np.array(vectors).reshape(-1, 1024)

    def edges(self, audio: np.ndarray, run: Stretch) -> tuple[float, float] | None:
        t0 = max(0.0, (run.first - 3) * HOP_S)
        t1 = min(len(audio) / SR, (run.last + 3) * HOP_S + WINDOW_S)
        rows, _ = self.caws(Sound(audio, t0, t1), t0, t1)
        inside = (rows[:, 5] >= CAW) & (rows[:, 2] >= run.first * HOP_S) & (rows[:, 2] < run.last * HOP_S + WINDOW_S)
        return (float(rows[inside, 0].min()), float(rows[inside, 1].max())) if inside.any() else None

    def measure(self, moment: Moment, audio: np.ndarray, wanted: np.ndarray) -> Moment | None:
        need = GUARD_S + 6.0
        if moment.on - need < 0 or moment.off + need > moment.duration:
            return None
        reach = GUARD_S + max(SPANS_S)
        t0, t1 = max(0.0, moment.on - reach), min(moment.duration, moment.off + reach)
        sound = Sound(audio, t0, t1)
        moment.caws, moment.vectors = self.caws(sound, t0, t1)
        band = SongBand(sound)
        for side in ("before", "after"):
            for k in range(OFFSETS):
                start = moment.on - GUARD_S - WINDOW_S - k * HOP_S if side == "before" else moment.off + GUARD_S + k * HOP_S
                if start >= 0 and start + WINDOW_S <= moment.duration:
                    moment.windows[side, k] = self.hear(audio, start, wanted)
            for span in SPANS_S:
                a, b = ((moment.on - GUARD_S - span, moment.on - GUARD_S) if side == "before"
                        else (moment.off + GUARD_S, moment.off + GUARD_S + span))
                if a >= 0 and b <= moment.duration:
                    moment.song[side, span] = band(a, b)
        return moment

    def hear(self, audio: np.ndarray, start: float, wanted: np.ndarray) -> dict:
        scores = self.ear.window(audio, start)
        named = np.flatnonzero(wanted & (scores >= 0.1))
        return {"start": start, "corvus": float(scores[self.ear.species.corvus].max()),
                "songbirds": {int(s): float(scores[s]) for s in named}}


class Cutter:
    """Every bout of one recording, and call-free moments shaped like them."""

    corpus: Corpus
    dissector: Dissector

    @classmethod
    def start_worker(cls):
        cls.corpus = Corpus()
        cls.dissector = Dissector(cls.corpus, Ear(cls.corpus))

    @classmethod
    def cut(cls, rid: int) -> list[Moment]:
        corpus, line = cls.corpus, cls.corpus.line(rid)
        audio = Scanner.decode(corpus.recordings.path(rid))
        track, wanted = CrowTrack.read(line, corpus.species), corpus.expected_songbirds(rid)
        identity = rid, corpus.recordings.person(rid), corpus.recordings.slug(rid)
        seconds, found = len(audio) / SR, []
        for run in track.bouts():
            edges = cls.dissector.edges(audio, run)
            if edges is None:
                continue
            moment = cls.dissector.measure(Moment(*identity, "bout", *edges, seconds), audio, wanted)
            if moment:
                moment.facts["windows"] = (run.first, run.last)
                found.append(moment)
        if found:
            gaps = [m.off - m.on for m in found]
            for on, off in cls.shams(rid, track, gaps):
                moment = cls.dissector.measure(Moment(*identity, "free", on, off, seconds), audio, wanted)
                if moment:
                    found.append(moment)
        for moment in found:
            moment.facts |= cls.surroundings(line, moment)
        return found

    @staticmethod
    def shams(rid: int, track: CrowTrack, gaps: list[float]) -> list[tuple[float, float]]:
        rng = np.random.default_rng(322_000_000 + rid)
        need, places = GUARD_S + 6.0, []
        for start, end in track.quiet():
            t = start
            while True:
                gap = float(rng.choice(gaps))
                spare = end - t - 2 * need - gap
                if spare < 0:
                    break
                on = t + need + rng.uniform(0, min(spare, 3.0))
                places.append((on, on + gap))
                t = on + gap + need
        keep = rng.permutation(len(places))[:SHAMS]
        return [places[i] for i in sorted(keep)]

    @staticmethod
    def surroundings(line, moment: Moment) -> dict:
        frames = line["frame_db"].astype(float)
        cut = lambda a, b: frames[int(a * 20):int(b * 20)]  # noqa: E731
        sides = {"before": cut(moment.on - GUARD_S - 6, moment.on - GUARD_S),
                 "after": cut(moment.off + GUARD_S, moment.off + GUARD_S + 6)}
        whole = cut(moment.on - GUARD_S - 6, moment.off + GUARD_S + 6)[:, 0] < SPLICE_DB
        joined = bool((np.convolve(whole, np.ones(SPLICE_FRAMES), "valid") == SPLICE_FRAMES).any())
        return {"joined": joined, **{f"floor_{k}": np.percentile(v, 10, axis=0).tolist() for k, v in sides.items()}}


def main(half: str):
    ids = Corpus().survey()[half]
    run, moments, failures = Run(f"0322 moments {half}", ["cut"]), [], {}
    with run.stage("cut") as stage, ProcessPoolExecutor(WORKERS, initializer=Cutter.start_worker) as pool:
        jobs = {pool.submit(Cutter.cut, rid): rid for rid in ids}
        for done, job in enumerate(as_completed(jobs), 1):
            try:
                moments += job.result()
            except Exception as error:  # noqa: BLE001
                failures[jobs[job]] = repr(error)
            if done % 10 == 0 or done == len(ids):
                stage.update(done, len(ids), extra=f"{len(moments)} moments, {len(failures)} failed")
    moments.sort(key=lambda m: (m.rid, m.kind, m.on))
    joblib.dump(moments, OUT / f"moments_{half}.joblib", compress=3)
    kinds = [m.kind for m in moments]
    print(half, len(ids), "recordings", {k: kinds.count(k) for k in set(kinds)}, "failures", failures)


if __name__ == "__main__":
    from moments import main as under_its_own_name

    under_its_own_name(sys.argv[1])
