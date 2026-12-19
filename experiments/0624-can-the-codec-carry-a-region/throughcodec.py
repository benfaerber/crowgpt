"""The calls 0326 embedded, heard again by BirdNET after six treatments, one of them the generator's codec."""

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""

import pickle  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soxr  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))

from fingerprints import ROOT  # noqa: E402  isort: skip

from calls import HOP, SR, CallFinder  # noqa: E402
from measure import Embedder, Excerpt, extracted, load  # noqa: E402

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

OUT = ROOT / "data" / "experiments" / HERE.name
PARTS = OUT / "parts"
VERSIONS = ("again", "resampled", "codec", "frozen", "five", "envelope")
CODEC_RATE = 24000
BANDWIDTH = 6.0
CODEBOOKS = 8
LEARNED = 5
PAD = int(0.75 * SR)
EAST_DRAWN = 2000
SEED = 624
WORKERS = 4
THREADS = 2
BATCH = 60


class Treatments:
    """One stretch of sound six ways: as it is, resampled, through the codec three ways, and as shaped noise."""

    def __init__(self):
        import torch
        from crowgpt.codec import Codec, normalise

        torch.set_num_threads(THREADS)
        self.normalise = normalise
        self.finetuned = Codec(bandwidth=BANDWIDTH, device="cpu", keep=CODEBOOKS, decoder_state="finetuned")
        self.stock = Codec(bandwidth=BANDWIDTH, device="cpu", keep=CODEBOOKS)

    def of(self, stretch, rng):
        up = soxr.resample(stretch, SR, CODEC_RATE)
        codes = self.finetuned.encode(self.normalise(up))
        return {
            "again": stretch,
            "resampled": self._down(up, len(stretch)),
            "codec": self._down(self.finetuned.decode(codes)[0], len(stretch)),
            "frozen": self._down(self.stock.decode(codes)[0], len(stretch)),
            "five": self._down(self.finetuned.decode(codes[:, :LEARNED])[0], len(stretch)),
            "envelope": self.envelope(stretch, rng),
        }

    @staticmethod
    def _down(wave, length):
        down = soxr.resample(np.asarray(wave, "f8"), CODEC_RATE, SR)[:length]
        return np.pad(down, (0, length - len(down)))

    @staticmethod
    def envelope(stretch, rng):
        """Noise as loud as the stretch at each moment and nothing else of it."""
        window = np.hanning(2 * HOP + 1)
        level = np.sqrt(np.convolve(np.asarray(stretch, "f8") ** 2, window / window.sum(), mode="same"))
        return rng.standard_normal(len(stretch)) * level


class Listener:
    """BirdNET's fingerprint of a recording's best calls in each version, averaged as 0326 averaged them."""

    def __init__(self):
        self.finder, self.embedder, self.treatments = CallFinder(), Embedder(), Treatments()

    def hear(self, job):
        excerpt = Excerpt(load(job["id"], "calls"), job["peaks"], self.finder)
        if not excerpt.usable:
            return {"id": job["id"], "refused": "calls lost"}
        rng = np.random.default_rng(job["id"])
        rows = {version: [] for version in VERSIONS}
        for a, b in Embedder.spans(excerpt):
            start, stop = max(0, a - PAD), min(len(excerpt.y), b + PAD)
            for version, sound in self.treatments.of(excerpt.y[start:stop], rng).items():
                rows[version].append(self.embedder.embed(sound[a - start : b - start])[0])
        return {"id": job["id"], "refused": None, **{version: np.mean(rows[version], 0) for version in VERSIONS}}


LISTENER = None


def start():
    global LISTENER
    LISTENER = Listener()


def hear(job):
    return LISTENER.hear(job)


class Sample:
    """Every recording that is not from the East, and a fixed draw of the East's."""

    def __init__(self, side, drawn=EAST_DRAWN, seed=SEED):
        side = np.asarray(side)
        east = np.flatnonzero(side == "East")
        kept = np.random.default_rng(seed).choice(east, min(drawn, len(east)), replace=False)
        self.rows = np.sort(np.concatenate([np.flatnonzero(side != "East"), kept]))


class Versions:
    """Each version's fingerprints, lined up with the recordings and empty where a recording was not sampled."""

    def __init__(self, ids, rows):
        self.ids, self.rows = np.asarray(ids), rows
        self._listen()
        found = {r["id"]: r for p in sorted(PARTS.glob("*.pkl")) for r in pickle.loads(p.read_bytes())}
        self.lost = [int(self.ids[i]) for i in rows if found[self.ids[i]]["refused"]]
        self.heard = {}
        for version in VERSIONS:
            matrix = np.full((len(self.ids), 1024), np.nan)
            for i in rows:
                if not found[self.ids[i]]["refused"]:
                    matrix[i] = found[self.ids[i]][version]
            self.heard[version] = matrix

    def _listen(self):
        cut = extracted()
        todo = [{"id": self.ids[i].item(), "peaks": cut[self.ids[i]]["peaks"]} for i in self.rows]
        batches = [todo[i : i + BATCH] for i in range(0, len(todo), BATCH)]
        waiting = [b for b in batches if not (PARTS / f"{b[0]['id']}.pkl").exists()]
        if not waiting:
            return
        PARTS.mkdir(parents=True, exist_ok=True)
        with (
            Run("0624 calls through the codec", ["listen"]).stage("listen") as stage,
            ProcessPoolExecutor(WORKERS, initializer=start) as pool,
        ):
            done = len(batches) - len(waiting)
            stage.update(done * BATCH, len(todo))
            for batch in waiting:
                found = list(pool.map(hear, batch, chunksize=3))
                target = PARTS / f"{batch[0]['id']}.pkl"
                scratch = target.with_suffix(".tmp")
                scratch.write_bytes(pickle.dumps(found))
                scratch.replace(target)
                done += 1
                stage.update(min(done * BATCH, len(todo)), len(todo))


def main():
    from fingerprints import Heard

    clips = Heard()
    versions = Versions([r.id for r in clips.table.rows], Sample(clips.side).rows)
    print(len(versions.rows), "recordings heard six ways;", len(versions.lost), "lost their calls")


if __name__ == "__main__":
    main()
