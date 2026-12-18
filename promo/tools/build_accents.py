#!/usr/bin/env python3
"""Generate the map and chart data for the promo site's Accents page.

Draws on three experiments and repeats none of their analysis:

- 0331 for the map itself: pitch at each hexagon read off the borderless map,
  the description that predicted left-out places best.
- 0344 for the places the map names. Pitch does not fall into groups with
  settled borders, so nothing is outlined. Five places are named because each
  sounds lower or higher than what surrounds it in both archives separately.
- 0326's audit for the West-East gap, and 0331's outside check for the
  Xeno-canto replication.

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
PLACES = REPO / "experiments" / "0344-pitch-regions"
GAP = REPO / "experiments" / "0326-do-neighbours-sound-alike" / "audit" / "gap.json"
STATS = REPO / "promo" / "stats.json"
OUT = REPO / "promo" / "src" / "accents.json"
sys.path.insert(0, str(VOICES))

from hexvoices import PITCH, Albers, HexGrid, Recordings, region, side_of  # noqa: E402
from outlines import Outlines  # noqa: E402
from rivals import Smooth  # noqa: E402

import outlines  # noqa: E402

BOX = (-3330, -2200, 3230, 1560)
HEX_KM = 105
REACH_KM = 300
OUTLINE_KM = 7.0
FAR_NORTHEAST = {
    "Maine", "New Hampshire", "Vermont", "Massachusetts", "Rhode Island", "Connecticut",
    "New Brunswick", "Nova Scotia", "Prince Edward Island", "Québec", "Quebec",
}


def hertz(semitones):
    return float(440 * 2 ** (semitones / 12))


class Place:
    """One named part of the map: which recordings count as it, and where its label sits."""

    def __init__(self, key, name, short, where, anchor):
        self.key, self.name, self.short, self.where, self.anchor = key, name, short, where, anchor


class Places:
    """Every recording filed under the place it was made in, by the rules each place was tested with.

    The West and the Pacific Northwest coast are 0326's hand-drawn regions.
    Florida and the far Northeast are the lists of states 0344 tested. The
    Appalachian piece is the one group of 0344's six-piece cut whose borders
    held. Everything else east of the Plains is the rest of the East.
    """

    def __init__(self, recordings):
        self.recordings = r = recordings
        chart = json.loads((PLACES / "map-6.json").read_text())["hexagons"]
        pieces = json.loads((PLACES / "second-6.json").read_text())["pieces"]
        (held,) = [p["piece"] for p in pieces if p["named"]]
        grid = HexGrid()
        self.full = {(h["q"], h["r"]): h for h in chart}
        centres = np.array([grid.centre(cell) for cell in self.full])
        piece = np.array([h["group"] for h in chart])
        cells, back = np.unique(r.cell, axis=0, return_inverse=True)
        mine = np.array([grid.centre(tuple(c)) for c in cells])
        away = np.hypot(*(mine[:, None] - centres[None]).transpose(2, 0, 1))
        appalachian = (piece[away.argmin(1)] == held)[back]
        hand = np.array([region(a, b) for a, b in zip(r.lat, r.lng)])
        side = np.array([side_of(a, b) for a, b in zip(r.lat, r.lng)])
        east = side == "East"
        florida = east & (r.state == "Florida")
        northeast = east & np.isin(r.state, list(FAR_NORTHEAST))
        rest = east & ~florida & ~northeast
        self.all = [
            Place("west", "The West", "The West", side == "West", (-2620, 1010)),
            Place("coast", "Pacific Northwest coast", "Northwest coast", hand == "Pacific Northwest", (-2830, -1130)),
            Place("florida", "Florida", "Florida", florida, (2330, 1210)),
            Place("northeast", "The far Northeast", "Far Northeast", northeast, (2150, -1770)),
            Place("appalachia", "Appalachia and the mid-Atlantic", "Appalachia", rest & appalachian, (2420, 590)),
            Place("east", "The rest of the East", "Rest of the East", rest & ~appalachian, (640, 1400)),
        ]
        self.level = float(np.nanmean(r.raw[:, PITCH]))

    def rows(self):
        out = []
        for place in self.all:
            pitch = self._per_person(place.where)
            low, lower, upper, high = (round(hertz(v)) for v in np.percentile(pitch, [10, 25, 75, 90]))
            mean = round(hertz(pitch.mean()))
            out.append(
                {
                    "key": place.key,
                    "name": place.name,
                    "short": place.short,
                    "tone": self._tone(pitch.mean()),
                    "people": len(pitch),
                    "mean": mean,
                    "p10": low,
                    "p25": lower,
                    "p75": upper,
                    "p90": high,
                    "x": place.anchor[0],
                    "y": place.anchor[1],
                }
            )
        return out

    def _per_person(self, where):
        r = self.recordings
        found = defaultdict(list)
        for who, semitones in zip(r.person[where], r.raw[where, PITCH]):
            if np.isfinite(semitones):
                found[who].append(semitones)
        return np.array([np.mean(v) for v in found.values()])

    def _tone(self, semitones, margin=0.25):
        return "lower" if semitones < self.level - margin else "higher" if semitones > self.level + margin else "middle"

    def of_hexagon(self, cell):
        """The place most of a hexagon's recordists were filed under."""
        r = self.recordings
        here = (r.cell[:, 0] == cell[0]) & (r.cell[:, 1] == cell[1])
        votes = Counter()
        for place in self.all:
            votes[place.key] = len(set(r.person[here & place.where]))
        key, count = votes.most_common(1)[0]
        return key if count else None


