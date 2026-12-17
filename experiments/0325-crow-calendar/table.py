"""One row per recording: what its adult calls measured, and what the recording itself was like."""

from __future__ import annotations

import pickle
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from catalog import DATA, OUT, load
from measure import results

MEASURES = ("duration", "pitch", "harshness", "spacing", "calls_per_bout")
SCENE = ("rattle", "company")
NUISANCE = ("snr", "company", "log_seconds", "quiet_tonality", "quiet_centroid")
MIN_CALLS = 2
CHAIN_GAP = 0.85
FLANK = 1.2


@dataclass(frozen=True)
class Gate:
    """Which windows and which events count as a caw from an American Crow."""

    crow: float = 0.5
    other: float = 0.25
    rattle: float = 0.0
    rattle_like: float = 4.0
    duration: tuple = (60.0, 800.0)
    centroid: tuple = (1000.0, 2400.0)

    def windows(self, w: dict, begging_cut: float | None) -> np.ndarray:
        keep = (w["crow"] >= self.crow) & (w["rival"] < w["crow"]) & (w["other"] < self.other) & (w["rattle"] < self.rattle)
        return keep if begging_cut is None else keep & (w["begging"] < begging_cut)


class Recording:
    def __init__(self, row: dict, windows: dict, measured: dict, gate: Gate, begging_cut: float | None):
        self.row, self.windows, self.gate = row, windows, gate
        self.good = gate.windows(windows, begging_cut)
        self.quiet = measured["quiet"]
        c = {k: np.asarray(v) for k, v in measured["calls"].items()}
        self.calls = c
        self.count = len(c.get("start", ()))
        if self.count:
            middle = (c["start"] + c["end"]) / 2
            inside = (middle[:, None] >= windows["start"]) & (middle[:, None] < windows["start"] + 3)
            self.crow = ((inside & self.good).any(axis=1)
                         & (c["duration_ms"] >= gate.duration[0]) & (c["duration_ms"] <= gate.duration[1])
                         & (c["centroid_hz"] >= gate.centroid[0]) & (c["centroid_hz"] <= gate.centroid[1]))
        else:
            self.crow = np.zeros(0, bool)

    def bouts(self) -> list[np.ndarray]:
        c, seconds = self.calls, self.row["duration"]
        if not self.count:
            return []
        breaks = np.flatnonzero(c["start"][1:] - c["end"][:-1] >= CHAIN_GAP) + 1
        out = []
        for members in np.split(np.arange(self.count), breaks):
            first, last = members[0], members[-1]
            before = c["start"][first] - (c["end"][first - 1] if first else 0)
            after = (c["start"][last + 1] if last + 1 < self.count else min(seconds, 300)) - c["end"][last]
            levels = c["peak_db"][members]
            if self.crow[members].all() and min(before, after) >= FLANK and np.ptp(levels) <= 13:
                out.append(members)
        return out

    def values(self) -> dict | None:
        chosen = self.crow & self.calls.get("isolated", np.zeros(self.count, bool)).astype(bool)
        if chosen.sum() < MIN_CALLS or not self.quiet or np.median([q["centroid_hz"] for q in self.quiet]) < 1:
            return None
        c, bouts = self.calls, self.bouts()
        pitch = c["pitch_hz"][chosen]
        pitch = pitch[np.isfinite(pitch)]
        gaps = np.concatenate([np.diff(c["start"][b]) for b in bouts if len(b) > 1] or [np.zeros(0)])
        return {
            "n_calls": int(chosen.sum()), "n_bouts": len(bouts),
            "duration": float(np.log2(np.median(c["duration_ms"][chosen]))),
            "pitch": float(np.log2(np.median(pitch))) if len(pitch) >= MIN_CALLS else np.nan,
            "harshness": float(1 - np.median(c["tonality"][chosen])),
            "spacing": float(np.log2(np.median(gaps))) if len(gaps) else np.nan,
            "calls_per_bout": float(np.mean(np.log2([len(b) for b in bouts]))) if bouts else np.nan,
            "brightness": float(np.log2(np.median(c["centroid_hz"][chosen]))),
            "snr": float(min(np.median(c["snr"][chosen]), 45.0)),
            "company": float(self.windows["company"][self.good].mean()),
            "log_seconds": float(np.log2(min(self.row["duration"], 300))),
            "quiet_tonality": float(np.median([q["tonality"] for q in self.quiet])),
            "quiet_centroid": float(np.log2(np.median([q["centroid_hz"] for q in self.quiet]))),
        }


class Table:
    """Every recording in the catalog with its scores; `adult` rows also carry call measurements."""

    def __init__(self, gate: Gate = Gate()):
        self.gate = gate
        stored = pickle.loads((OUT / "windows.pkl").read_bytes())
        self.scores, self.cut = stored["scores"], stored["begging_cut"]
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        training = {tuple(t) for t in stored["begging_training"]}
        trained = {i for i, s, r in db.execute("SELECT id, source, source_ref FROM recordings WHERE slug = 'american-crow'")
                   if (s, str(r)) in training}
        everything = load()
        self.rows = [r for r in everything if r["id"] in self.scores and r["id"] not in trained]
        self.dropped_training = len(everything) - len(self.rows)
        self.measured = results()

    def scene(self) -> list[dict]:
        """Recording-level scores, with nothing screened out."""
        out = []
        for row in self.rows:
            w = self.scores[row["id"]]
            heard = w["crow"] >= self.gate.crow
            if not heard.any() and not (w["rattle"] > self.gate.rattle_like).any():
                continue
            begging, quiet = w["recording_begging"], w["quiet_begging"]
            out.append({**self._who(row), "begs": None if begging is None else float(begging >= self.cut),
                        "quiet_begs": None if quiet is None else float(quiet >= self.cut),
                        "calm_quiet_begs": None if None in (quiet, begging) or begging >= self.cut else float(quiet >= self.cut),
                        "rattle": float((w["rattle"] > self.gate.rattle_like).any()),
                        "company": float(w["company"][heard].mean()) if heard.any() else np.nan,
                        "log_seconds": float(np.log2(min(row["duration"], 300)))})
        return out

    @staticmethod
    def _who(row: dict) -> dict:
        return {k: row[k] for k in ("id", "archive", "half", "who", "date", "year", "aligned", "day", "stage",
                                    "lat", "lng", "phase", "after_sunrise", "age")} | {"seconds": row["duration"]}

    def adult(self, screened: bool = True) -> list[dict]:
        out = []
        for row in self.rows:
            measured = self.measured.get(row["id"])
            begging = self.scores[row["id"]]["recording_begging"]
            if measured is None or "error" in measured or (screened and (begging is None or begging >= self.cut)):
                continue
            values = Recording(row, self.scores[row["id"]], measured, self.gate, self.cut if screened else None).values()
            if values:
                out.append(self._who(row) | values)
        return out


def by_day(rows: list[dict], columns: tuple[str, ...]) -> list[dict]:
    """Average a person's recordings of one date, so a long outing counts once."""
    days = defaultdict(list)
    for row in rows:
        days[row["who"], row["date"], row.get("clock")].append(row)
    out = []
    for group in days.values():
        values = {c: np.array([np.nan if r[c] is None else r[c] for r in group], float) for c in columns}
        out.append({**group[0], "recordings": len(group),
                    **{c: float(np.nanmean(v)) if np.isfinite(v).any() else np.nan for c, v in values.items()}})
    return out
