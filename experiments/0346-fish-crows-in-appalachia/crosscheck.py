"""Added after the run: do the two witnesses agree, where are the clear hexagons, and is the low Fish Crow pitch real?

Nothing here was planned. The checklists say where observers saw Fish Crows and BirdNET says where it heard
them, so if clear hexagons are really clear, BirdNET should refuse fewer recordings there for a Fish Crow.
"""

import json
from collections import Counter

import numpy as np
from patchgap import HERE, NAMES, Sample  # isort: skip

from birdlists import Checklists
from callmap import SixPieces
from catalogue import Catalogue
from extract import Detections
from hexvoices import Albers, HexGrid
from knownfish import AMERICAN, FISH, EasternAmericanCrows, FiledAsFishCrow

PIECES = {"patch": (3,), "around": (2, 5)}


def hertz(semitones):
    return round(float(440 * 2 ** (semitones / 12)))


class CrossCheck:
    def __init__(self):
        self.sample, self.lists, self.heard = Sample(), Checklists(), Detections()

    def two_witnesses(self):
        """Share of confident American Crow recordings BirdNET refused for a Fish Crow, by what the lists say."""
        project, grid = Albers(), HexGrid()
        rows = [r for r in Catalogue().recordings if r.archive in "AB"]
        cells = np.array([grid.cell(*project(r.lat, r.lng)) for r in rows])
        piece, kind = SixPieces().of(cells), self.lists.kind(cells)
        reason = np.array([self.heard.refusal(r.id) or "kept" for r in rows])
        out = {}
        for name, groups in PIECES.items():
            for what in ("clear", "country", "unknown"):
                here = np.isin(piece, groups) & (kind == what) & (reason != "no confident American Crow")
                refused = here & (reason == "Fish Crow present")
                out[f"{name}, {what}"] = {
                    "recordings": int(here.sum()),
                    "refused_for_a_fish_crow": int(refused.sum()),
                    "share": round(float(refused.sum() / max(1, here.sum())), 4),
                }
        return out

    def where_the_clear_hexagons_are(self):
        s = self.sample
        clear = self.lists.kind(s.cell) == "clear"
        out = {}
        for name, side in (("patch", s.patch), ("around", s.around)):
            pairs = {(p, state) for p, state in zip(s.person[side & clear], s.state[side & clear]) if state}
            out[name] = dict(Counter(state for _, state in pairs).most_common(8))
        return out

    def stricter_clear(self):
        """The clear-hexagon contrast when a hexagon needs more complete lists before it counts as clear."""
        s, pitch, out = self.sample, self.sample.pitch[:, 0], {}
        for fewest in (10, 20, 40):
            clear = self.lists.kind(s.cell, fewest) == "clear"
            out[f"{fewest} or more complete lists"] = {
                "clear_hexagons_in_the_patch": len(np.unique(s.cell[s.patch & clear], axis=0)),
                "contrast": s.patch_gap(pitch, clear),
            }
        inland = s.patch & np.isin(s.state, ("Ohio", "Kentucky", "Indiana", "West Virginia"))
        out["Ohio, Kentucky, Indiana and West Virginia against everything around the patch"] = {
            a: s.gap(pitch, inland, s.around, archive=a) for a in ("A", "B", "both")
        }
        return out

    def fish_crow_pitch(self):
        """Known Fish Crow calls against Xeno-canto's eastern American Crows, person by person."""
        filed = FiledAsFishCrow()
        column = NAMES.index("pitch")
        fish = {}
        for r in filed.rows:
            if r.get(FISH) is not None and np.isfinite(r[FISH]["measures"][column]):
                fish.setdefault(r["person"], []).append(r[FISH]["measures"][column])
        fish = np.array([np.mean(v) for v in fish.values()])
        american = EasternAmericanCrows()
        theirs = np.array(
            [np.nanmean(american.values[american.person == p, column]) for p in np.unique(american.person)]
        )
        theirs = theirs[np.isfinite(theirs)]
        both = [
            (r[FISH]["measures"][column], r[AMERICAN]["measures"][column])
            for r in filed.rows
            if r.get(FISH) is not None and r.get(AMERICAN) is not None
        ]
        return {
            "fish_crow_hz_10th_50th_90th": [hertz(v) for v in np.percentile(fish, [10, 50, 90])],
            "american_crow_hz_10th_50th_90th": [hertz(v) for v in np.percentile(theirs, [10, 50, 90])],
            "fish_crow_people_below_every_american_crow_person": int((fish < theirs.min()).sum()),
            "fish_crow_people_above_the_american_median": int((fish > np.median(theirs)).sum()),
            "fish_crow_people": len(fish),
            "recordings_with_both_species_measured": len(both),
        }


if __name__ == "__main__":
    check = CrossCheck()
    found = {
        "refused_for_a_fish_crow_by_what_the_lists_say": check.two_witnesses(),
        "people_in_clear_hexagons_by_state": check.where_the_clear_hexagons_are(),
        "stricter_clear": check.stricter_clear(),
        "fish_crow_pitch": check.fish_crow_pitch(),
    }
    (HERE / "crosscheck.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
