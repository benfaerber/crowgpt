"""Does the call finder get times right, and when does it miss an earlier call?

Real isolated calls are laid into call-free stretches of other clips at known
times and levels, alone and with a quieter call 1.5 s before them.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/mixtures.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from events import Rules, Soundtrack
from paths import HERE, WORKERS, load, manifest, save
from sounds import RATE, Ear, Level, decode

PLACED_AT = 6.0
LENGTH_S = 10
RISES_DB = (10, 15, 20, 30)
EARLIER_DB = (None, -5, -10, -15, -20)


class Bench:
    def __init__(self):
        self.ear = Ear()
        self.crow = Level(700, 4500)

    def try_one(self, call: np.ndarray, bed: np.ndarray, rise_db: float, earlier_db: float | None) -> dict:
        mix = bed.copy()
        level = self._level(bed)
        self._lay(mix, call, PLACED_AT, level + rise_db)
        if earlier_db is not None:
            self._lay(mix, call, PLACED_AT - 1.5, level + rise_db + earlier_db)
        track = Soundtrack(self.crow.of(mix), self.ear.windows(mix), Rules())
        found = [c.onset for c in track.isolated_calls()]
        hits = [onset for onset in found if abs(onset - PLACED_AT) < 0.25]
        return {"rise_db": rise_db, "earlier_db": earlier_db, "taken": bool(hits),
                "error_s": round(hits[0] - PLACED_AT, 3) if hits else None,
                "elsewhere": len(found) - len(hits)}

    def _level(self, sound: np.ndarray) -> float:
        return float(np.quantile(self.crow.of(sound), 0.95))

    def _lay(self, mix, call, at_s, peak_db):
        gain = 10 ** ((peak_db - float(self.crow.of(np.pad(call, 4800)).max())) / 20)
        first = int(at_s * RATE)
        mix[first:first + len(call)] += gain * call


_bench = None


def start():
    global _bench
    _bench = Bench()


def trial(job) -> list[dict]:
    caller, quiet, clips = job
    audio, bed = decode(clips[0]), decode(clips[1])
    first, last = (int(t * RATE) for t in (caller["call"]["onset"], caller["call"]["offset"] + 0.05))
    call = audio[first:last].copy()
    call[-480:] *= np.linspace(1, 0, 480, dtype=np.float32)
    begin = int((quiet["at"] - 3) * RATE)
    stretch = np.resize(bed[begin:begin + int(4.6 * RATE)], LENGTH_S * RATE)
    return [_bench.try_one(call, stretch, rise, earlier) for rise in RISES_DB for earlier in EARLIER_DB]


def main(pairs: int = 60):
    clips, moments = manifest(), load("moments.json")
    readings = load("calls.json")
    random = np.random.default_rng(320)
    calls = {m["uploader"]: m for m in moments if m["kind"] == "call" and m["call"]["rise_db"] >= 20
             and readings[m["id"]]["corvid_alone"] >= 0.5}
    beds = {m["uploader"]: m for m in moments if m["kind"] == "quiet"}
    callers, quiet = list(calls), [name for name in beds if name not in calls]
    jobs = [(calls[a], beds[b], (clips[calls[a]["clip"]]["audio"], clips[beds[b]["clip"]]["audio"]))
            for a, b in zip(random.permutation(callers)[:pairs], random.permutation(quiet)[:pairs])]
    with ProcessPoolExecutor(WORKERS, initializer=start) as pool:
        rows = [row for found in pool.map(trial, jobs) for row in found]
    table = []
    for rise in RISES_DB:
        for earlier in EARLIER_DB:
            cell = [row for row in rows if row["rise_db"] == rise and row["earlier_db"] == earlier]
            errors = [row["error_s"] for row in cell if row["taken"]]
            table.append({"rise_db": rise, "earlier_call_db": earlier, "trials": len(cell),
                          "called_isolated": round(np.mean([row["taken"] for row in cell]), 3),
                          "median_error_s": round(float(np.median(errors)), 3) if errors else None,
                          "worst_tenth_error_s": round(float(np.quantile(np.abs(errors), 0.9)), 3) if errors else None})
            print(table[-1])
    save("mixtures.json", table, HERE)


if __name__ == "__main__":
    main()