class Hexagons:
    """Every hexagon with enough people: its pitch on the borderless map, its place, the states it covers."""

    def __init__(self):
        self.recordings = Recordings()
        self.voices = self.recordings.voices()
        self.places = Places(self.recordings)
        self.middle = self.places.level
        self.spread = float(self.voices.spread[PITCH])

    def rows(self):
        full = list(self.places.full.values())
        centres = np.array([[h["x"], -h["y"]] for h in full], float)
        level = Smooth(self.voices).predict(centres, REACH_KM)[:, PITCH] * self.spread
        cells = [tuple(c) for c in self.recordings.cell]
        left, top, right, bottom = (edge + inset for edge, inset in zip(BOX, (HEX_KM, HEX_KM, -HEX_KM, -HEX_KM)))
        out = []
        for h, semitones in zip(full, level):
            here = [i for i, c in enumerate(cells) if c == (h["q"], h["r"])]
            states = Counter(s for s in self.recordings.state[here] if s)
            place = self.places.of_hexagon((h["q"], h["r"]))
            if not (left < h["x"] < right and top < h["y"] < bottom) or not states or not place:
                continue
            out.append(
                {
                    "x": h["x"],
                    "y": h["y"],
                    "hz": round(hertz(self.middle + semitones)),
                    "shift": round(float(semitones), 2),
                    "people": h["people"],
                    "place": place,
                    "where": " / ".join(s for s, _ in sorted(states.items(), key=lambda kv: (-kv[1], kv[0]))[:2]),
                }
            )
        return out


