"""Audit of 0344: is each place's gap a shift of the typical recordist, and do the archives or the map's edges make it?

Needs conditions.py to have run (for the day of each recording). Shares no code
with the experiment.

1. The gap as a median and as a trimmed mean of people's averages, beside the mean.
2. Recordings the outlines place in no state (mostly shores) sit in "the rest of
   the East" whatever state they are in: how many, and the gap without them.
3. The two archives' levels: pitch as measured, B against A, among people of the
   same hexagon; and how unevenly each place draws on the two archives.
4. People in both archives: how many of their recordings in one archive have a
   same-day, same-spot partner in the other.
"""

import json
import pickle
from collections import Counter
from pathlib import Path

import numpy as np
from recompute import CACHE, PLACES, Cached, PeopleGap

HERE = Path(__file__).resolve().parent
KEPT = CACHE / "0344-pitch-regions" / "audit" / "conditions.pkl"
TRIM = 0.2
SAME_SPOT_KM = 1.0


def trimmed(values, axis=None):
    """Mean of the middle 60%, ignoring gaps."""
    low, high = np.nanpercentile(values, [100 * TRIM, 100 * (1 - TRIM)], axis=axis, keepdims=axis is not None)
    inside = np.where((values >= low) & (values <= high), values, np.nan)
    return np.nanmean(inside, axis=axis)


class Shape:
    """One place's gap under three ways of taking the middle of people's averages."""

    CENTRES = {"mean": np.nanmean, "median": np.nanmedian, "trimmed mean": trimmed}

    def __init__(self, recordings):
        self.r = recordings

    def report(self, here, there):
        r, out = self.r, {}
        for archive in ("A", "B", "both"):
            mask = np.ones(len(r.person), bool) if archive == "both" else r.archive == archive
            gap = PeopleGap(r.person[mask], r.pitch[mask], here[mask], there[mask])
            out[archive] = {name: gap.report(centre) for name, centre in self.CENTRES.items()}
        return out


class Shores:
    """Recordings in no state: where they are, and what leaving them out does."""

    BOXES = {
        "Florida": (24.0, 31.0, -87.7, -79.8),
        "New England, the Maritimes and Quebec": (41.0, 52.0, -80.0, -59.0),
        "Georgia, the Carolinas, Alabama and Tennessee": (30.3, 36.6, -90.4, -75.4),
    }

    def __init__(self, recordings):
        self.r = recordings
        self.nowhere = recordings.east & (recordings.state == "")

    def report(self, place, here, there):
        r = self.r
        south, north, west, east = self.BOXES[place]
        boxed = self.nowhere & (r.lat > south) & (r.lat < north) & (r.lng > west) & (r.lng < east)
        out = {
            "recordings_in_no_state_in_the_east": int(self.nowhere.sum()),
            "of_them_inside_the_place's_box": int(boxed.sum()),
            "people_behind_those": len(set(r.person[boxed])),
        }
        for name, far in (("no-state recordings left out", there & ~self.nowhere), ("boxed ones counted as the place", there & ~boxed)):
            near = here if "left out" in name else here | boxed
            out[name] = {}
            for archive in ("A", "B", "both"):
                mask = np.ones(len(r.person), bool) if archive == "both" else r.archive == archive
                out[name][archive] = PeopleGap(r.person[mask], r.pitch[mask], near[mask], far[mask]).report()
        return out


