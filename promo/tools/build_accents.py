#!/usr/bin/env python3
"""Generate the map and chart data for the promo site's Accents page.

Draws on three experiments and repeats none of their analysis:

- 0331 for the map itself: pitch at each hexagon read off the borderless map
  (the description that predicted left-out places best), and the voice each
  hexagon falls in when the calls cut that map in three.
- 0326's audit for the region table: how people's pitch is spread in each of
  the six regions, and the West-East gap.
- 0331's outside check for the Xeno-canto replication.

The prose on the page quotes a handful of these through stats.json, where they
are typed by hand like every other measurement. This script checks each of
them against the experiments' own result files and fails if one has drifted.

    crowgpt/.venv/bin/python promo/tools/build_accents.py

Writes promo/src/accents.json, which is bundled: no audio, no recording ids,
nothing finer than a 105 km hexagon. Hexagons that fall in no state or province
(Bermuda's crows, on their own in the Atlantic) are left off the map.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
VOICES = REPO / "experiments" / "0331-regional-voices"
GAP = REPO / "experiments" / "0326-do-neighbours-sound-alike" / "audit" / "gap.json"
STATS = REPO / "promo" / "stats.json"
OUT = REPO / "promo" / "src" / "accents.json"
sys.path.insert(0, str(VOICES))

from hexvoices import PITCH, Albers, Recordings, side_of  # noqa: E402
from outlines import Outlines  # noqa: E402
from rivals import Smooth  # noqa: E402

import outlines  # noqa: E402

BOX = (-3050, -2200, 2960, 1560)
HEX_KM = 105
REACH_KM = 300
OUTLINE_KM = 7.0
VOICE = {0: "coast", 1: "west", 2: "east"}
REGIONS = [
    ("California", "west"),
    ("Interior West", "west"),
    ("Midwest", "east"),
    ("South", "east"),
    ("Northeast", "east"),
    ("Pacific Northwest", "coast"),
]


class Hexagons:
    """Every hexagon with enough people: its pitch on the borderless map, its voice, its place."""

    def __init__(self):
        self.recordings = Recordings()
        self.voices = self.recordings.voices()
        self.cut = json.loads((VOICES / "map-smoothed-3.json").read_text())
        self.middle = float(np.nanmean(self.recordings.raw[:, PITCH]))
        self.spread = float(self.voices.spread[PITCH])

    def rows(self):
        centres = np.array([[h["x"], -h["y"]] for h in self.cut["hexagons"]], float)
        level = Smooth(self.voices).predict(centres, REACH_KM)[:, PITCH] * self.spread
        cells = [tuple(c) for c in self.recordings.cell]
        left, top, right, bottom = (edge + inset for edge, inset in zip(BOX, (HEX_KM, HEX_KM, -HEX_KM, -HEX_KM)))
        out = []
        for h, semitones in zip(self.cut["hexagons"], level):
            here = [i for i, c in enumerate(cells) if c == (h["q"], h["r"])]
            states = Counter(s for s in self.recordings.state[here] if s)
            if not (left < h["x"] < right and top < h["y"] < bottom) or not states:
                continue
            out.append(
                {
                    "x": h["x"],
                    "y": h["y"],
                    "hz": round(float(440 * 2 ** ((self.middle + semitones) / 12))),
                    "shift": round(float(semitones), 2),
                    "people": h["people"],
                    "voice": VOICE[h["group"]],
                    "place": " / ".join(s for s, _ in states.most_common(2)),
                }
            )
        return out


class Regions:
    """0326's audited table of how people's pitch is spread in each region."""

    def __init__(self):
        self.found = json.loads(GAP.read_text())

    def rows(self):
        out = []
        for name, voice in REGIONS:
            row = self.found["distribution"][name]
            low, lower, upper, high = row["quartiles_hz"]
            out.append(
                {
                    "name": name,
                    "voice": voice,
                    "people": row["people"],
                    "mean": row["mean_hz"],
                    "p10": low,
                    "p25": lower,
                    "p75": upper,
                    "p90": high,
                }
            )
        return out

    def side(self, voice):
        rows = [self.found["distribution"][n] for n, v in REGIONS if v == voice]
        people = np.array([r["people"] for r in rows])
        return float(np.exp(np.average(np.log([r["mean_hz"] for r in rows]), weights=people)))


class Overlap:
    """How far the two sides' recordists overlap in pitch, one average per recordist and side."""

    def __init__(self, recordings):
        pitch = recordings.raw[:, PITCH]
        sides = [side_of(lat, lng) for lat, lng in zip(recordings.lat, recordings.lng)]
        found = defaultdict(list)
        for who, side, semitones in zip(recordings.person, sides, pitch):
            if np.isfinite(semitones):
                found[who, side].append(semitones)
        self.west, self.east = (
            np.array([np.mean(v) for (_, side), v in found.items() if side == name])
            for name in ("West", "East")
        )

    def west_lower(self):
        """Share of West-East pairs of recordists in which the western one calls lower."""
        return float((self.west[:, None] < self.east[None, :]).mean())

    def typical_difference(self):
        """Median difference, in semitones, between two recordists on the same side."""
        apart = [np.abs(g[:, None] - g[None, :])[np.triu_indices(len(g), 1)] for g in (self.west, self.east)]
        return float(np.median(np.concatenate(apart)))


