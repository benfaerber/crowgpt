"""Cut one 20 s stretch of isolated calls and one bed of quiet gaps per recording."""

import hashlib
import pickle
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
import soxr
from calls import FPS, HOP, SR, CallFinder, Loudness
from catalogue import DATA, OUT, ROOT, Catalogue

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run

CLIPS = OUT / "clips"
PARTS = OUT / "parts"
LIMIT = 120
EXCERPT = 20 * FPS
BED = 10 * SR
MIN_CALLS = 1
MIN_SECONDS = 2
MIN_GAPS = 1.0
BATCH = 60
WORKERS = 3


class Detections:
    """BirdNET's corvid detections, already stored for the whole corpus."""

    SURE, RIVAL, FISH_CROW = 0.5, 0.1, 0.25

    def __init__(self):
        self.rows = defaultdict(list)
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        self.types = defaultdict(Counter)
        for rid, a, b, species, confidence, call_type in db.execute(
            """select recording_id, start_seconds, end_seconds, d.species, confidence,
               d.call_type
               from detections d join recordings r on r.id = d.recording_id
               where r.slug = 'american-crow'"""
        ):
            self.rows[rid].append((a, b, species, confidence))
            if species == "American Crow" and confidence >= self.SURE:
                self.types[rid][call_type] += 1
        db.close()

    def refusal(self, rid):
        rows = self.rows.get(rid, [])
        if not any(s == "American Crow" and c >= self.SURE for _, _, s, c in rows):
            return "no confident American Crow"
        if any(s == "Fish Crow" and c >= self.FISH_CROW for _, _, s, c in rows):
            return "Fish Crow present"
        return None

    def mostly_plain(self, rid):
        types = self.types[rid]
        return types["call"] > 0.5 * sum(types.values())

    def spans(self, rid):
        rows = self.rows[rid]
        rivals = [(a, b) for a, b, s, c in rows if s != "American Crow" and c >= self.RIVAL]
        return [
            (a, b)
            for a, b, s, c in rows
            if s == "American Crow" and c >= self.SURE and (a, b) not in rivals
        ]


def decode(path):
    try:
        with sf.SoundFile(path) as f:
            y = f.read(LIMIT * f.samplerate, dtype="float32", always_2d=True).mean(1)
            return soxr.resample(y, f.samplerate, SR)
    except (OSError, ValueError, RuntimeError):
        command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1"]
        command += ["-protocol_whitelist", "file,pipe", "-i", path, "-vn"]
        command += ["-t", str(LIMIT), "-ar", str(SR), "-ac", "1", "-f", "f32le", "pipe:1"]
        raw = subprocess.run(command, capture_output=True, timeout=90, check=True)
        return np.frombuffer(raw.stdout, dtype="<f4")


class Excerpter:
    def __init__(self):
        self.finder = CallFinder()

    def cut(self, job):
        try:
            y = decode(job["path"])
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            return {"id": job["id"], "refused": f"decode: {type(error).__name__}"}
        if len(y) < MIN_SECONDS * SR or not np.isfinite(y).all():
            return {"id": job["id"], "refused": "too short"}
        loudness = Loudness(y)
        item = {
            "id": job["id"],
            "sha": hashlib.sha256(y.tobytes()).hexdigest(),
            "trace": loudness.db[: len(y) // HOP].astype("f2"),
        }
        calls = self.finder.find(loudness)
        mine = [c for c in calls if c.isolated and self._named(c, job["spans"])]
        if len(mine) < MIN_CALLS:
            return item | {"refused": "no isolated call"}
        start = self._best_window(mine, len(loudness.db))
        kept = [c for c in mine if start <= c.start and c.stop <= start + EXCERPT]
        if len(kept) < MIN_CALLS:
            return item | {"refused": "no isolated call"}
        bed, gaps = self._bed(y, loudness, calls)
        if bed is None:
            return item | {"refused": "no quiet gaps"}
        excerpt = y[start * HOP : (start + EXCERPT) * HOP]
        self._save(job["id"], excerpt, bed)
        return item | {
            "refused": None,
            "seconds": len(y) / SR,
            "gap_seconds": gaps,
            "peaks": [c.peak - start for c in kept],
            "isolated": len(mine),
            "events": len(calls),
        }

    @staticmethod
    def _named(call, spans):
        return any(a * FPS <= call.peak < b * FPS for a, b in spans)

    @staticmethod
    def _best_window(calls, frames):
        starts = [max(0, min(c.start - 30, frames - EXCERPT)) for c in calls]
        count = [sum(s <= c.start and c.stop <= s + EXCERPT for c in calls) for s in starts]
        return starts[int(np.argmax(count))]

    @staticmethod
    def _bed(y, loudness, calls):
        quiet = loudness.db < loudness.floor + 6
        for c in calls:
            quiet[max(0, c.start - 10) : c.stop + 20] = False
        edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0]))
        runs = [(a, b) for a, b in edges.reshape(-1, 2) if b - a >= 30]
        total = sum(b - a for a, b in runs) / FPS
        if total < MIN_GAPS:
            return None, total
        fade = np.linspace(0, 1, HOP, dtype="f4")
        bed = np.zeros(0, dtype="f4")
        while len(bed) < BED:
            for a, b in runs:
                piece = y[a * HOP : b * HOP].copy()
                if len(bed):
                    piece[:HOP] = piece[:HOP] * fade + bed[-HOP:] * fade[::-1]
                    bed = bed[:-HOP]
                bed = np.r_[bed, piece]
                if len(bed) >= BED:
                    break
        return bed[:BED], total

    @staticmethod
    def _save(rid, excerpt, bed):
        gain = 0.9 / max(np.abs(excerpt).max(), np.abs(bed).max(), 1e-6)
        sf.write(CLIPS / f"{rid}.calls.flac", excerpt * gain, SR, subtype="PCM_24")
        sf.write(CLIPS / f"{rid}.bed.flac", bed * gain, SR, subtype="PCM_24")


WORKER = Excerpter()


def cut(job):
    return WORKER.cut(job)


def main():
    CLIPS.mkdir(parents=True, exist_ok=True)
    PARTS.mkdir(exist_ok=True)
    catalogue, detections = Catalogue(), Detections()
    refused = Counter(detections.refusal(r.id) for r in catalogue.recordings)
    print(dict(catalogue.dropped), dict(refused), flush=True)
    jobs = [
        {"id": r.id, "path": r.path, "spans": detections.spans(r.id)}
        for r in catalogue.recordings
        if detections.refusal(r.id) is None
    ]
    batches = [jobs[i : i + BATCH] for i in range(0, len(jobs), BATCH)]
    with (
        Run("0326 neighbours: cut calls", ["cut"]).stage("cut") as stage,
        ProcessPoolExecutor(WORKERS) as pool,
    ):
        for n, batch in enumerate(batches, 1):
            target = PARTS / f"{batch[0]['id']}.pkl"
            if not target.exists():
                rows = list(pool.map(cut, batch, chunksize=4))
                scratch = target.with_suffix(".tmp")
                scratch.write_bytes(pickle.dumps(rows))
                scratch.replace(target)
            stage.update(min(n * BATCH, len(jobs)), len(jobs))
    rows = [r for p in PARTS.glob("*.pkl") for r in pickle.loads(p.read_bytes())]
    print(Counter(r["refused"] for r in rows), flush=True)


if __name__ == "__main__":
    main()
