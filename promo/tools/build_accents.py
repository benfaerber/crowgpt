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
- 0345 for the map's second layer, how rough a caw is, and the places that
  differ on it in both archives.
- 0346 for the check that the high-pitched Appalachian piece is not Fish
  Crows.
- 0349 and 0621 for the map's third layer: how western each place sounds to a
  model given BirdNET's fingerprint of the calls, every state scored by a
  model that never heard it. 0349's audit for what that model is reading.
- 0623 for the three layers that break that one dial down: how much each
  place sounds like California, the interior West and the Pacific Northwest
  coast, from models that never heard the recordist. Its audit for how far
  each of those layers borrows: at the pitch map's 300 km the coast was
  painted across the Cascades, so each takes the distance that guessed an
  unheard recordist best.
- accent_examples.py, beside this file, for the crow each place plays when it
  is pressed: three caws from the Xeno-canto recording nearest that place's
  own average.

The prose on the page quotes a handful of these through stats.json, where they
are typed by hand like every other measurement. This script checks each of
them against the experiments' own result files and fails if one has drifted.

    crowgpt/.venv/bin/python promo/tools/build_accents.py

Writes promo/src/accents.json, which is bundled: nothing finer than a 105 km
hexagon, and no recording named but the six Xeno-canto clips, with the credit
each is played under. The clips themselves go to promo/src/assets/accents.
Hexagons that fall in no state or province (Bermuda's crows, on their own in
the Atlantic) are left off the map.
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
RASP = REPO / "experiments" / "0345-regional-raspiness"
FISH = REPO / "experiments" / "0346-fish-crows-in-appalachia"
MODEL = REPO / "experiments" / "0349-fingerprint-regions"
REDRAWN = REPO / "experiments" / "0621-fingerprint-map"
DIALS = REPO / "experiments" / "0623-one-dial-or-several"
LIKE = {"california": "California", "interior": "Interior West", "coast": "Pacific Northwest"}
STATS = REPO / "promo" / "stats.json"
OUT = REPO / "promo" / "src" / "accents.json"
CLIPS = REPO / "promo" / "src" / "assets" / "accents"
sys.path.insert(0, str(VOICES))
sys.path.append(str(REDRAWN))
sys.path.append(str(DIALS))

from hexvoices import NAMES, PITCH, Albers, HexGrid, Recordings, region, side_of  # noqa: E402
from outlines import Outlines  # noqa: E402
from rivals import Smooth  # noqa: E402
from western import SoundsWestern  # noqa: E402

import outlines  # noqa: E402
from accent_examples import Examples  # noqa: E402
from regionchances import SoundsLike  # noqa: E402

PITCH_REMOVALS = (
    "one line, as the experiment",
    "one line learned inside hexagons",
    "steps learned inside hexagons",
    "bent model learned in the East only",
    "bent model, the same four measures",
)
HARMONIC = NAMES.index("harmonic_contrast")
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


class Filing:
    """Which place a recording was made in, by the rules each place was tested with.

    The West and the Pacific Northwest coast are 0326's hand-drawn regions.
    Florida and the far Northeast are the lists of states 0344 tested. The
    Appalachian piece is the one group of 0344's six-piece cut whose borders
    held. Everything else east of the Plains is the rest of the East.
    """

    def __init__(self):
        chart = json.loads((PLACES / "map-6.json").read_text())["hexagons"]
        pieces = json.loads((PLACES / "second-6.json").read_text())["pieces"]
        (held,) = [p["piece"] for p in pieces if p["named"]]
        self.grid = HexGrid()
        self.full = {(h["q"], h["r"]): h for h in chart}
        self.centres = np.array([self.grid.centre(cell) for cell in self.full])
        self.appalachian = np.array([h["group"] for h in chart]) == held

    def of(self, lat, lng, state, cell):
        """A mask over the recordings for each place's key."""
        cells, back = np.unique(cell, axis=0, return_inverse=True)
        mine = np.array([self.grid.centre(tuple(c)) for c in cells])
        away = np.hypot(*(mine[:, None] - self.centres[None]).transpose(2, 0, 1))
        appalachian = self.appalachian[away.argmin(1)][back]
        hand = np.array([region(a, b) for a, b in zip(lat, lng)])
        side = np.array([side_of(a, b) for a, b in zip(lat, lng)])
        east = side == "East"
        florida = east & (state == "Florida")
        northeast = east & np.isin(state, list(FAR_NORTHEAST))
        rest = east & ~florida & ~northeast
        return {
            "west": side == "West",
            "coast": hand == "Pacific Northwest",
            "florida": florida,
            "northeast": northeast,
            "appalachia": rest & appalachian,
            "east": rest & ~appalachian,
        }


