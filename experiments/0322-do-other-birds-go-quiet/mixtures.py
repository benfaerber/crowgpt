"""Known answers: crows added where no bird could react, and songbirds hushed by hand.

    ... mixtures.py        writes mixtures.joblib, development people only
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import joblib
import numpy as np
from activity import Names, Rules
from caws import Sound
from corpus import HOP_S, OUT, SR, WINDOW_S, Corpus, CrowTrack, Run
from moments import CAW, GUARD_S, SONG_BAND, Dissector, Ear, Moment
from scan import WORKERS, Scanner
from scipy.signal import butter, istft, sosfilt, stft

LEVELS_DB = (5.0, 15.0, 25.0, 35.0)
MIXES = 480
EDGE_S, FADE_S = 1.5, 0.5
DONOR_OVER_DB = 25.0
REACH_S = 12.0


class AutoGain:
    """A recorder that turns itself down under loud sound and recovers over two seconds."""

    RATIO, ATTACK_S, RELEASE_S, STEP = 4.0, 0.005, 2.0, 240

    def __call__(self, audio: np.ndarray, usual_db: float) -> np.ndarray:
        n = len(audio) // self.STEP
        level = 10 * np.log10(np.mean(audio[:n * self.STEP].reshape(n, -1) ** 2, axis=1) + 1e-12)
        wanted = np.maximum(0.0, level - usual_db) * (1 - 1 / self.RATIO)
        step = self.STEP / SR
        attack, release = np.exp(-step / self.ATTACK_S), np.exp(-step / self.RELEASE_S)
        cut, now = np.empty(n), 0.0
        for i, target in enumerate(wanted):
            keep = attack if target > now else release
            now = keep * now + (1 - keep) * target
            cut[i] = now
        gain = np.interp(np.arange(len(audio)), (np.arange(n) + 0.5) * self.STEP, 10 ** (-cut / 20))
        return (audio * gain).astype(np.float32)


class Hush:
    """Removes whatever stands above the background from 1.5 kHz up, in chosen stretches."""

    SIZE, LOWEST_HZ, OVER = 1024, 1500.0, 1.5

    def __call__(self, audio: np.ndarray, spans: list[tuple[float, float]]) -> np.ndarray:
        t0, t1 = max(0.0, spans[0][0] - 15), min(len(audio) / SR, spans[-1][1] + 5)
        a, b = int(t0 * SR), int(t1 * SR)
        hz, t, z = stft(audio[a:b], SR, nperseg=self.SIZE)
        size = np.abs(z)
        floor = np.percentile(size, 20, axis=1, keepdims=True)
        chosen = np.zeros(len(t), bool)
        for start, end in spans:
            chosen |= (t + t0 >= start) & (t + t0 < end)
        loud = (size > self.OVER * floor) & chosen[None] & (hz >= self.LOWEST_HZ)[:, None]
        z = np.where(loud, z / (size + 1e-12) * floor, z)
        out = audio.copy()
        back = istft(z, SR, nperseg=self.SIZE)[1][:b - a].astype(np.float32)
        out[a:a + len(back)] = back
        return out


class Mixer:
    corpus: Corpus
    dissector: Dissector

    @classmethod
    def start_worker(cls):
        cls.corpus = Corpus()
        cls.dissector = Dissector(cls.corpus, Ear(cls.corpus))

    @classmethod
    def mix(cls, task: dict) -> dict:
        rng, base = np.random.default_rng(task["seed"]), task["base"]
        corpus, audio = cls.corpus, Scanner.decode(cls.corpus.recordings.path(task["base"].rid))
        wanted = corpus.expected_songbirds(base.rid)
        track = CrowTrack.read(corpus.line(base.rid), corpus.species)
        row = {"seed": task["seed"], "who": base.who, "level": task["level"], "gain": task["gain"]}
        row |= cls.hushed(audio, base, wanted, rng)
        donor = cls.fitting_donor(task["donors"], base, track)
        if donor is None:
            return row | {"outcome": "no bout fits"}
        mixed = cls.add(audio, base, donor, task["level"])
        if task["gain"]:
            mixed = AutoGain()(mixed, cls.loud(audio, base.on - 6, base.off + 6, (100.0, 12000.0)))
        found = cls.rescan(mixed, base.on, base.on + donor.off - donor.on, track)
        if found is None:
            return row | {"outcome": "bout not found"}
        copies = {}
        for name, sound in (("mixed", mixed), ("clean", audio)):
            moment = Moment(base.rid, base.who, base.slug, "bout" if name == "mixed" else "free", *found, len(audio) / SR)
            moment.facts = cls.floors(sound, *found)
            copies[name] = cls.dissector.measure(moment, sound, wanted)
        return row | {"outcome": "ok" if all(copies.values()) else "too near an end", **copies}

    @classmethod
    def hushed(cls, audio: np.ndarray, base: Moment, wanted: np.ndarray, rng) -> dict:
        start = base.off + GUARD_S - 0.1
        blocks = [(start + i, start + i + 1) for i in range(10)]
        half = [b for b in blocks if rng.random() < 0.5]
        out = {}
        for name, spans in (("hush", blocks), ("half", half or blocks[:1])):
            copy = Moment(base.rid, base.who, base.slug, "free", base.on, base.off, base.duration, facts=base.facts)
            out[name] = cls.dissector.measure(copy, Hush()(audio, spans), wanted)
        return out

    @staticmethod
    def fitting_donor(donors: list[Moment], base: Moment, track: CrowTrack) -> Moment | None:
        for donor in donors:
            end = base.on + donor.off - donor.on + GUARD_S + 6 + WINDOW_S
            if any(a <= base.on - GUARD_S - 6 and end <= b for a, b in track.quiet()) and donor.who != base.who:
                return donor
        return None

    @classmethod
    def add(cls, audio: np.ndarray, base: Moment, donor: Moment, level: float) -> np.ndarray:
        source = Scanner.decode(cls.corpus.recordings.path(donor.rid))
        piece = source[int((donor.on - EDGE_S) * SR):int((donor.off + EDGE_S) * SR)].copy()
        fade = int(FADE_S * SR)
        piece[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        piece[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        crow = cls.loud(source, donor.on, donor.off, (600.0, 4500.0))
        song = max(cls.loud(audio, base.on - 6, base.on, SONG_BAND), cls.loud(audio, base.off, base.off + 6, SONG_BAND))
        mixed, a = audio.copy(), int((base.on - EDGE_S) * SR)
        piece = piece[:len(mixed) - a]
        mixed[a:a + len(piece)] += piece * 10 ** ((song + level - crow) / 20)
        return mixed

    @staticmethod
    def loud(audio: np.ndarray, t0: float, t1: float, band: tuple[float, float]) -> float:
        """Level of the louder moments in a band, in dBFS of the waveform."""
        piece = sosfilt(butter(4, band, btype="band", fs=SR, output="sos"), audio[int(max(0, t0) * SR):int(t1 * SR)])
        power = np.mean(piece[:len(piece) // 480 * 480].reshape(-1, 480) ** 2, axis=1)
        return float(10 * np.log10(np.percentile(power, 95) + 1e-14))

    @staticmethod
    def floors(audio: np.ndarray, on: float, off: float) -> dict:
        def floor(t0: float, t1: float) -> list[float]:
            piece = audio[int(max(0, t0) * SR):int(t1 * SR)]
            power = np.mean(piece[:len(piece) // 2400 * 2400].reshape(-1, 2400) ** 2, axis=1)
            return [float(np.percentile(10 * np.log10(power + 1e-14), 10))]
        return {"floor_before": floor(on - GUARD_S - 6, on - GUARD_S), "floor_after": floor(off + GUARD_S, off + GUARD_S + 6)}

    @classmethod
    def rescan(cls, mixed: np.ndarray, on: float, off: float, track: CrowTrack) -> tuple[float, float] | None:
        scores = track.scores.copy()
        first, last = max(0, int((on - REACH_S) / HOP_S)), min(len(scores) - 1, int((off + REACH_S) / HOP_S))
        for i in range(first, last + 1):
            scores[i] = cls.dissector.ear.window(mixed, i * HOP_S)[cls.corpus.species.corvus].max()
        for run in CrowTrack(scores).bouts():
            if run.first * HOP_S < off and run.last * HOP_S + WINDOW_S > on:
                return cls.dissector.edges(mixed, run)
        return None


def tasks() -> list[dict]:
    moments, rules = joblib.load(OUT / "moments_development.joblib"), Rules(Names())
    bases: dict[str, list[Moment]] = {}
    for m in moments:
        if m.kind == "free" and rules.refusal(m) is None:
            bases.setdefault(m.who, []).append(m)
    donors = [m for m in moments if m.kind == "bout" and rules.refusal(m) == "no songbird" and clean(m)]
    rng = np.random.default_rng(322)
    print(sum(map(len, bases.values())), "bases from", len(bases), "people;", len(donors), "donor bouts from",
          len({d.who for d in donors}), "people")
    out, people = [], sorted(bases)
    for i in range(MIXES):
        mine = bases[people[i % len(people)]]
        out.append({"seed": i, "base": mine[(i // len(people)) % len(mine)], "level": LEVELS_DB[i % 4], "gain": bool(i // 4 % 2),
                    "donors": [donors[j] for j in rng.permutation(len(donors))[:40]]})
    return out


def clean(moment: Moment) -> bool:
    caws = moment.caws[(moment.caws[:, 5] >= CAW) & (moment.caws[:, 0] >= moment.on - 1e-6) & (moment.caws[:, 1] <= moment.off + 1e-6)]
    heard = any(w["songbirds"] for w in moment.windows.values())
    return len(caws) > 0 and np.median(caws[:, 4]) >= DONOR_OVER_DB and not heard


def main():
    todo, rows = tasks(), []
    run = Run("0322 mixtures", ["mix"])
    with run.stage("mix") as stage, ProcessPoolExecutor(WORKERS, initializer=Mixer.start_worker) as pool:
        for done, job in enumerate(as_completed([pool.submit(Mixer.mix, t) for t in todo]), 1):
            rows.append(job.result())
            if done % 5 == 0 or done == len(todo):
                stage.update(done, len(todo))
    joblib.dump(sorted(rows, key=lambda r: r["seed"]), OUT / "mixtures.joblib", compress=3)
    outcomes = [r["outcome"] for r in rows]
    print({o: outcomes.count(o) for o in set(outcomes)})


if __name__ == "__main__":
    main()