class Checked:
    """The figures the prose quotes, each compared with the result file it came from."""

    def __init__(self, hexagons, regions):
        gap = regions.found["comb tracker, semitones"]
        outside = json.loads((VOICES / "outside.json").read_text())["west_minus_east"]
        results = json.loads((VOICES / "results.json").read_text())
        places = results["left_out_places"]
        overlap = Overlap(hexagons.recordings)
        self.expected = {
            "accent.gap": round(-gap["gap"], 1),
            "accent.gap.low": round(-gap["high"], 1),
            "accent.gap.high": round(-gap["low"], 1),
            "accent.west.people": gap["people"][0],
            "accent.east.people": gap["people"][1],
            "accent.west.hz": round(regions.side("west")),
            "accent.east.hz": round(regions.side("east")),
            "accent.recordings": results["counts"]["recordings"],
            "accent.people": results["counts"]["people"],
            "accent.outside.gap": round(-outside["gap_semitones"], 1),
            "accent.outside.low": round(-outside["high"], 1),
            "accent.outside.high": round(-outside["low"], 1),
            "accent.outside.west": outside["people_west"],
            "accent.outside.east": outside["people_east"],
            "accent.pitch.share": round(100 * places["skill_by_measure"]["no borders"]["pitch"][0]),
            "accent.lower.share": round(100 * overlap.west_lower()),
            "accent.within": round(overlap.typical_difference(), 1),
        }

    def drifted(self):
        figures = json.loads(STATS.read_text())["figures"]
        return {
            key: (figures.get(key, {}).get("value"), value)
            for key, value in self.expected.items()
            if figures.get(key, {}).get("value") != value
        }


def main():
    hexagons, regions = Hexagons(), Regions()
    outlines.TOLERANCE_KM = OUTLINE_KM
    shapes = Outlines(Albers())
    rows = hexagons.rows()
    data = {
        "box": BOX,
        "size": HEX_KM,
        "average": round(float(440 * 2 ** (hexagons.middle / 12))),
        "land": shapes.path(shapes.states, BOX),
        "neighbours": shapes.path(shapes.neighbours, BOX),
        "lakes": shapes.path(shapes.lakes, BOX),
        "hexagons": rows,
        "regions": regions.rows(),
    }
    OUT.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    shifts = np.array([r["shift"] for r in rows])
    print(len(rows), "hexagons,", OUT.stat().st_size // 1024, "KB")
    print("average", data["average"], "Hz; shift from", shifts.min(), "to", shifts.max(), "semitones")
    print(Counter(r["voice"] for r in rows))
    drifted = Checked(hexagons, regions).drifted()
    for key, (have, want) in drifted.items():
        print(f"stats.json {key}: has {have!r}, the experiments say {want!r}")
    sys.exit(1 if drifted else 0)


if __name__ == "__main__":
    main()