class Places:
    """Every recording filed under the place it was made in, and what each place measures."""

    def __init__(self, recordings):
        self.recordings = r = recordings
        self.filing = Filing()
        self.full = self.filing.full
        where = self.filing.of(r.lat, r.lng, r.state, r.cell)
        self.all = [
            Place("west", "The West", "The West", where["west"], (-2620, 1010)),
            Place("coast", "Pacific Northwest coast", "Northwest coast", where["coast"], (-2830, -1130)),
            Place("florida", "Florida", "Florida", where["florida"], (2330, 1210)),
            Place("northeast", "The far Northeast", "Far Northeast", where["northeast"], (2150, -1770)),
            Place("appalachia", "Appalachia and the mid-Atlantic", "Appalachia", where["appalachia"], (2420, 590)),
            Place("east", "The rest of the East", "Rest of the East", where["east"], (640, 1400)),
        ]
        self.level = float(np.nanmean(r.raw[:, PITCH]))
        self.western = SoundsWestern().aligned(r.ids)
        heard = SoundsLike()
        self.like = heard.aligned(r.ids)[:, [heard.regions.index(name) for name in LIKE.values()]]
        self.rasp_level = float(self.per_person(np.ones(len(r.person), bool), r.calls[:, HARMONIC]).mean())

    def rows(self):
        out = []
        for place in self.all:
            pitch = self.per_person(place.where, self.recordings.raw[:, PITCH])
            rasp = self.per_person(place.where, self.recordings.calls[:, HARMONIC])
            western = self.per_person(place.where, self.western)
            like = [self.per_person(place.where, column).mean() for column in self.like.T]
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
                    "rasp": round(float(rasp.mean() - self.rasp_level), 1),
                    "west": round(float(western.mean()), 2),
                    **{key: round(float(v), 2) for key, v in zip(LIKE, like)},
                    "x": place.anchor[0],
                    "y": place.anchor[1],
                }
            )
        return out

    def per_person(self, where, values):
        """One average per recordist over their recordings in a place."""
        found = defaultdict(list)
        for who, value in zip(self.recordings.person[where], values[where]):
            if np.isfinite(value):
                found[who].append(value)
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
    """Every hexagon with enough people: its pitch and roughness on the borderless maps, its place, its states."""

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
        western = self.western(centres)
        like = self.sounds_like(centres)
        rough = {
            (h["q"], h["r"]): h["harmonic_db"] for h in json.loads((RASP / "map.json").read_text())["hexagons"]
        }
        cells = [tuple(c) for c in self.recordings.cell]
        left, top, right, bottom = (edge + inset for edge, inset in zip(BOX, (HEX_KM, HEX_KM, -HEX_KM, -HEX_KM)))
        out = []
        for h, semitones, west, regions in zip(full, level, western, like):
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
                    "rasp": round(rough[h["q"], h["r"]], 2),
                    "west": round(float(west), 2),
                    **{key: round(float(v), 2) for key, v in zip(LIKE, regions)},
                    "people": h["people"],
                    "place": place,
                    "where": " / ".join(s for s, _ in sorted(states.items(), key=lambda kv: (-kv[1], kv[0]))[:2]),
                }
            )
        return out

    def western(self, centres):
        """The chance of West a model gives the recordings around each centre, smoothed as pitch is."""
        voices = self.recordings.voices(self.places.western[:, None])
        return np.clip(Smooth(voices).predict(centres, REACH_KM)[:, 0] * voices.spread[0], 0, 1)

    def sounds_like(self, centres):
        """The chance of California, the interior West and the Northwest coast around each centre, each over its own reach."""
        voices = self.recordings.voices(self.places.like)
        smooth, reaches = Smooth(voices), Reaches()
        columns = [
            smooth.predict(centres, reaches.km[key])[:, k] * voices.spread[k] for k, key in enumerate(LIKE)
        ]
        return np.clip(np.column_stack(columns), 0, 1)


