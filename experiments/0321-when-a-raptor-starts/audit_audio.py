"""Audit of 0321: new measurements from the audio. The scoring is in audit.py.

    PY=pipelines/representation/.venv-birdnet/bin/python; D=experiments/0321-when-a-raptor-starts
    $PY $D/audit_audio.py recount    every event again, with a gate low enough to keep quiet caws
    $PY $D/audit_audio.py inject     half the caws after a mixed-in raptor really removed
    $PY $D/audit_audio.py always     a bird calling from the first second, found when the crows let it be
    $PY $D/audit_audio.py random     an onset at a random time with no new bird

Writes audit/<command>.json beside the timelines.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from caws import EventFinder, Gate, Sound
from events import MAX_SIDE_S, MIN_SIDE_S, ONSET_GAP_S, Finder, Recordings
from overlay import FOLDER, Mixer
from scan import OUT, SR, TIMELINES, WORKERS, Run, Scanner

AUDIT = OUT / "audit"
QUIET = Gate(under_top_db=200.0)


class Bench:
    """Work shared by the four measurements, one instance per worker process."""

    listener = None

    @classmethod
    def start(cls):
        Mixer.start()
        cls.listener = Mixer.listener

    @classmethod
    def hear(cls, audio: np.ndarray, before, after, newcomers: np.ndarray) -> dict:
        """Judge every sound 8 dB over the quieter side, and keep what each gate would need."""
        sound = Sound(audio, before[0], after[1])
        env = sound.envelope(QUIET.band)
        sides = [env[sound.frame(a):sound.frame(b)] for a, b in (before, after)]
        floor, top = ([float(np.percentile(s, q)) for s in sides] for q in (15, 99.5))
        quieter = (before, after)[int(np.argmin(floor))]
        found = EventFinder(QUIET)(sound, quieter, [(before[0], after[1])])
        judged = [cls.listener.judge(sound, r[0], r[1], newcomers) for r in found]
        rows = np.hstack([found, np.array(judged).reshape(-1, 3)])
        return {"rows": rows.round(4).tolist(), "floor": floor, "top": top}

    @staticmethod
    def spans(onset: float, side: float):
        return (onset - side, onset), (onset + ONSET_GAP_S, onset + ONSET_GAP_S + side)

    @classmethod
    def recount(cls, event: dict) -> dict:
        newcomers = cls.listener.newcomers(event["kind"], event["species"])
        audio = Scanner.decode(event["path"])
        return {"id": event["id"], "kind": event["kind"],
                **cls.hear(audio, *cls.spans(event["onset"], event["side"]), newcomers)}

    @classmethod
    def inject(cls, mix: dict) -> dict:
        """Rebuild one mixture, with and without half of the later caws cut out of the crow track."""
        rng = np.random.default_rng(mix["seed"])
        clean = Scanner.decode(mix["path"]).copy()
        at = rng.uniform(MIN_SIDE_S + 1, len(clean) / SR - MIN_SIDE_S - ONSET_GAP_S - 4)
        calls = Mixer.calls[mix["kind"]][rng.integers(len(Mixer.calls[mix["kind"]]))]
        assert abs(at - mix["inserted"]) < 1e-6
        track = calls.track(rng)
        scale = Mixer.level(clean, at) - Mixer.peak(track) + mix["level"]
        before, after = cls.spans(mix["onset"], mix["side"])
        caws = [r for r in mix["clean"]["wide"] if r[5] >= 0.2 and after[0] <= r[2] < after[1]]
        order = rng.permutation(len(caws))
        removed = [caws[i] for i in order[:len(caws) // 2]]
        fewer = clean.copy()
        for row in removed:
            cls.erase(fewer, row[0] - 0.05, row[1] + 0.08, mix["clean"]["wide"])
        newcomers, out = cls.listener.newcomers(mix["kind"], calls.species), {}
        a, n = int(at * SR), min(len(track), len(clean) - int(at * SR))
        for name, audio in (("whole", clean), ("halved", fewer)):
            mixed = audio.copy()
            mixed[a:a + n] += track[:n] * 10 ** (scale / 20)
            heard = cls.listener.hear(mixed, before, after, newcomers)
            out[name] = {band: rows.round(4).tolist() for band, rows in heard.items()}
        return {k: mix[k] for k in ("seed", "id", "kind", "onset", "side")} | out | {
            "caws_after": len(caws), "removed": len(removed)}

    @staticmethod
    def erase(audio: np.ndarray, start: float, end: float, busy: list) -> None:
        """Cover one caw with the nearest stretch that holds no detected sound."""
        length, fade = int((end - start) * SR), int(0.01 * SR)
        for shift in np.arange(0.1, 12, 0.1):
            for at in (end + shift, start - shift - (end - start)):
                clear = at >= 0 and at + end - start <= len(audio) / SR and not any(
                    r[0] < at + end - start and r[1] > at for r in busy)
                if clear:
                    a, b = int(start * SR), int(at * SR)
                    patch, ramp = audio[b:b + length].copy(), np.ones(length, np.float32)
                    ramp[:fade], ramp[-fade:] = np.linspace(0, 1, fade), np.linspace(1, 0, fade)
                    audio[a:a + length] = audio[a:a + length] * (1 - ramp) + patch * ramp
                    return

    @classmethod
    def always(cls, task: dict) -> dict | None:
        rng = np.random.default_rng(task["seed"])
        audio = Scanner.decode(task["path"]).copy()
        calls = Mixer.calls[task["kind"]][rng.integers(len(Mixer.calls[task["kind"]]))]
        track = np.concatenate([calls.track(rng) for _ in range(int(len(audio) / SR // 16) + 1)])[:len(audio)]
        scale = Mixer.peak(audio) - Mixer.peak(track) + task["level"]
        if not np.isfinite(scale):
            return None
        audio += track * 10 ** (scale / 20)
        newcomers = cls.listener.newcomers(task["kind"], calls.species)
        onset = cls.first(audio, newcomers)
        return cls.finish(task, audio, onset, newcomers)

    @classmethod
    def first(cls, audio: np.ndarray, newcomers: np.ndarray) -> float | None:
        windows, scores = [], []
        for w in range(int((len(audio) / SR - 3) / 1.5) + 1):
            score = cls.listener.net(audio[int(w * 1.5 * SR):int((w * 1.5 + 3) * SR)])[0][newcomers].max()
            if score >= 0.2:
                windows.append(w)
                scores.append(score)
            if score >= 0.5:
                onset = Finder.onset(np.array(windows), np.array(scores))
                return None if onset is None else onset * 1.5
            if windows and w > windows[0] + 1:
                return None
        return None

    @classmethod
    def random(cls, task: dict) -> dict | None:
        rng = np.random.default_rng(task["seed"])
        audio = Scanner.decode(task["path"])
        last = int((len(audio) / SR - MIN_SIDE_S - ONSET_GAP_S) / 1.5)
        onset = 1.5 * rng.integers(6, last + 1) if last >= 6 else None
        return cls.finish(task, audio, onset, np.zeros(len(cls.listener.species.corvus), bool) | cls.listener.species.raptor)

    @classmethod
    def finish(cls, task: dict, audio: np.ndarray, onset: float | None, newcomers: np.ndarray) -> dict | None:
        if onset is None:
            return None
        side = min(MAX_SIDE_S, onset, len(audio) / SR - onset - ONSET_GAP_S)
        line = np.load(TIMELINES / f"r{task['id']}.npz")
        crow = cls.listener.species.corvus[line["species"]] & (line["confidence"] >= 0.5)
        starts = line["start"][line["window"][crow]]
        if side < MIN_SIDE_S or not ((starts >= onset - side) & (starts + 3 <= onset)).any():
            return None
        heard = cls.listener.hear(audio, *cls.spans(onset, side), newcomers)
        return {**task, "onset": onset, "side": side, "heard": {b: r.round(4).tolist() for b, r in heard.items()}}


class Tasks:
    @staticmethod
    def recount() -> list[dict]:
        return json.loads((OUT / "candidates.json").read_text())

    @staticmethod
    def inject() -> list[dict]:
        mixes = [m for h in (0, 1) for m in json.loads((FOLDER / f"mix_{h}.json").read_text())]
        return [m for m in mixes if m["outcome"] == "ok" and m["kind"] == "raptor"]

    @staticmethod
    def one_per_person(limit: int) -> list[dict]:
        people, seen, tasks = Recordings(), set(), []
        raptor = Finder().species.any_raptor
        paths = sorted(TIMELINES.glob("r*.npz"), key=lambda p: int(p.stem[1:]))
        for i in np.random.default_rng(99).permutation(len(paths)):
            rid = int(paths[i].stem[1:])
            who = people.person(rid)
            line = np.load(paths[i])
            if who in seen or people.slug(rid) == "eurasian-jackdaw" or not 21 <= line["duration_s"] <= 300 or raptor[line["species"]].any():
                continue
            seen.add(who)
            tasks.append({"id": rid, "who": who, "path": people.path(rid)})
            if len(tasks) == limit:
                break
        return tasks

    @classmethod
    def always(cls) -> list[dict]:
        base = cls.one_per_person(900)
        return [{**t, "seed": 70_000 + 10 * i + j, "kind": kind, "level": (-22.5, -15.0, -7.5)[i % 3]}
                for i, t in enumerate(base) for j, kind in enumerate(("raptor", "placebo"))]

    @classmethod
    def random(cls) -> list[dict]:
        return [{**t, "seed": 90_000 + i, "kind": "none"} for i, t in enumerate(cls.one_per_person(400))]


def main(command: str):
    AUDIT.mkdir(exist_ok=True)
    tasks, work, results = getattr(Tasks, command)(), getattr(Bench, command), []
    run = Run(f"0321 audit {command}", ["sounds"])
    with run.stage("sounds") as stage, ProcessPoolExecutor(WORKERS, initializer=Bench.start) as pool:
        for done, future in enumerate(as_completed([pool.submit(work, t) for t in tasks]), 1):
            if future.result() is not None:
                results.append(future.result())
            stage.update(done, len(tasks))
    (AUDIT / f"{command}.json").write_text(json.dumps(results))
    print(command, len(tasks), "tried", len(results), "kept")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        main(name)
