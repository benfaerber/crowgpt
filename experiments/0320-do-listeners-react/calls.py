"""A second, closer hearing of each chosen call: BirdNET on the call alone,
centred in silence, its call-type reading and the crowd reading around it.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/calls.py
"""

from __future__ import annotations

import contextlib
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import joblib
import numpy as np

from paths import DATA_DIR, REPO, WORKERS, load, manifest, save
from sounds import RATE, Ear, decode

warnings.filterwarnings("ignore")
sys.path.insert(0, str(REPO / "pipelines" / "training"))
CALL_TYPES = REPO / "pipelines" / "training" / "models" / "american-crow" / "calltype_clf.joblib"
CROWD = DATA_DIR / "experiments" / "0109-crow-count" / "count_head.joblib"


class CloseEar(Ear):
    PAD_S = 0.03

    def __init__(self):
        super().__init__()
        bundle = joblib.load(CALL_TYPES)
        self.call_type = bundle["model"]
        self.types = list(bundle["classes"])
        self.crowd = joblib.load(CROWD)

    def describe(self, audio: np.ndarray, call: dict) -> dict:
        alone = self._read(self._alone(audio, call))
        around = self._read(self._around(audio, call))
        return {
            "corvid_alone": alone["corvid"], "human_alone": alone["human"], "corvid_around": around["corvid"],
            "species": around["species"], "type_alone": alone["type"], "type_around": around["type"],
            "several": around["several"], "print": self._print(audio, call),
        }

    def _alone(self, audio, call) -> np.ndarray:
        first, last = (int(round(t * RATE)) for t in (call["onset"] - self.PAD_S, call["offset"] + self.PAD_S))
        piece = audio[max(0, first):last].copy()
        ramp = np.linspace(0, 1, int(0.01 * RATE), dtype=np.float32)
        piece[:len(ramp)] *= ramp
        piece[-len(ramp):] *= ramp[::-1]
        stage = np.zeros(3 * RATE, np.float32)
        start = (len(stage) - len(piece)) // 2
        stage[start:start + len(piece)] = piece
        return stage

    @staticmethod
    def _around(audio, call) -> np.ndarray:
        start = int(round(((call["onset"] + call["offset"]) / 2 - 1.5) * RATE))
        piece = audio[max(0, start):start + 3 * RATE]
        return np.pad(piece, (0, 3 * RATE - len(piece)))

    def _read(self, piece: np.ndarray) -> dict:
        from birdnetlib.main import RecordingBuffer

        with contextlib.redirect_stdout(self.silence), contextlib.redirect_stderr(self.silence):
            recording = RecordingBuffer(self.analyzer, piece, RATE, min_conf=0.01)
            recording.analyze()
            recording.extract_embeddings()
        picture = np.asarray(recording.embeddings[0]["embeddings"], np.float32)[None]
        heard = {1: 0.0, 2: 0.0, 3: 0.0}
        species = ("", 0.0)
        for found in recording.detections:
            column = self._column(found)
            heard[column] = max(heard[column], found["confidence"])
            if column == 1 and found["confidence"] > species[1]:
                species = (found["common_name"], found["confidence"])
        kinds = self.call_type.predict_proba(picture)[0]
        return {"corvid": round(heard[1], 3), "human": round(heard[2], 3), "species": species[0],
                "type": {name: round(float(p), 4) for name, p in zip(self.types, kinds)},
                "several": round(float(self.crowd.predict_proba(picture)[0, 1]), 4)}

    @staticmethod
    def _print(audio, call) -> list[float]:
        """A coarse spectrogram of the five seconds around the call, to catch reposts."""
        start = int((call["onset"] - 2) * RATE)
        piece = audio[max(0, start):start + 5 * RATE]
        piece = np.pad(piece, (0, 5 * RATE - len(piece)))[:5 * RATE].reshape(50, -1)
        power = np.abs(np.fft.rfft(piece * np.hanning(piece.shape[1]), axis=1)) ** 2
        edges = np.geomspace(300, 9000, 9) / (RATE / piece.shape[1])
        bands = [np.log(power[:, int(a):int(b)].mean(axis=1) + 1e-9) for a, b in zip(edges[:-1], edges[1:])]
        picture = np.array(bands)
        picture -= picture.mean(axis=1, keepdims=True)
        return np.round(picture / (np.linalg.norm(picture) + 1e-9), 4).ravel().tolist()


_ear = None


def start():
    global _ear
    _ear = CloseEar()


def describe(job) -> list[tuple[str, dict]]:
    path, moments = job
    audio = decode(path)
    return [(moment["id"], _ear.describe(audio, moment["call"])) for moment in moments]


def main():
    clips, jobs = manifest(), {}
    for moment in load("moments.json"):
        if moment["kind"] == "call":
            jobs.setdefault(moment["clip"], []).append(moment)
    with ProcessPoolExecutor(WORKERS, initializer=start) as pool:
        found = pool.map(describe, [(clips[key]["audio"], moments) for key, moments in jobs.items()])
        readings = {name: reading for rows in found for name, reading in rows}
    save("calls.json", readings)
    alone = np.array([reading["corvid_alone"] for reading in readings.values()])
    print(len(alone), "calls; heard alone as corvid at", np.round(np.quantile(alone, [.1, .25, .5, .75, .9]), 3))


if __name__ == "__main__":
    main()
