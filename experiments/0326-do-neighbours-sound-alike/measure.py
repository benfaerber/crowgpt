"""Measure each excerpt and its borrowed-call twins, or embed them with `--embed`."""

import contextlib
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
import soxr
from calls import FPS, HOP, NAMES, SR, CallFinder, CallMeter, Loudness
from catalogue import OUT, ROOT, Catalogue, kilometres
from extract import CLIPS, PARTS

sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
from crowgpt.progress import Run

TWINS = 3
FAR_KM = 500
EMBEDDED_CALLS = 3
BATCH = 120
WORKERS = 3
MEASURED = OUT / "measured"
EMBEDDED = OUT / "embedded"
BANDS = np.geomspace(120, 7800, 19)


def load(rid, kind):
    y, rate = sf.read(CLIPS / f"{rid}.{kind}.flac", dtype="float32")
    assert rate == SR
    return y


class Excerpt:
    """A stretch of sound and the frames where its wanted calls peak."""

    SLACK = 4

    def __init__(self, y, peaks, finder):
        self.y = y
        self.loudness = Loudness(y)
        found = finder.find(self.loudness)
        self.calls = [
            c
            for c in found
            if c.isolated
            and any(c.start - self.SLACK <= p < c.stop + self.SLACK for p in peaks)
        ]

    @property
    def usable(self):
        return len(self.calls) > 0

    @property
    def level(self):
        return float(np.median([c.level for c in self.calls]))

    @property
    def snr(self):
        return float(np.median([c.snr for c in self.calls]))

    def measures(self, meter):
        onsets = np.array([c.start for c in self.calls])
        return np.stack([meter.measure(self.y, c, onsets) for c in self.calls])

    def only_calls(self):
        """The calls with everything between them silenced."""
        mask = np.zeros(len(self.y), dtype="f4")
        taper = np.hanning(2 * 5 * HOP)
        for c in self.calls:
            a, b = max(0, c.start - 5) * HOP, min(len(mask), (c.stop + 10) * HOP)
            window = np.ones(b - a)
            window[: 5 * HOP] = taper[: 5 * HOP]
            window[-5 * HOP :] = taper[5 * HOP :]
            mask[a:b] = np.maximum(mask[a:b], window)
        return self.y * mask


class Borrower:
    """Puts a stranger's calls into this recording's own quiet gaps."""

    def __init__(self, finder):
        self.finder = finder

    def mix(self, donor, bed, level):
        calls = donor.only_calls() * 10 ** ((level - donor.level) / 20)
        ground = np.tile(bed, int(np.ceil(len(calls) / len(bed))))[: len(calls)]
        return Excerpt(calls + ground, [c.peak for c in donor.calls], self.finder)


