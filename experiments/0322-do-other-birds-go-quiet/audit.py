"""Audit from the cached moments. Shares no code with run.py or activity.py.

    crowgpt/.venv/bin/python experiments/0322-do-other-birds-go-quiet/audit.py

Writes audit.json. Loads moments_<half>.joblib through a stand-in class.
"""

from __future__ import annotations

import json
import os
import sys
import types
from collections import defaultdict
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import joblib
import numpy as np
from scipy.signal import fftconvolve

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "experiments"
CACHE, TIMELINES = DATA / HERE.name, DATA / "0321-when-a-raptor-starts" / "timelines"
GUARD, SIDE = 0.3, 6.0
KEYS = [(side, k) for side in ("before", "after") for k in (0, 1, 2)]


class Moment:
    pass


sys.modules["moments"] = types.ModuleType("moments")
sys.modules["moments"].Moment = Moment


class View:
    """One cached moment with the plan's rules applied again."""

    def __init__(self, raw: Moment):
        self.raw, self.rid, self.who, self.kind = raw, raw.rid, raw.who, raw.kind
        self.status = self.sound_status()
        self.best = max([v for k in KEYS if k in raw.windows for v in raw.windows[k]["songbirds"].values()], default=0.0)

    def sound_status(self) -> str:
        raw = self.raw
        if any(k not in raw.windows for k in KEYS):
            return "end"
        if raw.facts["joined"] or abs(raw.facts["floor_after"][0] - raw.facts["floor_before"][0]) > 6:
            return "audio"
        judged = raw.caws[raw.caws[:, 5] >= 0.2]
        start, end, peak = judged[:, 0], judged[:, 1], judged[:, 2]
        first, last = raw.on - GUARD, raw.off + GUARD
        stray = ((start < first) & (end > first - SIDE)) | ((end > last) & (start < last + SIDE))
        if stray.any() or max(raw.windows[k]["corvus"] for k in KEYS) >= 0.1:
            return "crow"
        inside = ((peak >= first) & (peak <= last)).any()
        return "clean" if inside == (raw.kind == "bout") else "caw"

    @property
    def kept(self) -> bool:
        return self.status == "clean" and self.best >= 0.25

    @property
    def songless(self) -> bool:
        return self.status == "clean" and self.best == 0.0

    def notes(self, side: str, span: float = SIDE) -> float:
        return self.raw.song[side, span]["notes"]

    @property
    def change(self) -> float:
        return contrast(self.notes("before"), self.notes("after"))


def contrast(before: float, after: float) -> float:
    return (after - before) / (after + before) if after + before > 0 else np.nan


class People:
    """Person means, resampled whole."""

    def __init__(self, draws: int = 10_000, seed: int = 9322):
        self.draws, self.rng = draws, np.random.default_rng(seed)

    @staticmethod
    def means(rows: list, value) -> dict[str, float]:
        out = defaultdict(list)
        for r in rows:
            v = value(r)
            if np.isfinite(v):
                out[r.who].append(v)
        return {w: float(np.mean(v)) for w, v in out.items()}

    def gap(self, a: dict, b: dict | None = None) -> dict:
        names = sorted(set(a) | set(b or {}))
        x = np.array([a.get(n, np.nan) for n in names])
        y = np.array([b.get(n, np.nan) for n in names]) if b is not None else None
        boot = np.empty(self.draws)
        for i in range(self.draws):
            pick = self.rng.integers(0, len(names), len(names))
            boot[i] = np.nanmean(x[pick]) - (np.nanmean(y[pick]) if b is not None else 0.0)
        value = np.nanmean(x) - (np.nanmean(y) if b is not None else 0.0)
        tail = min((boot <= 0).mean(), (boot >= 0).mean())
        return {"value": round(float(value), 4), "interval": [round(float(v), 4) for v in np.percentile(boot, [2.5, 97.5])],
                "p": round(float(min(1, 2 * tail)), 4), "se": round(float(boot.std()), 4),
                "people": [len(a), len(b)] if b is not None else len(a)}


class Twins:
    """Recordings that hold the same 15 s of sound, from the coarse level tracks."""

    PIECE = 300

    def __init__(self, views: list[View], band: int):
        self.first = {}
        for v in views:
            self.first.setdefault(v.rid, v)
        self.ids = sorted(self.first)
        self.tracks = [np.load(TIMELINES / f"r{r}.npz")["frame_db"][:, band].astype(float) for r in self.ids]

    def pairs(self, limit: float) -> list[tuple[int, int, float]]:
        n, found = self.PIECE, []
        size = max(map(len, self.tracks))
        for i, rid in enumerate(self.ids):
            track = self.tracks[i]
            at = int(np.clip((self.first[rid].raw.on - 7) * 20, 0, max(0, len(track) - n)))
            piece = track[at:at + n]
            if len(piece) < n or piece.std() == 0:
                continue
            piece = (piece - piece.mean()) / np.linalg.norm(piece - piece.mean())
            for j, other in enumerate(self.tracks):
                if j == i or len(other) < n:
                    continue
                total, square = np.r_[0, np.cumsum(other)], np.r_[0, np.cumsum(other ** 2)]
                power = square[n:] - square[:-n] - (total[n:] - total[:-n]) ** 2 / n
                r = fftconvolve(other, piece[::-1], "valid") / np.sqrt(np.maximum(power, 1e-3 * n))
                if r.max() > limit:
                    found.append((rid, self.ids[j], float(r.max())))
        return found


