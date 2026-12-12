"""Fresh contact sheets for the finder's events, in 0130's format, so the
same blind coding can say how many are real.

    data/venvs/video-index/bin/python experiments/0131-takeoff-finder/sheets.py
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

from finder import OUT_DIR, REPO
from scan import Scan

EARLIER = REPO / "experiments" / "0130-takeoff-within-clip"
sys.path.insert(0, str(EARLIER))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402
from sheets import Heard, Renderer  # noqa: E402

SEED = 131
SAMPLE = {"takeoff": 60, "landing": 40}
PER_UPLOADER = 2
MOST_DECOYS = 50


@dataclass
class Sheet:
    sheet: str
    key: str
    uploader: str
    kind: str
    t: float
    most_birds: int
    group: str


class Selection:
    """Every event with a caw on both sides, a random sample of the rest from
    clips 0130 never drew a sheet from, and decoys from clips with no event."""

    def __init__(self, scan: Scan, heard: Heard):
        self.scan = scan
        self.heard = heard
        self.shuffle = random.Random(SEED)
        self.coded_before = {row["key"] for row in json.loads((EARLIER / "sheet_key.json").read_text())}

    def sheets(self) -> list[tuple[Sheet, list]]:
        chosen = self._heard()
        for kind, most in SAMPLE.items():
            chosen += self._sample(kind, most)
        chosen += self._decoys()
        self.shuffle.shuffle(chosen)
        return [(Sheet(f"T{number:03d}", clip["key"], clip["uploader"], moment["kind"], moment["t"],
                       clip["most_birds"], group), moment["trail"])
                for number, (clip, moment, group) in enumerate(chosen, start=1)]

    def _events(self):
        for clip in sorted(self.scan.clips, key=lambda clip: clip["key"]):
            for event in clip["events"]:
                yield clip, event, self.heard.either_side(clip["key"], event["t"])

    def _heard(self) -> list:
        return [(clip, event, "heard") for clip, event, heard in self._events() if heard]

    def _sample(self, kind: str, most: int) -> list:
        pool = [(clip, event, "sample") for clip, event, heard in self._events()
                if event["kind"] == kind and not heard and clip["key"] not in self.coded_before]
        self.shuffle.shuffle(pool)
        per_uploader, chosen = Counter(), []
        for clip, event, group in pool:
            if per_uploader[clip["uploader"]] < PER_UPLOADER and len(chosen) < most:
                per_uploader[clip["uploader"]] += 1
                chosen.append((clip, event, group))
        return chosen

    def _decoys(self) -> list:
        pool = [clip for clip in sorted(self.scan.clips, key=lambda clip: clip["key"])
                if clip["decoy"] and clip["key"] not in self.coded_before]
        self.shuffle.shuffle(pool)
        seen, chosen = set(), []
        for clip in pool:
            if clip["uploader"] not in seen and len(chosen) < MOST_DECOYS:
                seen.add(clip["uploader"])
                chosen.append((clip, clip["decoy"], "decoy"))
        return chosen


def main():
    chosen = Selection(Scan.load(), Heard()).sheets()
    folder = OUT_DIR / "sheets"
    folder.mkdir(parents=True, exist_ok=True)
    renderer = Renderer(folder)
    run = Run("0131 — contact sheets for the finder's events", stages=["render"])
    with run.stage("render") as stage, ThreadPoolExecutor(16) as pool:
        stage.update(0, total=len(chosen))
        for done, _ in enumerate(pool.map(lambda pair: renderer.render(*pair), chosen), start=1):
            if done % 20 == 0 or done == len(chosen):
                stage.update(done, total=len(chosen))
    (OUT_DIR / "sheet_key.json").write_text(json.dumps([asdict(sheet) for sheet, _ in chosen], indent=1) + "\n")
    print(dict(Counter((sheet.group, sheet.kind) for sheet, _ in chosen)))


if __name__ == "__main__":
    main()
