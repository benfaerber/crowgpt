"""Claim 4: the smoothed cut, rebuilt and shaken.

Where its two and three groups fall, how they compare with the hand-drawn
line, whether "stable" survives drawing tiles or blocks again instead of
people, whether it survives other reasonable settings, and what the same
stability figure looks like on maps with no border at all.
"""

import itertools
import json
import pickle
from collections import Counter, defaultdict
from pathlib import Path

import maincopies
import numpy as np
from crowtable import DATA, FOLDER, MEASURES, PITCH, MainTable
from leftout import GRID, CutMap, SmoothedCutMap, Voices

HERE = Path(__file__).resolve().parent
SETTLED = 0.8


class Redraw:
    """Ways of drawing the voices again: by person, by tile, or by block of four tiles."""

    def __init__(self, voices, unit):
        if unit == "people":
            key = voices.person
        elif unit == "tiles":
            key = np.array([f"{a}:{b}" for a, b in voices.tile.tolist()])
        elif unit == "hexagons":
            key = np.array([f"{a}:{b}" for a, b in voices.cell.tolist()])
        else:
            key = np.array([f"{a}:{b}" for a, b in (voices.tile // 2).tolist()])
        self.voices = voices
        members = defaultdict(list)
        for i, k in enumerate(key):
            members[k].append(i)
        self.members = list(members.values())

    def again(self, rng):
        picks = rng.integers(0, len(self.members), len(self.members))
        return self.voices.take(np.concatenate([self.members[i] for i in picks]))


class Stability:
    """How often a hexagon keeps its group when the voices are drawn again and the map is cut afresh."""

    def __init__(self, voices, groups, kind=SmoothedCutMap, **settings):
        self.voices, self.groups, self.kind, self.settings = voices, groups, kind, settings
        self.cut = kind(voices, **settings)
        self.labels = self.cut.labels(groups)
        self.index = {tuple(c): i for i, c in enumerate(self.cut.cells.tolist())}

    def matched(self, other):
        """Another cut's labels on the hexagons both have, renamed to agree as far as they can."""
        theirs = other.labels(self.groups)
        pairs = [(self.index[tuple(c)], j) for j, c in enumerate(other.cells.tolist()) if tuple(c) in self.index]
        mine, there = np.array(pairs).T
        weight = self.cut.people[mine]
        best, best_same = -1.0, None
        for order in itertools.permutations(range(self.groups)):
            same = np.array(order)[theirs[there]] == self.labels[mine]
            score = float((weight * same).sum())
            if score > best:
                best, best_same = score, same
        return mine, best_same, weight

    def under(self, unit, draws=300, seed=11):
        redraw, rng = Redraw(self.voices, unit), np.random.default_rng(seed)
        kept, seen = np.zeros(len(self.labels)), np.zeros(len(self.labels))
        share = []
        for _ in range(draws):
            mine, same, weight = self.matched(self.kind(redraw.again(rng), **self.settings))
            kept[mine] += same
            seen[mine] += 1
            share.append(float((weight * same).sum() / weight.sum()))
        settled = kept / np.maximum(seen, 1)
        return {
            "units": len(redraw.members),
            "same_group_on_average": round(float(np.mean(share)), 3),
            "worst_twentieth_of_draws": round(float(np.percentile(share, 5)), 3),
            "hexagons_keeping_their_group_in_80_percent": int((settled >= SETTLED).sum()),
            "hexagons": len(self.labels),
        }


class SmoothCutAudit:
    def __init__(self):
        table = MainTable()
        table.keep(~np.isin(table.ids, list(maincopies.later_of_each_pair(0.9))))
        self.table = table
        self.voices = Voices.of(table.person, table.cell, table.lat, table.lng, table.clean)
        cache = pickle.loads((DATA / "experiments" / FOLDER.name / "recordings.pkl").read_bytes())
        state = dict(zip(cache["ids"].tolist(), cache["state"].tolist()))
        self.state = np.array([state.get(i, "") for i in table.ids.tolist()])
        self.results = {}

    @staticmethod
    def west_to_east(cut, labels):
        x = [np.average(cut.centres[labels == g, 0], weights=cut.people[labels == g]) for g in range(labels.max() + 1)]
        return np.argsort(np.argsort(x))[labels]

    def described(self, groups, kind=SmoothedCutMap):
        table, voices = self.table, self.voices
        cut = kind(voices)
        labels = self.west_to_east(cut, cut.labels(groups))
        mine = labels[cut.home]
        of_recording = labels[cut.nearest(GRID.centres(table.cell))]
        middle = np.nanmean(table.raw[:, PITCH])
        everywhere = Counter(s for s in self.state if s)
        out = []
        for g in range(groups):
            with np.errstate(all="ignore"):
                average = np.nanmean(voices.values[mine == g], 0)
            people = np.unique(voices.person[mine == g])
            raw = self._raw_person_pitch(of_recording == g)
            states = Counter(s for s in self.state[of_recording == g] if s)
            whole = sorted(s for s, n in states.items() if n == everywhere[s] and n >= 20)
            split = {s: round(n / everywhere[s], 2) for s, n in states.items() if n != everywhere[s] and everywhere[s] >= 20}
            out.append(
                {
                    "people": len(people),
                    "hexagons": int((labels == g).sum()),
                    "pitch_hz_as_the_experiment_figures_it": round(float(440 * 2 ** ((middle + voices.spread[PITCH] * average[PITCH]) / 12)), 1),
                    "pitch_hz_raw_person_averages": raw,
                    "in_spreads": {m: round(float(v), 2) for m, v in zip(MEASURES, average)},
                    "states_wholly_inside": whole,
                    "states_partly_inside": dict(sorted(split.items(), key=lambda kv: -kv[1])),
                }
            )
        return out

    def _raw_person_pitch(self, which):
        table = self.table
        which = which & np.isfinite(table.raw[:, PITCH])
        means = [table.raw[which & (table.person == p), PITCH].mean() for p in np.unique(table.person[which])]
        return round(float(440 * 2 ** (np.mean(means) / 12)), 1)

    def against_the_hand_drawn_line(self):
        voices = self.voices
        cut = SmoothedCutMap(voices)
        labels = self.west_to_east(cut, cut.labels(2))
        mine = np.where(labels[cut.home] == 0, "calls' West", "calls' East")
        table = defaultdict(Counter)
        for region, group in zip(voices.region, mine):
            table[region][group] += 1
        side = voices.side
        hand = np.where(side == "West", "calls' West", np.where(side == "East", "calls' East", "neither"))
        counted = hand != "neither"
        return {
            "voices_by_hand_drawn_region": {r: dict(c) for r, c in sorted(table.items())},
            "share_of_voices_on_the_same_side_leaving_the_pacific_northwest_out": round(float((hand[counted] == mine[counted]).mean()), 3),
            "pacific_northwest_voices_put_in_the_calls_west": round(float((mine[side == "Pacific Northwest"] == "calls' West").mean()), 3),
            "easternmost_longitude_of_a_western_hexagon": round(float(self._east_edge(cut, labels)), 1),
        }

    def _east_edge(self, cut, labels):
        table = self.table
        of_recording = labels[cut.nearest(GRID.centres(table.cell))]
        return np.percentile(table.lng[of_recording == 0], 99)

    def stability(self):
        out = {}
        for groups in (2, 3):
            study = Stability(self.voices, groups)
            out[f"{groups} groups"] = {unit: study.under(unit) for unit in ("people", "hexagons", "tiles", "blocks of four tiles")}
        planned = Stability(self.voices, 2, kind=CutMap)
        out["planned cut, 2 groups"] = {"people": planned.under("people")}
        return out

    def other_settings(self):
        base = Stability(self.voices, 2)
        table = self.table
        found = {}

        def compare(name, voices, kind=SmoothedCutMap, **settings):
            other = kind(voices, **settings)
            mine, same, weight = base.matched(other)
            labels = self.west_to_east(other, other.labels(2))
            where = labels[other.home]
            found[name] = {
                "share_of_people_on_the_same_side_as_the_reported_cut": round(float((weight * same).sum() / weight.sum()), 3),
                "people_in_its_western_group": len(np.unique(voices.person[where == 0])),
                "pacific_northwest_in_its_western_group": round(float((where[voices.side == "Pacific Northwest"] == 0).mean()), 2),
                "california_and_interior_in_its_western_group": round(float((where[voices.side == "West"] == 0).mean()), 2),
            }

        class Narrow(SmoothedCutMap):
            smooth_first = 150

        class Wide(SmoothedCutMap):
            smooth_first = 600

        compare("smoothed at 150 km", self.voices, Narrow)
        compare("smoothed at 600 km", self.voices, Wide)
        compare("hexagons need five people", self.voices, fewest=5)
        compare("only touching hexagons may join", self.voices, reach=1)
        for i, name in enumerate(MEASURES):
            keep = [j for j in range(len(MEASURES)) if j != i]
            compare(f"without {name}", self._with_measures(keep))
        compare("pitch alone", self._with_measures([PITCH]))
        compare("harmonic contrast alone", self._with_measures([MEASURES.index("harmonic_contrast")]))
        raw = Voices.of(table.person, table.cell, table.lat, table.lng, table.raw)
        compare("conditions not removed", raw)
        return found

    def _with_measures(self, columns):
        v = self.voices
        return Voices(v.values[:, columns], v.cell, v.person, v.home, v.lat, v.lng, v.spread[columns])

    def without_each_region(self):
        """Cut again with one hand-drawn region's voices removed: do the rest keep their side?"""
        base = Stability(self.voices, 2)
        regions = self.voices.region
        out = {}
        for name in np.unique(regions):
            mine, same, weight = base.matched(SmoothedCutMap(self.voices.take(regions != name)))
            out[name] = round(float((weight * same).sum() / weight.sum()), 3)
        return out

    def agreement_with_the_line(self, voices):
        """Share of California, interior West and eastern voices that a two-way cut puts on their hand-drawn side."""
        cut = SmoothedCutMap(voices)
        where = cut.labels(2)[cut.home]
        side = voices.side
        counted = side != "Pacific Northwest"
        same = ((where == 0) == (side == "West"))[counted].mean()
        return float(max(same, 1 - same))

    def maps_with_no_border(self, maps=20, draws=60):
        """The same cut on maps with no geography, and on maps with only a gradual slope.

        Two figures for each: how often hexagons keep their side when people are
        drawn again, and how closely the cut follows the hand-drawn line.
        """
        rng = np.random.default_rng(404)
        x = self.voices.centre[:, 0]
        slope = (x - x.min()) / (x.max() - x.min())
        kinds = ("no geography", "a straight west-to-east slope of 0.64 spreads in pitch")
        stable, along = {k: [] for k in kinds}, {k: [] for k in kinds}
        for _ in range(maps):
            dealt = self.voices.dealt(rng)
            values = dealt.values.copy()
            values[:, PITCH] += 0.64 * slope
            for kind, voices in zip(kinds, (dealt, dealt.with_values(values))):
                seed = int(rng.integers(1 << 30))
                stable[kind].append(Stability(voices, 2).under("people", draws, seed=seed)["same_group_on_average"])
                along[kind].append(self.agreement_with_the_line(voices))

        def spread(values):
            return {"median": round(float(np.median(values)), 3), "lowest": round(float(min(values)), 3), "highest": round(float(max(values)), 3)}

        return {
            kind: {
                "maps": maps,
                "same_side_when_people_are_drawn_again": spread(stable[kind]),
                "share_of_voices_on_their_hand_drawn_side": spread(along[kind]),
            }
            for kind in kinds
        } | {"the real map": {"share_of_voices_on_their_hand_drawn_side": round(self.agreement_with_the_line(self.voices), 3)}}

    def run(self):
        self.results["two_groups"] = self.described(2)
        self.results["three_groups"] = self.described(3)
        self.results["planned_cut_two_groups"] = self.described(2, kind=CutMap)
        self.results["against_the_hand_drawn_line"] = self.against_the_hand_drawn_line()
        self.results["stability"] = self.stability()
        self.results["other_settings"] = self.other_settings()
        self.results["without_each_region"] = self.without_each_region()
        self.results["stability_on_maps_with_no_border"] = self.maps_with_no_border()
        return self.results


def main():
    results = SmoothCutAudit().run()
    (HERE / "smoothcut-audit.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results))


if __name__ == "__main__":
    main()
