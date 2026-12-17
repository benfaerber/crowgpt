"""The audit's work on sound: calls recounted with the BirdNET gate loosened,
the arrivals only the second reader accepted, and recordings posted twice.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/audit_sound.py
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import librosa
import numpy as np

import listen
from calls import BIRDNET_RATE, RATE, Band, ClipLevelCounter, Library
from moments import HERE, OUT_DIR, WORKERS

AUDIT_DIR = OUT_DIR / "audit"
GATES = {"as planned": 0.25, "loose": 0.05, "none": None}


class SecondReading:
    def __init__(self):
        rows = [line.split() for line in (HERE / "audit-marks.txt").read_text().splitlines()]
        self.marks = {r[0]: dict(zip(("answer", "t", "how", "before", "lure", "newcomer", "resident"), r[1:])) for r in rows}

    def arrivals_to_hear(self) -> list[dict]:
        library, found = Library(), []
        heard = {row["sheet"]: row["t"] for row in json.loads((OUT_DIR / "events-heard.json").read_text())}
        for row in json.loads((HERE / "labels.json").read_text())["arrivals"]:
            mark = self.marks[row["sheet"]]
            if mark["answer"] != "y" or library.music_share(row["key"]) > listen.MUSIC:
                continue
            t = round(float(mark["t"]) - 0.2, 2)
            if row["sheet"] not in heard or abs(heard[row["sheet"]] - t) > 0.45:
                found.append({k: row[k] for k in ("key", "uploader", "seconds", "kind", "sheet")} | {
                    "t": t, "how": mark["how"], "before": int(mark["before"]), "lure": mark["lure"] == "1"})
        return found


def recount(row: dict) -> tuple[str, float, dict]:
    reach = row["reach"]
    sound = Library().sound(row["key"], row["t"] - reach, 2 * reach)
    sound = np.pad(sound, (0, max(0, int(2 * reach * BIRDNET_RATE) - len(sound))))
    low = librosa.resample(sound, orig_sr=BIRDNET_RATE, target_sr=RATE).astype(np.float32)
    band, out = Band(low, RATE), {}
    for name, least in GATES.items():
        windows = [(0.0, 2 * reach)] if least is None else [
            (w["start"] + reach, w["end"] + reach) for w in row["windows"] if w["crow"] >= least]
        out[name] = [{"onset": round(a - reach, 3), "offset": round(b - reach, 3), "db": round(band.peak(a, b), 2)}
                     for a, b in (ClipLevelCounter().calls(low, band, windows) if windows else [])]
    return row["key"], row["t"], out


class Reposts:
    """Every pair of excerpts from different clips, lined up by waveform."""

    SECONDS, RATE, SIZE = 24, 4000, 2 ** 18

    @classmethod
    def wave(cls, row: dict) -> np.ndarray:
        sound = Library().sound(row["key"], max(0, row["t"] - cls.SECONDS / 2), cls.SECONDS, cls.RATE)
        spectrum = np.fft.rfft(sound - sound.mean(), cls.SIZE)
        return (spectrum / np.maximum(np.abs(spectrum), 1e-9)).astype(np.complex64)

    def closest(self, rows: list[dict]) -> list[dict]:
        with ProcessPoolExecutor(WORKERS) as pool:
            waves = list(pool.map(self.wave, rows, chunksize=8))
        found = []
        for i, row in enumerate(rows):
            for j in range(i + 1, len(rows)):
                if rows[j]["key"] != row["key"]:
                    peak = float(np.abs(np.fft.irfft(waves[i] * np.conj(waves[j]))).max())
                    found.append((peak, i, j))
        found.sort(reverse=True)
        return [{"peak": round(p, 4), "kinds": [rows[i]["kind"], rows[j]["kind"]],
                 "one_person": rows[i]["uploader"] == rows[j]["uploader"], "moments": [[rows[k]["key"], rows[k]["t"]] for k in (i, j)]}
                for p, i, j in found[:40]]


def main():
    AUDIT_DIR.mkdir(exist_ok=True)
    twins = json.loads((OUT_DIR / "duplicates.json").read_text())
    with ProcessPoolExecutor(WORKERS, initializer=listen._start) as pool:
        extra = [row for row in pool.map(listen.hear, SecondReading().arrivals_to_hear()) if row]
    (AUDIT_DIR / "extra.json").write_text(json.dumps(extra) + "\n")
    heard = json.loads((OUT_DIR / "events-heard.json").read_text())
    quiet = [row | {"uploader": twins["person"].get(row["uploader"], row["uploader"])}
             for row in json.loads((OUT_DIR / "controls.json").read_text()) if row["key"] not in twins["dropped"]]
    with ProcessPoolExecutor(WORKERS) as pool:
        (AUDIT_DIR / "recount.json").write_text(json.dumps(list(pool.map(recount, heard + extra + quiet, chunksize=4))) + "\n")
    (AUDIT_DIR / "reposts.json").write_text(json.dumps(Reposts().closest(heard + quiet), indent=1) + "\n")


if __name__ == "__main__":
    main()
