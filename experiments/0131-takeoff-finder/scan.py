"""Runs the finder over every steady clip in 0129's index.

    data/venvs/video-index/bin/python experiments/0131-takeoff-finder/scan.py
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

from finder import DATA_DIR, OUT_DIR, REPO, Boxes, EventFinder, Rules
from prompts import PromptBank
from tracks import ClipIndex, Tracker

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SURVEY = DATA_DIR / "experiments" / "0129-dense-video-index" / "survey.json"
EDGE_S = 3.0


class ClipScan:
    """One steady clip: its events, or when it has none, one moment on a
    bird that the finder says stayed put."""

    def __init__(self):
        self.finder = EventFinder(PromptBank())

    def clip(self, row: dict) -> dict:
        index = ClipIndex.of(row["key"])
        events = [asdict(event) for event in self.finder.events(index)
                  if EDGE_S <= event.t <= row["seconds"] - EDGE_S]
        found = {"key": row["key"], "uploader": row["uploader"], "seconds": row["seconds"],
                 "most_birds": row["most_birds"], "events": events, "decoy": None}
        if not events:
            found["decoy"] = self._decoy(index, row)
        return found

    def _decoy(self, index: ClipIndex, row: dict) -> dict | None:
        rules = self.finder.rules
        tracks = [track for track in Tracker(rules.track_score, rules.still_looks).tracks(index)
                  if Boxes.size(track.boxes[len(track.boxes) // 2]) >= rules.smallest]
        if not tracks:
            return None
        longest = max(tracks, key=lambda track: len(track.frames))
        times = [frame / index.fps for frame in longest.frames]
        usable = [t for t in times if EDGE_S <= t <= row["seconds"] - EDGE_S and times[0] + 1 <= t <= times[-1] - 1]
        if not usable:
            return None
        t = random.Random(f"0131:{row['key']}").choice(usable)
        first, last = (t - EventFinder.TRAIL_S) * index.fps, (t + EventFinder.TRAIL_S) * index.fps
        trail = [[frame / index.fps, *(round(float(edge), 4) for edge in box)]
                 for frame, box in zip(longest.frames, longest.boxes) if first <= frame <= last]
        return {"kind": "decoy", "t": round(t, 1), "trail": trail}


class Scan:
    PATH = OUT_DIR / "events.json"

    def __init__(self, clips: list[dict]):
        self.clips = clips

    @classmethod
    def load(cls) -> "Scan":
        return cls(json.loads(cls.PATH.read_text()))

    def summary(self) -> dict:
        kinds = Counter(event["kind"] for clip in self.clips for event in clip["events"])
        with_events = [clip for clip in self.clips if clip["events"]]
        return {"rules": asdict(Rules()), "steady_clips": len(self.clips), "clips_with_events": len(with_events),
                "uploaders_with_events": len({clip["uploader"] for clip in with_events}),
                "takeoffs": kinds["takeoff"], "landings": kinds["landing"],
                "clips_with_a_decoy": sum(1 for clip in self.clips if clip["decoy"])}


_scan = None


def _clip(row: dict) -> dict:
    global _scan
    _scan = _scan or ClipScan()
    return _scan.clip(row)


def main():
    steady = [row for row in json.loads(SURVEY.read_text()) if row["steady"] and row["birds_seen"]]
    run = Run("0131 — take-off finder over the steady clips", stages=["scan"])
    found = []
    with run.stage("scan") as stage, ProcessPoolExecutor(24) as pool:
        stage.update(0, total=len(steady))
        for clip in pool.map(_clip, steady, chunksize=8):
            found.append(clip)
            if len(found) % 100 == 0 or len(found) == len(steady):
                stage.update(len(found), total=len(steady))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    Scan.PATH.write_text(json.dumps(found) + "\n")
    print(json.dumps(Scan(found).summary(), indent=1))


if __name__ == "__main__":
    main()
