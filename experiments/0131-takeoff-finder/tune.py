"""How the finder does on 0130's 269 double-coded sheets, which is what its
settings were chosen on. Not a test: `validate.py` on fresh sheets is.

A sheet followed one bird, so a finder event counts for that sheet only when
the place it names overlaps a box the sheet drew.

    data/venvs/video-index/bin/python experiments/0131-takeoff-finder/tune.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import asdict

import numpy as np

from finder import DATA_DIR, HERE, REPO, Boxes, EventFinder, Rules
from prompts import PromptBank
from tracks import ClipIndex

sys.path.insert(0, str(REPO / "experiments" / "0130-takeoff-within-clip"))
from coding import Codings  # noqa: E402

EARLIER = REPO / "experiments" / "0130-takeoff-within-clip"
CANDIDATES = DATA_DIR / "experiments" / "0130-takeoff-within-clip" / "candidates.json"
LEAD_S, TAIL_S, CLOSE_S = 3.2, 3.2, 1.5


class Development:
    def __init__(self):
        self.sheets = Codings.load(EARLIER).sheets
        self.clips = {clip["key"]: clip for clip in json.loads(CANDIDATES.read_text())}
        self.finder = EventFinder(PromptBank())
        self.events = {key: self.finder.events(ClipIndex.of(key)) for key in {sheet.key for sheet in self.sheets}}

    def boxes(self, sheet) -> np.ndarray:
        clip = self.clips[sheet.key]
        moments = [clip["decoy"]] if sheet.kind == "decoy" else clip["events"]
        trail = next(m["trail"] for m in moments if m["kind"] == sheet.kind and abs(m["t"] - sheet.t) < 1e-6)
        return np.array(trail)[:, 1:]

    def on_sheet(self, sheet) -> list:
        boxes = self.boxes(sheet)
        return [event for event in self.events[sheet.key]
                if sheet.t - LEAD_S <= event.t <= sheet.t + TAIL_S
                and (Boxes.overlap(np.array(event.place), boxes) >= self.finder.rules.overlap).any()]

    @staticmethod
    def said(sheet) -> str:
        if sheet.verified:
            return "verified"
        if sheet.called_event:
            return "an event, not verified"
        return "unclear" if "unclear" in (sheet.a["event"], sheet.b["event"]) else "nothing"

    def table(self) -> dict:
        sheets, fired, found = Counter(), Counter(), 0
        for sheet in self.sheets:
            said, events = self.said(sheet), self.on_sheet(sheet)
            sheets[said] += 1
            fired[said] += bool(events)
            found += said == "verified" and any(
                event.kind == sheet.verified and abs(event.t - sheet.event_t) <= CLOSE_S for event in events)
        return {"rules": asdict(self.finder.rules),
                "sheets": dict(sheets), "sheets_the_finder_fires_on": dict(fired),
                "verified_events_found_at_the_right_moment": found}


if __name__ == "__main__":
    table = Development().table()
    (HERE / "development.json").write_text(json.dumps(table, indent=1) + "\n")
    print(json.dumps(table, indent=1))