class Reaches:
    """How far each region layer borrows: the distance at which 0623's audit guessed an unheard recordist's hexagon best."""

    def __init__(self):
        tried = json.loads((DIALS / "audit" / "maps.json").read_text())["how_far_to_borrow"]
        self.km = {
            key: int(max(tried, key=lambda reach: tried[reach][region]).removesuffix("_km"))
            for key, region in LIKE.items()
        }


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

    def __init__(self, hexagons, regions, places, rows):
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
        self.expected = self._roughness() | self._fish_crows() | self._model() | self._dials(rows) | {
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

    @staticmethod
    def _roughness():
        """0345: how much rougher each place is, in decibels, and the coast's follow-ups."""
        found = json.loads((RASP / "results.json").read_text())
        later = json.loads((RASP / "exploratory.json").read_text())
        spots, coast = found["whole_map"]["places"], later["along_the_coast"]
        far = spots["New England, the Maritimes and Quebec against the rest of the East"]["both"]
        out = {
            "accent.rough.share": round(100 * found["whole_map"]["left_out_tiles"][0]),
            "accent.rough.coast.west": round(-spots["Pacific Northwest coast against the West"]["both"]["gap"], 1),
            "accent.rough.northeast": round(-far["gap"], 1),
        }
        for key, name in (("west", "West against East"), ("coast", "Pacific Northwest coast against the East")):
            both = spots[name]["both"]
            out[f"accent.rough.{key}"] = round(-both["gap"], 1)
            out[f"accent.rough.{key}.low"] = round(-both["high"], 1)
            out[f"accent.rough.{key}.high"] = round(-both["low"], 1)
        for key, name in (
            ("california", "California"),
            ("oregon", "Oregon, coast side"),
            ("washington", "Washington, coast side"),
            ("bc", "British Columbia, coast side"),
            ("alaska", "Alaska, coast side"),
        ):
            out[f"accent.rough.{key}"] = round(-coast[name]["both"]["gap"], 1)
        length = later["other_measures_on_the_coast"]["duration"]["coast against the East"]["both"]["gap"]
        out["accent.rough.longer"] = round(100 * (2**length - 1))
        return out | Checked._audited_roughness() | Checked._second_estimate()

    @staticmethod
    def _audited_roughness():
        """0345's audit: how much two recordists of one place differ, and the West with pitch accounted for."""
        audit = RASP / "audit"
        pairs = json.loads((audit / "audit0345_recompute.json").read_text())["yardstick"]
        removals = json.loads((audit / "audit0345_shape.json").read_text())
        left = [-removals[row]["places"]["West against East"]["both"]["gap"] for row in PITCH_REMOVALS]
        return {
            "accent.rough.pair": round(pairs["pair_difference_db_each_person_counted_once"]["mean"], 1),
            "accent.rough.west.least": round(min(left), 1),
            "accent.rough.west.most": round(max(left), 1),
        }

    @staticmethod
    def _second_estimate():
        """0345 after its audits: the coast's pitch by a second estimate, and how often the two estimates agree."""
        found = json.loads((RASP / "coasthumps.json").read_text())
        second = found["pitch_semitones"]["the comb's best spacing near the spectrum's"]
        agree = {place: found["calls"][f"{place}, both"]["meter_agrees_with_the_spectrum"] for place in ("Pacific Northwest coast", "East")}
        return {
            "accent.coast.second": round(second["Pacific Northwest coast against the West"]["both"]["gap"], 1),
            "accent.coast.agree": round(100 * agree["Pacific Northwest coast"]),
            "accent.east.agree": round(100 * agree["East"]),
        }

    @staticmethod
    def _fish_crows():
        """0346 as its audit left it: the Appalachian gap away from Fish Crows, and how few recordings sound like one."""
        audit = FISH / "audit"
        lists = json.loads((audit / "audit_checklists.json").read_text())["claim_1_variants"]
        clear = lists["without_the_two_florida_hexagons"]["both"]
        dense = json.loads((audit / "audit_densecalls.json").read_text())
        flagged = dense["strict_flag"]["in_the_sample"]
        without = dense["contrast"]["meter_conditions_removed_without_strict_flagged"]["both"]
        out = {
            f"accent.fish.close.{side}": round(100 * flagged[side]["flagged"] / flagged[side]["recordings"], 1)
            for side in ("patch", "around")
        }
        for gap, ends, found in (
            ("accent.fish.gap", "accent.fish", clear),
            ("accent.fish.without", "accent.fish.without", without),
        ):
            out |= {gap: round(found["gap"], 1), f"{ends}.low": round(found["low"], 1), f"{ends}.high": round(found["high"], 1)}
        return out

    @staticmethod
    def _model():
        """0349 with its audit, and 0621: what BirdNET's fingerprint of the calls says about place."""
        found = json.loads((MODEL / "results.json").read_text())
        later = json.loads((MODEL / "exploratory.json").read_text())
        line = json.loads((MODEL / "audit" / "line.json").read_text())["which_west"]
        others = json.loads((MODEL / "audit" / "others.json").read_text())["crow_call_model_shown"]
        no_crow = others["no crow (every crow species under 0.02)"]
        redrawn = json.loads((REDRAWN / "results.json").read_text())["redrawn"]
        layer = json.loads((REDRAWN / "western.json").read_text())
        views = found["guesses"]["west_or_east"]["views"]
        both = later["same_recordist_both_sides"]["fingerprint"]

        def percent(share):
            return round(100 * share[0]) if isinstance(share, list) else round(100 * share)

        def agreement(frame, view):
            return round(redrawn[frame][view]["agreement"][0][0], 1)

        return {
            "accent.model.right": percent(views["fingerprint"]["one_recording"]),
            "accent.model.measures": percent(views["seven_measures"]["one_recording"]),
            "accent.model.leftover": percent(views["leftover_fingerprint"]["one_recording"]),
            "accent.model.unseen": round(100 * layer["west_or_east_from_one_recording_state_left_out"][0], 1),
            "accent.model.travellers": both["recordists_on_both_sides"],
            "accent.model.travellers.right": round(
                both["western_recordings_score_more_western"][0] * both["recordists_on_both_sides"]
            ),
            "accent.model.california": percent(line["California against the East"]["balanced"]),
            "accent.model.interior": percent(line["Interior West against the East"]["balanced"]),
            "accent.model.others": percent(no_crow["these_sounds"]["balanced"]),
            "accent.model.others.calls": percent(no_crow["the_same_recordings_crow_calls"]["balanced"]),
            "accent.model.others.recordings": sum(no_crow["these_sounds"]["recordings_west_east"]),
            "accent.model.outside": percent(found["xeno_canto"]["views"]["fingerprint"]["one_recording"]),
            "accent.model.outside.west": found["xeno_canto"]["recordists_by_class"][0],
            "accent.model.coast": percent(layer["recordings_called_western_by_side"]["Pacific Northwest"][1]),
            "accent.map.pitch": agreement("continent", "pitch"),
            "accent.map.model": agreement("continent", "fingerprint"),
            "accent.map.pitch.inside": agreement("within_a_side", "pitch"),
            "accent.map.model.inside": agreement("within_a_side", "fingerprint"),
        }

    @staticmethod
    def _dials(rows):
        """0623 and its audit: how many dials six regions need, where the interior West and the coast sit, what stood."""
        found = json.loads((DIALS / "results.json").read_text())
        six = found["contests"]["calls"]["six_regions"]
        gaps = found["contests"]["quiet_gaps"]["six_regions"]
        interior = found["distances"]["calls"]["interior_west_between_east_and_california"]
        audit = {name: json.loads((DIALS / "audit" / f"{name}.json").read_text()) for name in ("dials", "line", "others", "maps")}
        again = audit["dials"]["mine"]["first_dealing"]
        coast = audit["line"]["parts_of_the_coast"]
        spaces = [
            space["interior_west"]["off"]
            for name, space in audit["line"]["other_spaces"].items()
            if not name.startswith("8_")
        ]
        blend = audit["line"]["planted_blend"]
        others = audit["others"]["six_regions"]["32_directions"]
        oregon = audit["maps"]["coast_by_latitude"]["Oregon, 42 to 46"]["recordists_held_out"]
        strictest = audit["maps"]["recordings"]["map_blocks_5_by_5_and_everything_within_100_km"]
        kept = [strictest[region]["lift_kept"] for region in LIKE.values()]
        reaches = sorted(set(Reaches().km.values()))
        return {
            "accent.dials.one": round(100 * six["dials_1"][0]),
            "accent.dials.three": round(100 * six["dials_3"][0]),
            "accent.dials.five": round(100 * six["dials_5"][0]),
            "accent.dials.gaps": round(100 * gaps["dials_5"][0]),
            "accent.dials.interior.along": round(100 * interior["along_the_line"][0]),
            "accent.dials.interior.off": round(interior["off_the_line"], 2),
            "accent.dials.interior.off.low": min(spaces),
            "accent.dials.interior.off.high": max(spaces),
            "accent.dials.interior.highest": round(100 * max(row["interior"] for row in rows)),
            "accent.dials.again.one": round(100 * again["dials_1"][0]),
            "accent.dials.again.five": round(100 * again["dials_5"][0]),
            "accent.dials.blend.above": sum(blend[who]["intervals_wholly_above_zero"] for who in blend),
            "accent.dials.blend.tries": max(blend[who]["of"] for who in blend),
            "accent.dials.coast.washington": round(coast["Washington, 46 to 49"]["off"], 2),
            "accent.dials.coast.north": round(coast["British Columbia and Alaska, 49 and north"]["off"], 2),
            "accent.dials.coast.oregon": coast["Oregon, 42 to 46"]["off"],
            "accent.dials.oregon.california": round(100 * oregon["California"]),
            "accent.dials.oregon.coast": round(100 * oregon["Pacific Northwest"]),
            "accent.dials.others.recordings": others["recordings"],
            "accent.dials.others": round(100 * others["no_crow_sounds_models_taught_on_them"]["dials_5"][0]),
            "accent.dials.others.one": round(100 * others["no_crow_sounds_models_taught_on_them"]["dials_1"][0]),
            "accent.dials.others.calls.one": round(100 * others["their_crow_calls_models_taught_on_them"]["dials_1"][0]),
            "accent.dials.others.calls": round(100 * others["their_crow_calls_models_taught_on_them"]["dials_5"][0]),
            "accent.dials.held.low": round(100 * min(kept)),
            "accent.dials.held.high": round(100 * max(kept)),
            "accent.dials.reach": reaches[-1],
            "accent.dials.reach.coast": reaches[0],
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
    clips = Examples(hexagons.places).write(CLIPS)
    for place in places:
        place["clip"] = clips[place["key"]]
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
        print(
            f"  {place['name']}: {place['mean']} Hz, {place['people']} people, {tally[place['key']]} hexagons, "
            f"{place['tone']}, sounds western {place['west']}, like {[place[key] for key in LIKE]}"
        )
        clip = place["clip"]
        print(f"    plays XC{clip['xc']}, {clip['by']}, {clip['where']}: {clip['hz']} Hz, {clip['seconds']} s")
    checked = Checked(hexagons, regions, places, rows)
    for name, found in checked.by_archive.items():
        print(f"  {name} by archive:", {a: (found[a]["gap_semitones"], found[a]["low"], found[a]["high"]) for a in "AB"})
    drifted = checked.drifted()
    for key, (have, want) in drifted.items():
        print(f"stats.json {key}: has {have!r}, the experiments say {want!r}")
    sys.exit(1 if drifted else 0)


if __name__ == "__main__":
    main()
