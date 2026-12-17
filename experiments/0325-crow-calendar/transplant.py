"""Known-answer check: put the same calls into winter and spring (or dawn and midday) background and measure again."""

from __future__ import annotations

import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soxr

from calls import SR, CallMeter
from catalog import OUT, REPO
from measure import Audio
from table import NUISANCE, Gate, Recording, Table
from windows import BANK_RATE, WindowScorer

EXCERPTS = 300
BACKGROUNDS = 240
LENGTH_S = 9
WINDOW = 3 * BANK_RATE
PAIRS = {"season": ("winter", "breeding"), "hour": ("day", "dawn")}


class Excerpts:
    """Nine-second clips from development recordings: loud complete bouts, and stretches with no crow."""

    def __init__(self, table: Table, label):
        self.table, self.label = table, label
        self.rows = [r for r in table.rows if r["half"] == "development"]
        self.rng = np.random.default_rng(325)

    def bouts(self) -> list[dict]:
        out = []
        for row in self.rows:
            measured = self.table.measured.get(row["id"])
            if not measured or "error" in measured or row["duration"] < LENGTH_S:
                continue
            recording = Recording(row, self.table.scores[row["id"]], measured, self.table.gate, self.table.cut)
            for members in recording.bouts():
                c = recording.calls
                first, last = c["start"][members[0]], c["end"][members[-1]]
                if len(members) >= 2 and last - first <= 5 and 28 <= np.median(c["snr"][members]) <= 45:
                    out.append({"row": row, "from": first, "to": last})
                    break
        return [out[i] for i in self.rng.permutation(len(out))[:EXCERPTS]]

    def backgrounds(self, name: str) -> list[dict]:
        out = []
        for row in self.rows:
            if self.label(row) != name or row["duration"] < LENGTH_S:
                continue
            w = self.table.scores[row["id"]]
            silent = (w["corvid"] < 0.05) & (w["energy"] > -75)
            for i in range(len(silent) - 2):
                if silent[i:i + 3].all() and np.allclose(np.diff(w["start"][i:i + 3]), 3):
                    out.append({"row": row, "from": float(w["start"][i])})
                    break
        return [out[i] for i in self.rng.permutation(len(out))[:BACKGROUNDS]]


def band_floor(wave: np.ndarray) -> float:
    return float(np.median(CallMeter(wave).envelope.floor))


def clip(item: dict, start: float) -> np.ndarray:
    wave = Audio.read(item["row"]["path"], BANK_RATE)
    first = max(0, min(round(start * BANK_RATE), len(wave) - LENGTH_S * BANK_RATE))
    return np.array(wave[first:first + LENGTH_S * BANK_RATE], dtype=np.float32)


def source(item: dict) -> dict:
    """The bout alone, faded out to silence 150 ms either side."""
    centre = (item["from"] + item["to"]) / 2
    wave = clip(item, centre - LENGTH_S / 2)
    low = soxr.resample(wave, BANK_RATE, SR)
    calls = [c for c in CallMeter(low).calls() if c.snr >= 20]
    mask = np.zeros(len(wave), np.float32)
    for call in calls:
        a, b = int((call.start - 0.15) * BANK_RATE), int((call.end + 0.15) * BANK_RATE)
        mask[max(0, a):b] = 1
    ramp = int(0.04 * BANK_RATE)
    mask = np.convolve(mask, np.ones(ramp, np.float32) / ramp, mode="same")
    peak = float(np.median([c.peak_db for c in calls])) if calls else np.nan
    return {"who": item["row"]["who"], "wave": wave * mask, "peak": peak, "calls": len(calls)}


def background(item: dict) -> dict:
    wave = clip(item, item["from"])
    return {"who": item["row"]["who"], "wave": wave, "floor": band_floor(soxr.resample(wave, BANK_RATE, SR))}


STOCK: dict = {}


class Mixer:
    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        self.encoder, self.scorer, self.gate = Analyzer(), WindowScorer(), Gate()

    def measure(self, task: dict) -> dict | None:
        scale = 10 ** ((task["snr"] + task["floor"] - task["peak"]) / 20)
        wave = STOCK["bouts"][task["excerpt"]]["wave"] * scale + STOCK[task["pair"], task["side"]][task["ground"]]["wave"]
        wave = wave / max(1.0, float(np.abs(wave).max()))
        low = soxr.resample(wave, BANK_RATE, SR)
        meter = CallMeter(low)
        chunks = [wave[i:i + WINDOW] for i in range(0, len(wave) - WINDOW + 1, WINDOW)]
        x = np.stack([self.encoder._return_embeddings(c[None, :].astype(np.float32))[0].copy() for c in chunks])
        energy = np.array([10 * np.log10(np.mean(c ** 2) + 1e-12) for c in chunks])
        scores = self.scorer.score({"x": x, "start": np.arange(len(chunks)) * WINDOW, "energy": energy})
        measured = {"calls": meter.table(), "quiet": meter.quiet()}
        row = {"duration": len(low) / SR}
        values = Recording(row, scores, measured, self.gate, None).values()
        return {"pair": task["pair"], "side": task["side"], "excerpt": task["excerpt"], "who": task["who"],
                "snr_set": task["snr"], "values": values}


