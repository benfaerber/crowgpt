"""Listen either side of moments.

`gate` hears every candidate at the index's time for it. For a candidate
arrival it writes down only the total number of calls around it and whether
that is enough; the split into before and after is not stored, so strips are
chosen and coded without anyone having seen it. Moments with no arrival are
the controls and are stored whole.

`events` hears the moments verified by eye, at the times read by eye, after
the marks are frozen.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/listen.py gate
    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/listen.py events
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from calls import BIRDNET_RATE, FEWEST_S, HOP_S, REACH_S, Ear, Library, count
from moments import HERE, OUT_DIR, WORKERS, Run

FEWEST_CALLS = 2
MUSIC = 0.1
CONTROL_CLIPS_ELSEWHERE = 700
SEED = 323

_ear = _library = None


def _start():
    global _ear, _library
    _ear, _library = Ear(), Library()


def reach_at(t: float, seconds: float) -> float:
    """The same whole number of window steps on both sides, nine seconds at most."""
    return min(REACH_S, HOP_S * np.floor((min(t, seconds - t) - 0.05) / HOP_S))


def hear(moment: dict) -> dict | None:
    reach = reach_at(moment["t"], moment["seconds"])
    if reach < FEWEST_S:
        return None
    sound = _library.sound(moment["key"], moment["t"] - reach, 2 * reach)
    if len(sound) < 2 * reach * BIRDNET_RATE - 4800 or not np.any(sound):
        return None
    sound = np.pad(sound, (0, max(0, int(2 * reach * BIRDNET_RATE) - len(sound))))
    heard = _ear.hear(sound, reach)
    return {**moment, **heard.row()}


def gate(moment: dict) -> tuple[dict, dict | None] | None:
    heard = hear(moment)
    if heard is None:
        return None
    total = sum(count(heard["calls"], heard["reach"]))
    row = {**moment, "calls_around": total, "passed": total >= FEWEST_CALLS,
           "person": max(w["person"] for w in heard["windows"])}
    return row, heard if moment["kind"] == "pretend" and row["passed"] else None


class Candidates:
    def __init__(self):
        self.library = Library()
        self.clips = json.loads((OUT_DIR / "moments.json").read_text())

    def moments(self) -> list[dict]:
        """Every candidate arrival and the quiet moments of the same clips,
        then one clip a person from the rest until there are enough."""
        clean = [clip for clip in self.clips if clip["moments"] and self.library.music_share(clip["key"]) <= MUSIC]
        with_arrival = [clip for clip in clean if any(m["kind"] == "arrival" for m in clip["moments"])]
        rest = [clip for clip in clean if not any(m["kind"] == "arrival" for m in clip["moments"])]
        random.Random(SEED).shuffle(rest)
        one_each = list({clip["uploader"]: clip for clip in rest}.values())[:CONTROL_CLIPS_ELSEWHERE]
        return [self._flat(clip, moment) for clip in with_arrival + one_each
                for moment in clip["moments"][:(None if clip in with_arrival else 2)]]

    @staticmethod
    def _flat(clip: dict, moment: dict) -> dict:
        kept = ("kind", "t", "entry", "before", "after", "size", "corvid")
        return {"key": clip["key"], "uploader": clip["uploader"], "seconds": clip["seconds"], **{k: moment[k] for k in kept}}


def _spread(work, moments: list[dict], title: str) -> list:
    run, found = Run(title, stages=["listen"]), []
    with run.stage("listen") as stage, ProcessPoolExecutor(WORKERS, initializer=_start) as pool:
        stage.update(0, total=len(moments))
        for done, row in enumerate(pool.map(work, moments, chunksize=4), start=1):
            found += [row] if row else []
            if done % 25 == 0 or done == len(moments):
                stage.update(done, total=len(moments))
    return found


def run_gate():
    pairs = _spread(gate, Candidates().moments(), "0323 — calls around candidate moments")
    rows = [row for row, _ in pairs]
    (OUT_DIR / "gate.json").write_text(json.dumps(rows) + "\n")
    (OUT_DIR / "controls.json").write_text(json.dumps([heard for _, heard in pairs if heard]) + "\n")
    for kind in ("arrival", "pretend"):
        passed = [row for row in rows if row["kind"] == kind and row["passed"]]
        print(kind, sum(row["kind"] == kind for row in rows), "heard,", len(passed), "with calls,",
              len({row["key"] for row in passed}), "clips,", len({row["uploader"] for row in passed}), "uploaders",
              dict(Counter(row["entry"] for row in passed)))


def run_events():
    library = Library()
    events = [event for event in json.loads((HERE / "events.json").read_text())
              if library.music_share(event["key"]) <= MUSIC]
    heard = _spread(hear, events, "0323 — calls around verified events")
    (OUT_DIR / "events-heard.json").write_text(json.dumps(heard) + "\n")
    print(len(heard), "of", len(events), "events heard")


if __name__ == "__main__":
    {"gate": run_gate, "events": run_events}[sys.argv[1]]()
