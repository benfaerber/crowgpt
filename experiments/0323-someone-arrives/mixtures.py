"""Does the counter hold up when a second bird is mixed in? Excerpts with no
arrival get another recordist's calls, or another recordist's crow-free
background, added after the moment, so what was there is known.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/mixtures.py
"""

from __future__ import annotations

import json
import random
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from calls import BIRDNET_RATE, REACH_S, Band, ClipLevelCounter, Ear, Library, WindowLevelCounter, count
from moments import HERE, OUT_DIR, WORKERS, Run

SEED = 323
DRAWN, HOSTS = 900, 120
LEVELS_DB = {"calls": (-6, 0, 6), "background": (-18, -12, -6)}
COUNTERS = {"clip level": ClipLevelCounter, "window level": WindowLevelCounter}
SAME_CALL_S = 0.08

_ear = _library = None


def _start():
    global _ear, _library
    _ear, _library = Ear(), Library()


def _listen(moment: dict) -> tuple[np.ndarray, list[dict], dict]:
    sound = _library.sound(moment["key"], moment["t"] - REACH_S, 2 * REACH_S)
    if len(sound) < 2 * REACH_S * BIRDNET_RATE - 100 or not np.any(sound):
        raise ValueError("short or silent")
    return (sound, *_count_both(sound))


def _count_both(sound: np.ndarray) -> tuple[list[dict], dict]:
    windows = _ear.windows(sound, REACH_S)
    return windows, {name: _ear.calls(sound, REACH_S, windows, counter(), features=False)
                     for name, counter in COUNTERS.items()}


def screen(moment: dict) -> dict | None:
    try:
        _, windows, calls = _listen(moment)
    except ValueError:
        return None
    return {**moment, "crow": max(w["crow"] for w in windows), "calls": calls}


def mix(task: tuple[dict, dict, dict]) -> list[dict]:
    """Every layer at every level on one host, scored by both counters."""
    host, guest, quiet = task
    sound, other, still = (_library.sound(m["key"], m["t"] - REACH_S, 2 * REACH_S) for m in task)
    middle = int(REACH_S * BIRDNET_RATE)
    size = min(len(sound), len(other), len(still), 2 * middle)
    loud, guest_loud = (_after_db(m["calls"]["clip level"]) for m in (host, guest))
    rows = []
    for layer, extra, extra_db in (("calls", other, guest_loud), ("background", still, _crow_band_db(still[middle:size]))):
        for level in LEVELS_DB[layer]:
            mixed = sound.copy()
            mixed[middle:size] += extra[middle:size] * 10 ** ((level + loud - extra_db) / 20)
            _, heard = _count_both(mixed / max(1.0, np.abs(mixed).max()))
            rows += [_row(name, layer, level, host, guest, heard[name]) for name in COUNTERS]
    return rows


def _row(counter: str, layer: str, level: int, host: dict, guest: dict, heard: list[dict]) -> dict:
    alone = host["calls"][counter]
    before, after = count(alone, REACH_S)
    mixed_before, mixed_after = count(heard, REACH_S)
    onsets = np.array([c["onset"] for c in heard])
    kept = [bool(len(onsets)) and bool(np.abs(onsets - c["onset"]).min() <= SAME_CALL_S) for c in alone if c["onset"] > 0.5]
    return {"counter": counter, "layer": layer, "level_db": level, "before": before, "after": after,
            "added": count(guest["calls"][counter], REACH_S)[1] if layer == "calls" else 0,
            "mixed_before": mixed_before, "mixed_after": mixed_after, "kept": float(np.mean(kept)) if kept else None}


def _after_db(calls: list[dict]) -> float:
    return float(np.median([c["db"] for c in calls if c["onset"] > 0]))


def _crow_band_db(sound: np.ndarray) -> float:
    return float(np.median(Band(sound, BIRDNET_RATE).db))


def index(before: float, after: float) -> float:
    return (after - before) / (after + before) if after + before else 0.0


def summary(rows: list[dict]) -> list[dict]:
    table = []
    for counter in COUNTERS:
        for layer in ("calls", "background"):
            for level in LEVELS_DB[layer]:
                of = [r for r in rows if (r["counter"], r["layer"], r["level_db"]) == (counter, layer, level)]
                table.append({
                    "counter": counter, "layer": layer, "level_db": level, "pairs": len(of),
                    "host_calls_kept": round(float(np.mean([r["kept"] for r in of if r["kept"] is not None])), 3),
                    "found_of_all": round(sum(r["mixed_after"] for r in of) / sum(r["after"] + r["added"] for r in of), 3),
                    "fewer_than_alone": round(float(np.mean([r["mixed_after"] < r["after"] for r in of])), 3),
                    "shift_alone": round(float(np.mean([index(r["before"], r["after"]) for r in of])), 3),
                    "shift_true": round(float(np.mean([index(r["before"], r["after"] + r["added"]) for r in of])), 3),
                    "shift_found": round(float(np.mean([index(r["mixed_before"], r["mixed_after"]) for r in of])), 3)})
    return table


def main():
    draw = random.Random(SEED)
    library = Library()
    pool_of = [{"key": clip["key"], "uploader": clip["uploader"], "t": m["t"]}
               for clip in json.loads((OUT_DIR / "moments.json").read_text())
               for m in clip["moments"] if m["kind"] == "pretend" and m["t"] >= REACH_S + 0.1
               and m["t"] <= clip["seconds"] - REACH_S - 0.1]
    draw.shuffle(pool_of)
    one_each = list({m["uploader"]: m for m in pool_of}.values())
    one_each = [m for m in one_each if library.music_share(m["key"]) <= 0.1][:DRAWN]
    run = Run("0323 — counter on known mixtures", stages=["screen", "mix"])
    with ProcessPoolExecutor(WORKERS, initializer=_start) as pool:
        with run.stage("screen") as stage:
            screened = []
            for done, row in enumerate(pool.map(screen, one_each, chunksize=4), start=1):
                screened += [row] if row else []
                if done % 25 == 0 or done == len(one_each):
                    stage.update(done, total=len(one_each))
        (OUT_DIR / "screened.json").write_text(json.dumps(screened) + "\n")
        quiet = [m for m in screened if m["crow"] < 0.05]
        sides = [(m, *count(m["calls"]["clip level"], REACH_S)) for m in screened]
        guests = [m for m, before, after in sides if after >= 2]
        hosts = [m for m, before, after in sides if after >= 2 and before >= 1][:HOSTS]
        tasks = [(host, next(g for g in guests[(n * 7 + 3) % len(guests):] + guests if g is not host), quiet[n % len(quiet)])
                 for n, host in enumerate(hosts)]
        print(len(screened), "screened", len(quiet), "crow-free", len(tasks), "mixtures")
        with run.stage("mix") as stage:
            rows = []
            for done, part in enumerate(pool.map(mix, tasks), start=1):
                rows += part
                if done % 10 == 0 or done == len(tasks):
                    stage.update(done, total=len(tasks))
    table = summary(rows)
    (OUT_DIR / "mixtures.json").write_text(json.dumps(rows) + "\n")
    (HERE / "mixtures-summary.json").write_text(json.dumps(table, indent=1) + "\n")
    for line in table:
        print(line)


if __name__ == "__main__":
    main()
