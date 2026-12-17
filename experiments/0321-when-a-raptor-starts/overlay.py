"""Known-answer control: add raptors and songbirds to recordings whose crows never heard them.

    ... overlay.py sounds            collect clean raptor and songbird calls
    ... overlay.py mix 0 | mix 1     run the whole pipeline on mixtures, by half of people

Output: overlay/sounds_*.npz and overlay/mix_<half>.json beside the timelines.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from birds import RangeModel
from caws import EventFinder, Gate, Sound
from events import ABSENT_CONF, MIN_SIDE_S, MAX_SIDE_S, ONSET_GAP_S, START_CONF, Finder, Recordings
from measure import Listener
from scan import OUT, SR, TIMELINES, WORKERS, Run, Scanner

FOLDER = OUT / "overlay"
STRETCH_S = 16.0
PER_SPECIES = 12
LEVELS_DB = (-15.0, -7.5, 0.0, 7.5)
MIXES = 240


class Calls:
    """Calls of one bird with the background removed and the natural gaps kept."""

    def __init__(self, species: int, pieces: list[tuple[float, np.ndarray]]):
        self.species = species
        self.pieces = pieces

    def track(self, rng: np.random.Generator) -> np.ndarray:
        out = np.zeros(int(STRETCH_S * SR), np.float32)
        starts = np.array([t for t, _ in self.pieces])
        period = max(starts[-1] + len(self.pieces[-1][1]) / SR + (np.median(np.diff(starts)) if len(starts) > 1 else 5.0), 1.0)
        for lap in np.arange(0, STRETCH_S, period):
            for t, piece in self.pieces:
                a = int((lap + t) * SR)
                if a + len(piece) < len(out):
                    out[a:a + len(piece)] += piece
        return out


class SoundCollector:
    def __init__(self):
        self.finder = Finder()
        self.listener = Listener()
        self.range = RangeModel()
        self.people = Recordings()

    def collect(self, kind: str, limit: int) -> list[Calls]:
        wanted = self.finder.species.raptor if kind == "raptor" else self.finder.species.songbird
        used = {e["id"] for e in json.loads((OUT / "candidates.json").read_text()) if e["kind"] == "raptor"}
        found, per_species = [], {}
        paths = sorted(TIMELINES.glob("r*.npz"), key=lambda p: int(p.stem[1:]))
        np.random.default_rng(321).shuffle(paths)
        for path in paths:
            rid = int(path.stem[1:])
            if rid in used or len(found) >= limit:
                continue
            line = np.load(path)
            hit = wanted[line["species"]] & (line["confidence"] >= 0.7)
            crow = set(line["window"][self.finder.species.corvus[line["species"]]]) | set(
                line["faint_window"][self.finder.species.corvus[line["faint_species"]]])
            hit = [(w, s) for w, s in zip(line["window"][hit], line["species"][hit])
                   if not crow & set(range(w - 1, w + 2)) and per_species.get(s, 0) < PER_SPECIES]
            place = self.people.place(rid)
            if not hit or place is None or not self.range.expects(int(hit[0][1]), *place):
                continue
            calls = self.isolate(rid, float(line["start"][hit[0][0]]), int(hit[0][1]), kind)
            if calls:
                found.append(calls)
                per_species[calls.species] = per_species.get(calls.species, 0) + 1
        return found

    def isolate(self, rid: int, t0: float, species: int, kind: str) -> Calls | None:
        audio = Scanner.decode(self.people.path(rid))
        end = min(t0 + STRETCH_S, len(audio) / SR - 0.2)
        sound = Sound(audio, t0, end, margin=0.2)
        owl = "Owl" in self.finder.species.common[species]
        gate = Gate(band=(150, 1500) if owl else (800, 9000), under_top_db=15, spacing_s=0.1)
        wanted = self.listener.newcomers(kind, species)
        pieces = []
        for row in EventFinder(gate)(sound, (t0, end), [(t0, end)]):
            corvus, new, _ = self.listener.judge(sound, row[0], row[1], wanted)
            if new >= 0.3 and corvus < 0.1:
                pieces.append((row[0], sound.cut(row[0], row[1])))
        if not pieces:
            return None
        first = pieces[0][0]
        return Calls(species, [(t - first, p) for t, p in pieces])


class Mixer:
    """One mixture: insert at a random time, find the onset as usual, count as usual."""

    listener: Listener | None = None
    calls: dict[str, list[Calls]] = {}

    @classmethod
    def start(cls):
        cls.listener = Listener()
        for kind in ("raptor", "placebo"):
            saved = np.load(FOLDER / f"sounds_{kind}.npz", allow_pickle=True)
            cls.calls[kind] = [Calls(int(s), list(p)) for s, p in zip(saved["species"], saved["pieces"])]

    @classmethod
    def mix(cls, task: dict) -> dict:
        rng = np.random.default_rng(task["seed"])
        clean = Scanner.decode(task["path"]).copy()
        duration = len(clean) / SR
        at = rng.uniform(MIN_SIDE_S + 1, duration - MIN_SIDE_S - ONSET_GAP_S - 4)
        calls = cls.calls[task["kind"]][rng.integers(len(cls.calls[task["kind"]]))]
        track = calls.track(rng)
        scale = cls.level(clean, at) - cls.peak(track) + task["level"]
        if not np.isfinite(scale):
            return {**task, "outcome": "no reference level"}
        mixed = clean.copy()
        a, n = int(at * SR), min(len(track), len(clean) - int(at * SR))
        mixed[a:a + n] += track[:n] * 10 ** (scale / 20)
        newcomers = cls.listener.newcomers(task["kind"], calls.species)
        onset = cls.onset(mixed, at, newcomers)
        if onset is None:
            return {**task, "outcome": "not detected"}
        side = min(MAX_SIDE_S, onset, duration - onset - ONSET_GAP_S)
        if side < MIN_SIDE_S:
            return {**task, "outcome": "too near an end"}
        before, after = (onset - side, onset), (onset + ONSET_GAP_S, onset + ONSET_GAP_S + side)
        result = {**task, "outcome": "ok", "species": calls.species, "inserted": at, "onset": onset, "side": side}
        for name, audio in (("mixed", mixed), ("clean", clean)):
            heard = cls.listener.hear(audio, before, after, newcomers)
            result[name] = {band: rows.round(4).tolist() for band, rows in heard.items()}
        return result

    @staticmethod
    def peak(audio: np.ndarray) -> float:
        hop = SR // 100
        power = np.mean(audio[:len(audio) // hop * hop].reshape(-1, hop) ** 2, axis=1)
        return float(10 * np.log10(np.percentile(power[power > 0], 95)))

    @classmethod
    def level(cls, audio: np.ndarray, at: float) -> float:
        piece = audio[int(max(0, at - MAX_SIDE_S) * SR):int(at * SR)]
        return cls.peak(piece) if np.any(piece) else float("nan")

    @classmethod
    def onset(cls, audio: np.ndarray, at: float, newcomers: np.ndarray) -> float | None:
        first, scores = max(0, int((at - 3) / 1.5)), []
        for w in range(first, first + 14):
            piece = audio[int(w * 1.5 * SR):int((w * 1.5 + 3) * SR)]
            if len(piece) < 3 * SR:
                break
            scores.append((w, cls.listener.net(piece)[0][newcomers].max()))
        window = np.array([w for w, s in scores if s >= ABSENT_CONF])
        conf = np.array([s for _, s in scores if s >= ABSENT_CONF])
        if not (conf >= START_CONF).any():
            return None
        onset = Finder.onset(window, conf)
        return None if onset is None else onset * 1.5


def sounds():
    FOLDER.mkdir(parents=True, exist_ok=True)
    collector = SoundCollector()
    for kind, limit in (("raptor", 80), ("placebo", 80)):
        calls = collector.collect(kind, limit)
        pieces = np.empty(len(calls), object)
        for i, c in enumerate(calls):
            pieces[i] = c.pieces
        np.savez(FOLDER / f"sounds_{kind}.npz", species=np.array([c.species for c in calls]), pieces=pieces)
        names = [collector.finder.species.common[c.species] for c in calls]
        print(kind, len(calls), sorted({n: names.count(n) for n in names}.items(), key=lambda x: -x[1]))


def mixtures(half: int):
    people, species = Recordings(), Finder().species
    base = []
    for path in TIMELINES.glob("r*.npz"):
        rid = int(path.stem[1:])
        line = np.load(path)
        if (people.slug(rid) == "eurasian-jackdaw" or int(people.person(rid), 16) % 2 != half
                or not 30 <= line["duration_s"] <= 300 or species.any_raptor[line["species"]].any()):
            continue
        crow = species.corvus[line["species"]] & (line["confidence"] >= 0.5)
        if len(np.unique(line["window"][crow])) >= 0.3 * len(line["start"]):
            base.append((people.person(rid), rid))
    rng = np.random.default_rng(321 + half)
    chosen = [base[i] for i in rng.permutation(len(base))]
    seen, unique = set(), []
    for who, rid in chosen:
        if who not in seen:
            seen.add(who)
            unique.append(rid)
    print(len(base), "recordings", len(unique), "people")
    tasks = [{"seed": 10_000 * half + i, "id": unique[i % len(unique)], "path": people.path(unique[i % len(unique)]),
              "kind": ("raptor", "placebo")[i % 2], "level": LEVELS_DB[(i // 2) % len(LEVELS_DB)]}
             for i in range(MIXES)]
    run, results = Run(f"0321 overlays half {half}", ["mix"]), []
    with run.stage("mix") as stage, ProcessPoolExecutor(WORKERS, initializer=Mixer.start) as pool:
        for done, future in enumerate(as_completed([pool.submit(Mixer.mix, t) for t in tasks]), 1):
            results.append(future.result())
            stage.update(done, len(tasks))
    (FOLDER / f"mix_{half}.json").write_text(json.dumps(sorted(results, key=lambda r: r["seed"])))


if __name__ == "__main__":
    sounds() if sys.argv[1] == "sounds" else mixtures(int(sys.argv[2]))