class Regions:
    """0326's audited table of the six hand-drawn regions, for the West-East gap."""

    SIDES = {"west": ("California", "Interior West"), "east": ("Midwest", "South", "Northeast")}

    def __init__(self):
        self.found = json.loads(GAP.read_text())

    def side(self, side):
        rows = [self.found["distribution"][name] for name in self.SIDES[side]]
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

    def __init__(self, hexagons, regions, places):
        gap = regions.found["comb tracker, semitones"]
        outside = json.loads((VOICES / "outside.json").read_text())["west_minus_east"]
        checked = json.loads((VOICES / "audit" / "outside-audit.json").read_text())
        low, high = checked["as_published"]["welch"]["interval"]
        results = json.loads((VOICES / "results.json").read_text())
        overlap = Overlap(hexagons.recordings)
        pitch = json.loads((PLACES / "results.json").read_text())
        second = json.loads((PLACES / "second-6.json").read_text())
        eye = pitch["tests"]["places_picked_by_eye"]
        real = "pitch, conditions removed"
        florida = eye["Florida"][real]
        northeast = eye["New England, the Maritimes and Quebec"][real]
        (appalachia,) = [p for p in second["pieces"] if p["named"]]
        coast = json.loads((PLACES / "handdrawn.json").read_text())["coast_against_the_west"]
        across = min(way["5 groups"][0] for way in second["across_archives"].values())
        by_key = {row["key"]: row for row in places}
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
            "accent.outside.low": round(-high, 1),
            "accent.outside.high": round(-low, 1),
            "accent.outside.west": outside["people_west"],
            "accent.outside.east": outside["people_east"],
            "accent.pitch.share": round(100 * pitch["left_out_places"]["skill"]["no borders"][0]),
            "accent.lower.share": round(100 * overlap.west_lower()),
            "accent.within": round(overlap.typical_difference(), 1),
            "accent.florida.gap": -florida["both"]["gap_semitones"],
            "accent.florida.low": -florida["both"]["high"],
            "accent.florida.high": -florida["both"]["low"],
            "accent.florida.people": florida["both"]["people"][0],
            "accent.florida.hz": by_key["florida"]["mean"],
            "accent.northeast.gap": -northeast["both"]["gap_semitones"],
            "accent.northeast.low": -northeast["both"]["high"],
            "accent.northeast.high": -northeast["both"]["low"],
            "accent.northeast.people": northeast["both"]["people"][0],
            "accent.northeast.hz": by_key["northeast"]["mean"],
            "accent.appalachia.gap": appalachia["against_neighbours"]["both"]["gap_semitones"],
            "accent.appalachia.low": appalachia["against_neighbours"]["both"]["low"],
            "accent.appalachia.high": appalachia["against_neighbours"]["both"]["high"],
            "accent.appalachia.people": by_key["appalachia"]["people"],
            "accent.appalachia.hz": by_key["appalachia"]["mean"],
            "accent.coast.gap": coast["both"]["gap_semitones"],
            "accent.coast.low": coast["both"]["low"],
            "accent.coast.high": coast["both"]["high"],
            "accent.coast.hz": by_key["coast"]["mean"],
            "accent.across.share": round(100 * across),
        }
        self.by_archive = {
            "Florida": florida,
            "The far Northeast": northeast,
            "Appalachia and the mid-Atlantic": appalachia["against_neighbours"],
            "Pacific Northwest coast": coast,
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
    rows, places = hexagons.rows(), hexagons.places.rows()
    data = {
        "box": BOX,
        "size": HEX_KM,
        "average": round(hertz(hexagons.middle)),
        "land": shapes.path(shapes.states, BOX),
        "neighbours": shapes.path(shapes.neighbours, BOX),
        "lakes": shapes.path(shapes.lakes, BOX),
        "places": places,
        "hexagons": rows,
    }
    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n")
    shifts = np.array([r["shift"] for r in rows])
    print(len(rows), "hexagons,", OUT.stat().st_size // 1024, "KB")
    print("average", data["average"], "Hz; shift from", shifts.min(), "to", shifts.max(), "semitones")
    tally = Counter(r["place"] for r in rows)
    for place in places:
        print(f"  {place['name']}: {place['mean']} Hz, {place['people']} people, {tally[place['key']]} hexagons, {place['tone']}")
    checked = Checked(hexagons, regions, places)
    for name, found in checked.by_archive.items():
        print(f"  {name} by archive:", {a: (found[a]["gap_semitones"], found[a]["low"], found[a]["high"]) for a in "AB"})
    drifted = checked.drifted()
    for key, (have, want) in drifted.items():
        print(f"stats.json {key}: has {have!r}, the experiments say {want!r}")
    sys.exit(1 if drifted else 0)


if __name__ == "__main__":
    main()