class Archives:
    def __init__(self, recordings, kept):
        self.r, self.kept = recordings, kept

    def level(self):
        """B minus A in pitch as measured, among people's averages in hexagons both archives reach."""
        r = self.r
        found = {}
        for archive in "AB":
            mask = r.archive == archive
            keys = [f"{p}|{q}|{c}" for p, (q, c) in zip(r.person[mask], r.cell[mask])]
            names, where = np.unique(keys, return_inverse=True)
            mean = np.bincount(where, r.raw[mask]) / np.bincount(where)
            for name, value in zip(names, mean):
                found.setdefault(name.split("|", 1)[1], {}).setdefault(archive, []).append(value)
        gaps, weights = [], []
        for cell in found.values():
            if len(cell.get("A", [])) >= 3 and len(cell.get("B", [])) >= 3:
                gaps.append(np.mean(cell["B"]) - np.mean(cell["A"]))
                weights.append(1 / (1 / len(cell["A"]) + 1 / len(cell["B"])))
        gaps, weights = np.array(gaps), np.array(weights)
        rng = np.random.default_rng(20261217)
        picks = rng.integers(0, len(gaps), (4000, len(gaps)))
        draws = (gaps[picks] * weights[picks]).sum(1) / weights[picks].sum(1)
        return {
            "hexagons_with_three_people_in_each": len(gaps),
            "b_minus_a_semitones": round(float(np.average(gaps, weights=weights)), 3),
            "interval_over_hexagons": [round(float(v), 3) for v in np.percentile(draws, [2.5, 97.5])],
            "recordings_all_places": {
                a: round(float(r.raw[r.archive == a].mean()), 3) for a in "AB"
            },
            "conditions_removed_recordings_all_places": {
                a: round(float(r.pitch[r.archive == a].mean()), 3) for a in "AB"
            },
            "file_formats": {
                a: dict(Counter(self.kept["format"][r.archive == a]).most_common()) for a in "AB"
            },
            "calls_measured_per_recording_median": {
                a: float(np.median(self.kept["calls_measured"][r.archive == a])) for a in "AB"
            },
        }

    def mix(self, here, there):
        """Share of each side's people who are in archive B, and the level difference that alone would make."""
        r = self.r
        share = []
        for side in (here, there):
            in_a, in_b = (len(set(r.person[side & (r.archive == a)])) for a in "AB")
            share.append(in_b / (in_a + in_b))
        return {"share_of_people_in_b": [round(s, 3) for s in share]}

    def partners(self):
        """Recordings by two-archive people that have a same-day partner within a kilometre in the other archive."""
        r, day = self.r, self.kept["day"]
        rows = np.flatnonzero(r.in_both)
        paired, alike = set(), []
        for person in sorted(set(r.person[rows])):
            mine = rows[r.person[rows] == person]
            for i in mine[r.archive[mine] == "A"]:
                for j in mine[r.archive[mine] == "B"]:
                    away = 111.2 * np.hypot(r.lat[i] - r.lat[j], (r.lng[i] - r.lng[j]) * np.cos(np.radians(r.lat[i])))
                    if day[i] == day[j] and away < SAME_SPOT_KM:
                        paired.update((int(i), int(j)))
                        alike.append(abs(r.raw[i] - r.raw[j]))
        paired = np.array(sorted(paired), int)
        return {
            "people_in_both_archives": len(set(r.person[rows])),
            "their_recordings": {a: int((r.archive[rows] == a).sum()) for a in "AB"},
            "recordings_with_a_same_day_same_spot_partner_in_the_other_archive": {
                a: int((r.archive[paired] == a).sum()) for a in "AB"
            },
            "people_with_such_a_pair": len(set(r.person[paired])),
            "pairs": len(alike),
            "pairs_within_a_quarter_semitone_as_measured": int((np.array(alike) < 0.25).sum()),
            "paired_recordings_by_state": dict(Counter(r.state[paired]).most_common(8)),
        }


def main():
    r = Cached()
    kept = pickle.loads(KEPT.read_bytes())
    assert (kept["ids"] == pickle.loads((CACHE / "0331-regional-voices" / "recordings.pkl").read_bytes())["ids"]).all()
    shape, shores, archives = Shape(r), Shores(r), Archives(r, kept)
    out = {"archive_levels": archives.level(), "two_archive_people": archives.partners(), "places": {}}
    for place, states in PLACES.items():
        here = r.east & np.isin(r.state, sorted(states))
        there = r.east & ~here
        out["places"][place] = {
            "shape": shape.report(here, there),
            "shores": shores.report(place, here, there),
            "archive_mix": archives.mix(here, there),
        }
    (HERE / "robust.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out["archive_levels"], indent=1))
    print(json.dumps(out["two_archive_people"], indent=1))
    for place, found in out["places"].items():
        print(place, found["archive_mix"])
        for archive, kinds in found["shape"].items():
            print("   ", archive, "  ".join(f"{k} {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f})" for k, v in kinds.items()))
        s = found["shores"]
        print("    no state in the East:", s["recordings_in_no_state_in_the_east"], "in the box:", s["of_them_inside_the_place's_box"], "people:", s["people_behind_those"])
        for name in ("no-state recordings left out", "boxed ones counted as the place"):
            print("   ", name, "  ".join(f"{a} {v['gap']:+.2f} ({v['low']:+.2f} to {v['high']:+.2f}) n={v['people']}" for a, v in s[name].items()))


if __name__ == "__main__":
    main()