class Audit:
    def __init__(self, half: str):
        self.half, self.people = half, People()
        self.views = [View(m) for m in joblib.load(CACHE / f"moments_{half}.joblib")]
        self.twins = self.find_twins()
        dropped = {max(a, b) for a, b, r in self.twins if r > 0.95 and self.owner(a) != self.owner(b)}
        self.views = [v for v in self.views if v.rid not in dropped]
        self.dropped = len(dropped)

    def find_twins(self) -> list:
        path = CACHE / f"audit_twins_{self.half}.json"
        if not path.exists():
            path.write_text(json.dumps(Twins([v for v in self.views if v.kept], 2).pairs(0.8)))
        return json.loads(path.read_text())

    def owner(self, rid: int) -> str:
        return next(v.who for v in self.views if v.rid == rid)

    def rows(self, kind: str, flag: str = "kept") -> list[View]:
        return [v for v in self.views if v.kind == kind and getattr(v, flag)]

    def difference(self, value, flag: str = "kept", keep=lambda v: True) -> dict:
        return self.people.gap(*(self.people.means([v for v in self.rows(k, flag) if keep(v)], value) for k in ("bout", "free")))

    def level(self, rows: list[View]) -> dict:
        return {side: round(float(np.mean(list(self.people.means(rows, lambda v: v.notes(side)).values()))), 3)
                for side in ("before", "after")} | {"moments": len(rows), "people": len({v.who for v in rows})}

    def songbird_only_hush(self, rounds: int = 200) -> dict:
        """After-notes swapped for those of a songless moment of the same person, kept bouts only."""
        pool = defaultdict(list)
        for v in self.views:
            if v.songless:
                pool[v.who].append(v.notes("after"))
        rows = [v for v in self.rows("bout") if v.who in pool]
        rng, shifts = np.random.default_rng(1), defaultdict(list)
        for v in rows:
            fake = [contrast(v.notes("before"), x) for x in rng.choice(pool[v.who], rounds)]
            if np.isfinite(v.change) and np.isfinite(fake).any():
                shifts[v.who].append(np.nanmean(fake) - v.change)
        return self.people.gap({w: float(np.mean(s)) for w, s in shifts.items()}) | {"bouts": len(rows)}

    def named_seconds(self) -> dict:
        """Notes in the 3 s next to the gap, by whether BirdNET names a songbird in exactly those 3 s, within a recording."""
        out = {}
        for label, low, high in (("0.25 or more", 0.25, 2), ("0.5 or more", 0.5, 2)):
            table = defaultdict(lambda: ([], []))
            for v in self.views:
                if v.status != "clean":
                    continue
                for side in ("before", "after"):
                    best = max(v.raw.windows[side, 0]["songbirds"].values(), default=0.0)
                    if best == 0 or low <= best < high:
                        table[v.rid][int(best > 0)].append(v.notes(side, 3.0))
            both = {r: (np.mean(a), np.mean(b)) for r, (a, b) in table.items() if a and b}
            who = {v.rid: v.who for v in self.views}
            per = defaultdict(list)
            for r, pair in both.items():
                per[who[r]].append(pair)
            m = np.array([np.mean(p, 0) for p in per.values()])
            pick = self.people.rng.integers(0, len(m), (5000, len(m)))
            boot = m[pick].mean(1)
            out[label] = {"without": round(float(m[:, 0].mean()), 3), "with": round(float(m[:, 1].mean()), 3), "people": len(m),
                          "share_left": round(float(m[:, 0].mean() / m[:, 1].mean()), 3),
                          "share_left_interval": np.percentile(boot[:, 0] / boot[:, 1], [2.5, 97.5]).round(3).tolist()}
        return out

    def report(self) -> dict:
        strong = lambda v: v.best >= 0.5  # noqa: E731
        return {
            "kept": {k: len(self.rows(k)) for k in ("bout", "free")}, "copies_dropped": self.dropped,
            "near_copies_0.9_to_0.95": len({tuple(sorted((a, b))) for a, b, r in self.twins if 0.9 < r <= 0.95}),
            "primary": self.difference(lambda v: v.change), "at_bouts": self.people.gap(self.people.means(self.rows("bout"), lambda v: v.change)),
            "at_call_free": self.people.gap(self.people.means(self.rows("free"), lambda v: v.change)),
            "songless_placebo": self.difference(lambda v: v.change, "songless"),
            "strong_songbird": self.difference(lambda v: v.change, keep=strong),
            "notes_per_second": {f"{k} {f}": self.level(self.rows(k, f)) for k in ("bout", "free") for f in ("kept", "songless")},
            "notes_where_songbird_named": self.named_seconds(), "songbird_only_hush": self.songbird_only_hush()}


if __name__ == "__main__":
    report = {half: Audit(half).report() for half in ("test", "development")}
    (HERE / "audit.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