class Embedder:
    """BirdNET on one sound at a time, cut out and centred in silence."""

    RATE = 48000

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
            self.model = Analyzer()
        self.crow = next(
            i for i, s in enumerate(self.model.labels) if s.endswith("_American Crow")
        )
        self.net = self.model.interpreter
        self.net.resize_tensor_input(
            self.model.input_layer_index, [1, 3 * self.RATE], strict=False
        )
        self.net.allocate_tensors()

    def _forward(self, frame):
        self.net.set_tensor(self.model.input_layer_index, frame[None])
        self.net.invoke()
        vector = self.net.get_tensor(self.model.output_layer_index - 1)[0].copy()
        logit = self.net.get_tensor(self.model.output_layer_index)[0, self.crow]
        return vector, float(1 / (1 + np.exp(-np.clip(logit, -15, 15))))

    def embed(self, piece):
        edge = min(len(piece) // 4, 2 * HOP)
        fade = np.ones(len(piece))
        fade[:edge] = np.linspace(0, 1, edge)
        fade[-edge:] = fade[:edge][::-1]
        wave = soxr.resample(piece * fade, SR, self.RATE)
        wave *= 0.05 / (np.sqrt(np.mean(wave**2)) + 1e-9)
        frame = np.zeros(3 * self.RATE, dtype="f4")
        at = (len(frame) - len(wave)) // 2
        frame[at : at + len(wave)] = wave
        return self._forward(frame)

    @staticmethod
    def spans(excerpt):
        best = sorted(excerpt.calls, key=lambda c: -c.snr)[:EMBEDDED_CALLS]
        return [(max(0, c.start - 2) * HOP, (c.stop + 5) * HOP) for c in best]

    def calls(self, excerpt):
        rows = [self.embed(excerpt.y[a:b]) for a, b in self.spans(excerpt)]
        return np.mean([v for v, _ in rows], 0), float(np.median([p for _, p in rows]))

    def gaps(self, excerpt, bed, rng):
        rows = []
        for a, b in self.spans(excerpt):
            at = rng.integers(0, len(bed) - (b - a))
            rows.append(self.embed(bed[at : at + b - a]))
        return np.mean([v for v, _ in rows], 0), float(np.median([p for _, p in rows]))


class Recorder:
    def __init__(self):
        self.finder, self.meter = CallFinder(), CallMeter()
        self.borrower = Borrower(self.finder)

    def excerpt(self, job):
        return Excerpt(load(job["id"], "calls"), job["peaks"], self.finder)

    def twin(self, donor, bed, level):
        lender = self.excerpt(donor)
        if not lender.usable:
            return None, None
        twin = self.borrower.mix(lender, bed, level)
        return (lender, twin) if twin.usable else (None, None)

    def process(self, job):
        excerpt = self.excerpt(job)
        if not excerpt.usable:
            return {"id": job["id"], "refused": "calls lost on second pass"}
        bed = load(job["id"], "bed")
        item = {
            "id": job["id"],
            "refused": None,
            "measures": excerpt.measures(self.meter),
            "snr": excerpt.snr,
            "bed": self._spectrum(bed),
            "twins": [],
        }
        for donor in job["donors"]:
            lender, twin = self.twin(donor, bed, excerpt.level)
            if twin is None:
                continue
            item["twins"].append(
                {
                    "donor": donor["id"],
                    "measures": twin.measures(self.meter),
                    "truth": lender.measures(self.meter),
                    "snr": twin.snr,
                }
            )
        return item

    @staticmethod
    def _spectrum(bed):
        power = Loudness(bed).power.mean(0)
        hz = np.arange(len(power)) * SR / Loudness.WINDOW
        bands = [
            power[(hz >= a) & (hz < b)].mean() if ((hz >= a) & (hz < b)).any() else np.nan
            for a, b in zip(BANDS[:-1], BANDS[1:])
        ]
        return 10 * np.log10(np.array(bands) + 1e-12)


class EmbeddingRecorder(Recorder):
    """The same calls as BirdNET hears them, with gaps and borrowed calls."""

    def __init__(self):
        super().__init__()
        self.embedder = Embedder()

    def process(self, job):
        excerpt = self.excerpt(job)
        if not excerpt.usable:
            return {"id": job["id"], "refused": "calls lost on second pass"}
        bed = load(job["id"], "bed")
        item = {"id": job["id"], "refused": None}
        item["calls"], item["crow"] = self.embedder.calls(excerpt)
        rng = np.random.default_rng(job["id"])
        item["gaps"], item["gap_crow"] = self.embedder.gaps(excerpt, bed, rng)
        _, twin = self.twin(job["donors"][0], bed, excerpt.level)
        item["borrowed"] = None if twin is None else self.embedder.calls(twin)[0]
        return item


RECORDER = None


def start(kind):
    global RECORDER
    RECORDER = kind()


def process(job):
    return RECORDER.process(job)


def extracted():
    rows = [r for p in sorted(PARTS.glob("*.pkl")) for r in pickle.loads(p.read_bytes())]
    return {r["id"]: r for r in rows}


def jobs():
    cut = {i: r for i, r in extracted().items() if r["refused"] is None}
    recordings = [r for r in Catalogue().recordings if r.id in cut]
    rng = np.random.default_rng(326)
    out = []
    for archive in "ABC":
        group = [r for r in recordings if r.archive == archive]
        lat = np.array([r.lat for r in group])
        lng = np.array([r.lng for r in group])
        for i, r in enumerate(group):
            away = np.flatnonzero(kilometres(lat[i], lng[i], lat, lng) > FAR_KM)
            donors = rng.choice(away, TWINS, replace=False)
            out.append(
                {
                    "id": r.id,
                    "peaks": cut[r.id]["peaks"],
                    "donors": [
                        {"id": group[j].id, "peaks": cut[group[j].id]["peaks"]}
                        for j in donors
                    ],
                }
            )
    return out


def stored(folder):
    rows = [r for p in sorted(folder.glob("*.pkl")) for r in pickle.loads(p.read_bytes())]
    return {r["id"]: r for r in rows if r["refused"] is None}


def main(embed):
    folder, kind = (EMBEDDED, EmbeddingRecorder) if embed else (MEASURED, Recorder)
    title = f"0326 neighbours: {'embed' if embed else 'measure'} calls"
    folder.mkdir(exist_ok=True)
    todo = jobs()
    batches = [todo[i : i + BATCH] for i in range(0, len(todo), BATCH)]
    with (
        Run(title, ["work"]).stage("work") as stage,
        ProcessPoolExecutor(WORKERS, initializer=start, initargs=(kind,)) as pool,
    ):
        for n, batch in enumerate(batches, 1):
            target = folder / f"{batch[0]['id']}.pkl"
            if not target.exists():
                rows = list(pool.map(process, batch, chunksize=4))
                scratch = target.with_suffix(".tmp")
                scratch.write_bytes(pickle.dumps(rows))
                scratch.replace(target)
            stage.update(min(n * BATCH, len(todo)), len(todo))


if __name__ == "__main__":
    main("--embed" in sys.argv)
