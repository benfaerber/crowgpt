"""Audit of 0344: four small questions left over from the other scripts.

1. The six-piece table without the 96 people who are in both archives.
2. The promo page lights up hand-drawn regions for the West and the coast but quotes
   the cut's pieces: is the hand-drawn coast against the hand-drawn West the same gap?
3. How large the real West is, against the East, beside the 1.33 semitones planted.
4. Which lists of states give the people counts the plan declared (447 and 269),
   since the run tested 435 and 262.
"""

import json
from pathlib import Path

import numpy as np
from recompute import PLACES, Cached, PeopleGap
from sixpieces import NAMES, DrawnMap, Voices

HERE = Path(__file__).resolve().parent


def region(lat, lng):
    if (lat < 42 and lng < -120) or (lat < 36 and lng < -114.5):
        return "California"
    if lng < -121 and lat >= 42:
        return "Pacific Northwest"
    return "Interior West" if lng < -102 else "East"


class Extras:
    def __init__(self):
        self.r = Cached()
        self.hand = np.array([region(a, b) for a, b in zip(self.r.lat, self.r.lng)])

    def _rows(self, values, here, there, keep=None):
        r, out = self.r, {}
        keep = np.ones(len(r.person), bool) if keep is None else keep
        for archive in ("A", "B", "both"):
            mask = keep if archive == "both" else keep & (r.archive == archive)
            out[archive] = PeopleGap(r.person[mask], values[mask], here[mask], there[mask]).report()
        return out

    def pieces_without_shared_people(self):
        r, drawn = self.r, DrawnMap(HERE.parent / "map-6.json")
        touching, out = drawn.touching(), {}
        touching[1], touching[2] = sorted(set(touching[1]) | {2}), sorted(set(touching[2]) | {1})
        for piece, name in enumerate(NAMES):
            out[name] = {}
            for archive in ("A", "B"):
                keep = (r.archive == archive) & ~r.in_both
                voices = Voices(r.person[keep], r.cell[keep], r.pitch[keep])
                mine = drawn.piece_of(voices.cell)
                here, there = mine == piece, np.isin(mine, touching[piece])
                out[name][archive] = PeopleGap(voices.person, voices.values, here, there).report()
        return out

    def hand_drawn_coast(self):
        coast, west = self.hand == "Pacific Northwest", np.isin(self.hand, ["California", "Interior West"])
        return self._rows(self.r.pitch, coast, west)

    def real_west(self):
        west, east = np.isin(self.hand, ["California", "Interior West"]), self.hand == "East"
        return {
            "conditions removed": self._rows(self.r.pitch, west, east),
            "as measured": self._rows(self.r.raw, west, east),
        }

    def declared_counts(self):
        r, out = self.r, {}
        tries = {
            "far Northeast as run": PLACES["New England, the Maritimes and Quebec"],
            "far Northeast with Newfoundland and Labrador": PLACES["New England, the Maritimes and Quebec"] | {"Newfoundland and Labrador"},
            "inland Southeast as run": PLACES["Georgia, the Carolinas, Alabama and Tennessee"],
            "inland Southeast with Mississippi": PLACES["Georgia, the Carolinas, Alabama and Tennessee"] | {"Mississippi"},
            "inland Southeast with Kentucky": PLACES["Georgia, the Carolinas, Alabama and Tennessee"] | {"Kentucky"},
        }
        for name, states in tries.items():
            for label, east in (("east of the Plains", r.east), ("anywhere", np.ones(len(r.person), bool))):
                here = east & np.isin(r.state, sorted(states))
                found = PeopleGap(r.person, r.raw, here, r.east & ~here).report()
                out[f"{name}, {label}, as measured"] = {k: found[k] for k in ("people", "gap", "low", "high")}
        return out

    def report(self):
        return {
            "six pieces without people in both archives": self.pieces_without_shared_people(),
            "hand-drawn coast against hand-drawn West": self.hand_drawn_coast(),
            "hand-drawn West against the East": self.real_west(),
            "people counts under other lists of states": self.declared_counts(),
        }


def main():
    found = Extras().report()
    (HERE / "extras.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")

    def line(rows):
        return "  ".join(f"{a} {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f}) n={v['people']}" for a, v in rows.items())

    for name, rows in found["six pieces without people in both archives"].items():
        print(f"{name:34s}", line(rows))
    print("hand-drawn coast against hand-drawn West:", line(found["hand-drawn coast against hand-drawn West"]))
    for kind, rows in found["hand-drawn West against the East"].items():
        print("West against East,", kind, line(rows))
    for name, row in found["people counts under other lists of states"].items():
        print(f"{name:62s}", row)


if __name__ == "__main__":
    main()