def _start() -> None:
    global MIXER
    MIXER = Mixer()


def _run(task: dict) -> dict | None:
    return MIXER.measure(task)


def main(table: Table, label_for: dict, snr: dict, workers: int = 1) -> list[dict]:
    """`snr[side]` holds the levels seen in real recordings of that side, resampled here."""
    target = OUT / "transplant.pkl"
    if target.exists():
        return pickle.loads(target.read_bytes())
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    rng, tasks = np.random.default_rng(3), []
    run = Run("0325 crow calendar transplant", ["excerpts", "mix"])
    with run.stage("excerpts") as stage, ProcessPoolExecutor(workers) as pool:
        finder = Excerpts(table, label_for["season"])
        bouts = [s for s in pool.map(source, finder.bouts(), chunksize=4) if s["calls"] >= 2]
        STOCK["bouts"] = bouts
        stage.update(1, 5)
        for done, (pair, sides) in enumerate(PAIRS.items(), 1):
            finder.label = label_for[pair]
            for side in sides:
                grounds = STOCK[pair, side] = list(pool.map(background, finder.backgrounds(side), chunksize=4))
                order = rng.integers(0, len(grounds), len(bouts))
                quantile = np.random.default_rng(7).random(len(bouts))
                for i, bout in enumerate(bouts):
                    ground = grounds[order[i]]
                    for mode, level in (("equal", np.quantile(snr["all"], quantile[i])),
                                        ("observed", np.quantile(snr[side], quantile[i]))):
                        tasks.append({"pair": pair, "side": side, "excerpt": i, "who": bout["who"], "snr": float(level),
                                      "mode": mode, "peak": bout["peak"], "ground": int(order[i]),
                                      "floor": ground["floor"]})
            stage.update(1 + 2 * done, 5)
    with run.stage("mix") as stage, ProcessPoolExecutor(workers, initializer=_start) as pool:
        out = []
        for done, (task, result) in enumerate(zip(tasks, pool.map(_run, tasks, chunksize=8)), 1):
            out.append(result | {"mode": task["mode"]})
            if done % 100 == 0 or done == len(tasks):
                stage.update(done, len(tasks))
    partial = target.with_suffix(f".{os.getpid()}.tmp")
    partial.write_bytes(pickle.dumps(out, protocol=5))
    partial.replace(target)
    return out


class Bias:
    """How far each measure moves when only the background changes, raw and after the same nuisance adjustment."""

    def __init__(self, mixes: list[dict], units, contrasts: dict):
        self.mixes, self.units, self.contrasts = mixes, units, contrasts

    def _pairs(self, pair: str, mode: str) -> list[tuple[dict, dict]]:
        low, high = PAIRS[pair]
        kept = {(m["side"], m["excerpt"]): m["values"] for m in self.mixes if m["pair"] == pair and m["mode"] == mode}
        return [(kept[low, e], kept[high, e]) for s, e in kept if s == low and kept[low, e] and kept.get((high, e))]

    def report(self) -> dict:
        out = {}
        for pair, sides in PAIRS.items():
            out[pair] = {}
            for mode in ("equal", "observed"):
                pairs = self._pairs(pair, mode)
                made = {s: [m for m in self.mixes if (m["pair"], m["side"], m["mode"]) == (pair, s, mode)] for s in sides}
                block = {"excerpts": len(pairs),
                         "recovered": {s: float(np.mean([m["values"] is not None for m in v])) for s, v in made.items()}}
                for measure in self.contrasts[pair].measures:
                    fitted = self.contrasts[pair].fit(measure).coefficients()[1:1 + len(NUISANCE)]
                    raw = np.array([(b[measure] - a[measure]) / self.units.scale[measure] for a, b in pairs])
                    shift = np.array([[b[n] - a[n] for n in NUISANCE] for a, b in pairs])
                    block[measure] = {"raw": self._mean(raw), "adjusted": self._mean(raw - shift @ fitted)}
                out[pair][mode] = block
        return out

    @staticmethod
    def _mean(x: np.ndarray) -> dict:
        x = x[np.isfinite(x)]
        half = 1.96 * x.std(ddof=1) / np.sqrt(len(x))
        return {"bias": float(x.mean()), "ci95": [float(x.mean() - half), float(x.mean() + half)], "n": len(x)}
