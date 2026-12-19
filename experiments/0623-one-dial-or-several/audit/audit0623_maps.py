"""Attack 5: how much of each region's map layer is recognising the neighbours?

`regionmaps.py` smooths every recording's six chances onto hexagons, from models that never heard its recordist but
did hear whoever else recorded beside it. Here the same chances come from models that also never heard the place: a
map block held out whole, a state held out whole, a block and everything within 100 km of it. Then the same smoothing.
"""

import json
import sys

import numpy as np
from audit0623_common import CAL, HERE, INT, PNW, SIX, STUDY, Deal, Ground, Judge, Regions, Reported, Rows, kilometres
from audit0623_dials import Contest, Plain

REACH_KM = 300
HEX_KM = 105
BUFFER_KM = 100
WESTERN = (CAL, INT, PNW)


class Albers:
    """The page's equal-area projection, in kilometres, both ways. Written again from its four numbers."""

    RADIUS = 6371.0

    def __init__(self, south=29.5, north=45.5, lat=38.0, lng=-96.0):
        a, b = np.radians([south, north])
        self.n = (np.sin(a) + np.sin(b)) / 2
        self.c = np.cos(a) ** 2 + 2 * self.n * np.sin(a)
        self.lng = np.radians(lng)
        self.origin = self._radius(np.radians(lat))

    def _radius(self, lat):
        return self.RADIUS * np.sqrt(self.c - 2 * self.n * np.sin(lat)) / self.n

    def __call__(self, lat, lng):
        radius, angle = self._radius(np.radians(lat)), self.n * (np.radians(lng) - self.lng)
        return radius * np.sin(angle), self.origin - radius * np.cos(angle)

    def back(self, x, y):
        radius, angle = np.hypot(x, self.origin - y), np.arctan2(x, self.origin - y)
        lat = np.arcsin((self.c - (radius * self.n / self.RADIUS) ** 2) / (2 * self.n))
        return np.degrees(lat), np.degrees(self.lng + angle / self.n)


class Layer:
    """Chances smoothed onto hexagons as `regionmaps.py` does: one voice per recordist per hexagon, every hexagon weighted by closeness."""

    def __init__(self, lat, lng, person):
        x, y = Albers()(lat, lng)
        q = (np.sqrt(3) / 3 * x - y / 3) / HEX_KM
        r = 2 / 3 * y / HEX_KM
        cube = np.stack([q, r, -q - r], 1)
        near = np.round(cube)
        worst = np.abs(near - cube).argmax(1)
        near[np.arange(len(near)), worst] = -(near.sum(1) - near[np.arange(len(near)), worst])
        self.q, self.r = near[:, 0].astype(int), near[:, 1].astype(int)
        _, self.voice = np.unique(np.stack([np.unique(person, return_inverse=True)[1], self.q, self.r], 1), axis=0, return_inverse=True)
        cells, self.cell_of_voice = np.unique(
            np.stack([self.q, self.r], 1)[np.unique(self.voice, return_index=True)[1]], axis=0, return_inverse=True
        )
        self.centres = np.stack([HEX_KM * np.sqrt(3) * (cells[:, 0] + cells[:, 1] / 2), HEX_KM * 1.5 * cells[:, 1]], 1)

    def onto(self, chances, centres, reach=REACH_KM):
        have = np.isfinite(chances).all(1)
        count = np.bincount(self.voice[have], minlength=self.voice.max() + 1)
        voices = np.stack([np.bincount(self.voice[have], c[have], self.voice.max() + 1) for c in chances.T], 1)[count > 0] / count[count > 0, None]
        cell = self.cell_of_voice[count > 0]
        base = voices.mean(0)
        total = np.stack([np.bincount(cell, v - b, len(self.centres)) for v, b in zip(voices.T, base)], 1)
        seen = np.bincount(cell, minlength=len(self.centres))
        square = ((centres[:, None] - self.centres[None]) ** 2).sum(-1)
        weight = np.exp(-(square - square.min(1, keepdims=True)) / (2 * reach**2))
        return np.clip(base + (weight @ total) / (weight @ seen)[:, None], 0, 1)


class Buffered:
    """Map blocks held out whole, with everyone who recorded in them and every recording within a set distance of them."""

    def __init__(self, ground, lat, lng, reach=BUFFER_KM):
        self.ground, self.lat, self.lng, self.reach = ground, lat, lng, reach

    def __iter__(self):
        for train, test in self.ground:
            rows, far = np.flatnonzero(train), np.ones(int(train.sum()), bool)
            for start in range(0, len(rows), 500):
                part = rows[start : start + 500]
                away = kilometres(self.lat[part, None], self.lng[part, None], self.lat[None, test], self.lng[None, test])
                far[start : start + 500] = away.min(1) > self.reach
            kept = np.zeros(len(train), bool)
            kept[rows[far]] = True
            yield kept, test


class Attack:
    def __init__(self):
        self.r = r = Rows()
        self.six = Regions(r.lat, r.lng).six
        self.layer = Layer(r.lat, r.lng, r.person)
        page = json.loads((STUDY / "map.json").read_text())["hexagons"]
        self.page = np.array([[h["x"], -h["y"]] for h in page], float)
        self.theirs = np.array([[h[name] for name in SIX] for h in page])
        lat, lng = Albers().back(self.page[:, 0], self.page[:, 1])
        self.page_region = Regions(lat, lng).six
        self.state = np.where(r.state == "", "none", r.state)
        self.chances = {}

    def _schemes(self):
        r = self.r
        blocks = Ground.blocks(r.lat, r.lng, r.person, self.six, 2.0, 2.5)
        return {
            "recordists_held_out": Deal(r.person, self.six, seed=0),
            "map_blocks_2_by_2.5_held_out": blocks,
            "map_blocks_2_by_2.5_and_everything_within_100_km": Buffered(blocks, r.lat, r.lng),
            "map_blocks_5_by_5_held_out": Ground.blocks(r.lat, r.lng, r.person, self.six, 5.0, 5.0),
            "map_blocks_5_by_5_and_everything_within_100_km": Buffered(Ground.blocks(r.lat, r.lng, r.person, self.six, 5.0, 5.0), r.lat, r.lng),
            "states_held_out_one_at_a_time": Ground.each(self.state, r.person, self.six),
        }

    def _held(self, name):
        if name not in self.chances:
            found = Contest(self.r.heard, self.six, SIX, self.r.person, self._schemes()[name]).run({"every_direction": Plain})
            self.chances[name] = found.chances["every_direction"]
        return self.chances[name]

    def _read(self, chances):
        r, judge, out = self.r, Judge(self.six, self.r.person, SIX, draws=300), {}
        guess = chances.argmax(1)
        recall = dict(zip(SIX, judge.by_class(guess)))
        people, who = np.unique(r.person, return_inverse=True)
        for k, name in enumerate(SIX):
            inside = self.six == k

            def mean(mine):
                count = np.bincount(who[mine], minlength=len(people))
                return float((np.bincount(who[mine], chances[mine, k], len(people))[count > 0] / count[count > 0]).mean())

            out[name] = {
                "chance_given_to_its_own_recordists": mean(inside),
                "chance_given_to_recordists_elsewhere": mean(~inside),
                "told_from_the_rest": judge.ranked(chances[:, k], inside),
                "share_of_its_recordists_called_it": recall[name],
            }
        return out, judge.balanced(guess)

    def authors_chances(self):
        """The six chances the page's builder reads, against the author's `Contest` run here on the cached rows, and against mine."""
        import pickle

        from audit0623_common import ROOT

        sys.path.insert(0, str(STUDY))
        from dials import Contest as Theirs

        kept = pickle.loads((ROOT / "data" / "experiments" / STUDY.name / "chances.pkl").read_bytes())
        again = Theirs(self.r.person, self.six, SIX).chances(self.r.heard)[-1]
        mine = self._held("recordists_held_out")
        return {
            "same_recordings_in_the_same_order": bool((kept["ids"] == self.r.ids).all()),
            "largest_difference_from_the_authors_code_run_again": float(np.abs(kept["chances"] - again).max()),
            "correlation_with_my_recordist_held_out_chances": float(np.corrcoef(kept["chances"].ravel(), mine.ravel())[0, 1]),
            "rows_where_my_likeliest_region_is_the_same": float((kept["chances"].argmax(1) == mine.argmax(1)).mean()),
        }

    def recordings(self):
        """Each region's chance for its own recordists and for everyone else's, however the held-out rows are chosen."""
        out = {}
        for name in self._schemes():
            by_region, overall = self._read(self._held(name))
            out[name] = {"six_regions_guessed": overall} | by_region
        first = out["recordists_held_out"]
        for name, found in out.items():
            for region in SIX:
                mine, base = found[region], first[region]
                mine["lift_kept"] = (mine["chance_given_to_its_own_recordists"] - mine["chance_given_to_recordists_elsewhere"]) / (
                    base["chance_given_to_its_own_recordists"] - base["chance_given_to_recordists_elsewhere"]
                )
        return out

    def hexagons(self):
        """The layers themselves, on the page's hexagons, and how each compares with the one drawn from recordist-held-out models."""
        out, layers = {}, {name: self.layer.onto(self._held(name), self.page) for name in self._schemes()}
        first = layers["recordists_held_out"]
        out["my_layer_against_map_json"] = {
            SIX[k]: {
                "correlation": float(np.corrcoef(first[:, k], self.theirs[:, k])[0, 1]),
                "largest_difference": float(np.abs(first[:, k] - self.theirs[:, k]).max()),
            }
            for k in WESTERN
        }
        out["hexagons_by_region"] = {SIX[k]: int((self.page_region == k).sum()) for k in range(6)}
        for name, layer in layers.items():
            out[name] = {}
            for k in WESTERN:
                inside = self.page_region == k
                out[name][SIX[k]] = {
                    "mean_in_its_own_hexagons": float(layer[inside, k].mean()),
                    "mean_elsewhere": float(layer[~inside, k].mean()),
                    "highest": float(layer[:, k].max()),
                    "own_hexagons_where_it_is_the_likeliest_region": float((layer[inside].argmax(1) == k).mean()),
                    "correlation_with_the_recordist_held_out_layer": float(np.corrcoef(layer[:, k], first[:, k])[0, 1]),
                    "largest_fall_in_one_hexagon": float((first[:, k] - layer[:, k]).max()),
                }
        kept = {
            name: [
                {"x": int(x), "y": int(-y)} | {SIX[k]: round(float(v[k]), 3) for k in WESTERN}
                for (x, y), v in zip(self.page, layers[name])
            ]
            for name in ("map_blocks_5_by_5_held_out", "states_held_out_one_at_a_time")
        }
        (HERE / "layers_place_held_out.json").write_text(json.dumps({"reach_km": REACH_KM, "hexagons": kept}, separators=(",", ":")) + "\n")
        return out

    def by_state(self):
        """A region with more than one state: each state's recordists scored by models that heard the state, and by models that did not."""
        r, out = self.r, {}
        near, far = self._held("recordists_held_out"), self._held("states_held_out_one_at_a_time")
        people, who = np.unique(r.person, return_inverse=True)
        for k in (INT, PNW, CAL):
            out[SIX[k]] = {}
            for state in sorted(set(self.state[self.six == k])):
                mine = (self.six == k) & (self.state == state)
                if mine.sum() < 15:
                    continue
                count = np.bincount(who[mine], minlength=len(people))

                def mean(chances):
                    return float((np.bincount(who[mine], chances[mine, k], len(people))[count > 0] / count[count > 0]).mean())

                def called(chances):
                    right = (chances[mine].argmax(1) == k).astype(float)
                    return float((np.bincount(who[mine], right, len(people))[count > 0] / count[count > 0]).mean())

                out[SIX[k]][state] = {
                    "recordings": int(mine.sum()),
                    "recordists": int((count > 0).sum()),
                    "chance_recordist_held_out": mean(near),
                    "chance_state_held_out": mean(far),
                    "called_it_recordist_held_out": called(near),
                    "called_it_state_held_out": called(far),
                }
        return out

    def coast_by_latitude(self):
        """What the six-way model makes of the Northwest coast's recordings, band by band, with only the recordist held out and with the place held out."""
        r, out = self.r, {}
        people, who = np.unique(r.person, return_inverse=True)
        coast = self.six == PNW
        for name, inside in (
            ("Oregon, 42 to 46", coast & (r.lat < 46)),
            ("Washington, 46 to 49", coast & (r.lat >= 46) & (r.lat < 49)),
            ("British Columbia and Alaska, 49 and north", coast & (r.lat >= 49)),
        ):
            count = np.bincount(who[inside], minlength=len(people))
            out[name] = {"recordings": int(inside.sum()), "recordists": int((count > 0).sum())}
            for scheme in ("recordists_held_out", "map_blocks_5_by_5_and_everything_within_100_km"):
                chances = self._held(scheme)
                out[name][scheme] = {
                    region: float((np.bincount(who[inside], chances[inside, k], len(people))[count > 0] / count[count > 0]).mean())
                    for k, region in enumerate(SIX)
                }
        return out

    def across_the_cascades(self):
        """Interior recordings beside the coast. The page's hexagons there hold few people and borrow from the coast within 300 km: what do their own recordings get?"""
        r, out = self.r, {}
        people, who = np.unique(r.person, return_inverse=True)
        chances = self._held("recordists_held_out")
        page = json.loads((STUDY / "map.json").read_text())["hexagons"]
        lat, lng = Albers().back(self.page[:, 0], self.page[:, 1])
        for name, inside, box in (
            ("interior Washington", (self.six == INT) & (self.state == "Washington"), (lat >= 45.5) & (lat < 49) & (lng >= -121) & (lng < -117)),
            ("interior British Columbia", (self.six == INT) & (self.state == "British Columbia"), (lat >= 49) & (lat < 54) & (lng >= -121) & (lng < -114.5)),
        ):
            count = np.bincount(who[inside], minlength=len(people))
            out[name] = {
                "recordings": int(inside.sum()),
                "recordists": int((count > 0).sum()),
                "their_own_chances": {
                    region: float((np.bincount(who[inside], chances[inside, k], len(people))[count > 0] / count[count > 0]).mean())
                    for k, region in enumerate(SIX)
                },
                "map_json_hexagons_in_the_same_box": [
                    {region: h[region] for region in ("California", "Interior West", "Pacific Northwest")} for h, keep in zip(page, box) if keep
                ],
            }
        return out

    def hexagons_against_their_own(self, fewest=3):
        """Each hexagon's layer beside the plain average of the recordists who recorded inside it: how much of a hexagon is its neighbours through the 300 km reach?"""
        r, layer, out = self.r, self.layer, {}
        chances = self._held("recordists_held_out")
        smooth = layer.onto(chances, self.page)
        count = np.bincount(layer.voice, minlength=layer.voice.max() + 1)
        voices = np.stack([np.bincount(layer.voice, c, layer.voice.max() + 1) for c in chances.T], 1) / count[:, None]
        cells = len(layer.centres)
        people = np.bincount(layer.cell_of_voice, minlength=cells)
        own = np.stack([np.bincount(layer.cell_of_voice, v, cells) for v in voices.T], 1) / np.maximum(people, 1)[:, None]
        gap = ((self.page[:, None] - layer.centres[None]) ** 2).sum(-1)
        nearest = gap.argmin(1)
        has = (gap.min(1) < 1.0) & (people[nearest] >= fewest)
        lat, lng = Albers().back(self.page[:, 0], self.page[:, 1])
        out["hexagons_with_three_or_more_recordists"] = int(has.sum())
        for k in WESTERN:
            drawn, inside = smooth[has, k], own[nearest[has], k]
            worst = np.argsort(-np.abs(drawn - inside))[:4]
            out[SIX[k]] = {
                "correlation_of_the_layer_with_the_hexagons_own_recordists": float(np.corrcoef(drawn, inside)[0, 1]),
                "mean_gap": float(np.abs(drawn - inside).mean()),
                "hexagons_more_than_0.15_from_their_own": int((np.abs(drawn - inside) > 0.15).sum()),
                "largest_gaps": [
                    {
                        "lat": float(lat[has][i]),
                        "lng": float(lng[has][i]),
                        "recordists": int(people[nearest[has]][i]),
                        "layer": float(drawn[i]),
                        "own_recordists": float(inside[i]),
                    }
                    for i in worst
                ],
            }
        return out

    def how_far_to_borrow(self, folds=10):
        """300 km was not chosen for these layers. Each recordist's hexagon averages guessed from a map drawn without them, at several reaches."""
        r, layer, out = self.r, self.layer, {}
        chances = self._held("recordists_held_out")
        people, who = np.unique(r.person, return_inverse=True)
        dealt = np.random.default_rng(1).permutation(len(people)) % folds
        x, y = Albers()(r.lat, r.lng)
        centre = np.stack([HEX_KM * np.sqrt(3) * (layer.q + layer.r / 2), HEX_KM * 1.5 * layer.r], 1)
        assert np.hypot(centre[:, 0] - x, centre[:, 1] - y).max() < HEX_KM * 1.01
        for reach in (75, 150, 300, 600):
            missed, flat = np.zeros(len(SIX)), np.zeros(len(SIX))
            for fold in range(folds):
                held = dealt[who] == fold
                shown = np.where(held[:, None], np.nan, chances)
                voice, first = np.unique(layer.voice[held], return_index=True)
                count = np.bincount(layer.voice[held], minlength=layer.voice.max() + 1)[voice]
                theirs = np.stack([np.bincount(layer.voice[held], c[held], layer.voice.max() + 1)[voice] for c in chances.T], 1) / count[:, None]
                guess = layer.onto(shown, centre[held][first], reach)
                base = layer.onto(shown, centre[held][first], 10**6)
                missed += ((theirs - guess) ** 2).sum(0)
                flat += ((theirs - base) ** 2).sum(0)
            out[f"{reach}_km"] = {SIX[k]: float(1 - missed[k] / flat[k]) for k in WESTERN}
        return out

    def the_pages_west(self):
        """The README's "77%" and "93%", and its leanings table split by how many recordings a recordist has. Chance of West is 0621's, as the page draws it."""
        import pickle

        from audit0623_common import ROOT, THREE

        r, out = self.r, {}
        kept = pickle.loads((ROOT / "data" / "experiments" / "0621-fingerprint-map" / "western.pkl").read_bytes())
        assert (kept["ids"] == r.ids).all()
        west = kept["chance"]
        page = json.loads((ROOT / "promo" / "src" / "accents.json").read_text())["hexagons"]
        lat, lng = Albers().back(np.array([h["x"] for h in page], float), -np.array([h["y"] for h in page], float))
        drawn, people = np.array([h["west"] for h in page]), np.array([h["people"] for h in page], float)
        where = Regions(lat, lng).six
        for k in WESTERN:
            mine = self.six == k
            _, who = np.unique(r.person[mine], return_inverse=True)
            inside = where == k
            out[SIX[k]] = {
                "mean_over_its_recordings": float(west[mine].mean()),
                "mean_over_its_recordists": float((np.bincount(who, west[mine]) / np.bincount(who)).mean()),
                "page_hexagons": int(inside.sum()),
                "mean_over_its_page_hexagons": float(drawn[inside].mean()),
                "the_same_weighted_by_recordists": float(np.average(drawn[inside], weights=people[inside])),
                "lowest_and_highest_hexagon": [float(drawn[inside].min()), float(drawn[inside].max())],
            }
        three = Regions(r.lat, r.lng).three
        table = {}
        for k, name in enumerate(THREE):
            mine = three == k
            _, who = np.unique(r.person[mine], return_inverse=True)
            count = np.bincount(who)
            mean = np.bincount(who, west[mine]) / count
            between = (mean >= 0.35) & (mean <= 0.65)
            table[name] = {
                "recordists": int(len(count)),
                "in_between": float(between.mean()),
                "with_one_recording": [int((count == 1).sum()), float(between[count == 1].mean())],
                "with_two": [int((count == 2).sum()), float(between[count == 2].mean())],
                "with_three_or_more": [int((count >= 3).sum()), float(between[count >= 3].mean())],
            }
        out["recordists_and_share_in_between_by_how_many_recordings"] = table
        return out

    def neighbours(self):
        """With only the recordist held out: does a recording get more of its own region when more strangers recorded beside it?"""
        r = self.r
        near, far = self._held("recordists_held_out"), self._held("map_blocks_5_by_5_and_everything_within_100_km")
        beside = np.zeros(len(r.lat), int)
        for start in range(0, len(r.lat), 500):
            part = slice(start, start + 500)
            away = kilometres(r.lat[part, None], r.lng[part, None], r.lat[None], r.lng[None])
            beside[part] = ((away < 25) & (r.person[part, None] != r.person[None])).sum(1)
        out = {}
        edges = [0, 1, 5, 20, 100, 10**6]
        for k in WESTERN:
            mine = self.six == k
            out[SIX[k]] = {}
            for low, high in zip(edges, edges[1:]):
                inside = mine & (beside >= low) & (beside < high)
                if inside.sum() >= 10:
                    out[SIX[k]][f"{low}_to_{high - 1}_strangers_recordings_within_25_km"] = {
                        "recordings": int(inside.sum()),
                        "own_region_chance_recordist_held_out": float(near[inside, k].mean()),
                        "own_region_chance_block_and_100_km_held_out": float(far[inside, k].mean()),
                    }
        return out


if __name__ == "__main__":
    STEPS = ("authors_chances", "recordings", "hexagons", "by_state", "coast_by_latitude", "across_the_cascades", "hexagons_against_their_own", "how_far_to_borrow", "the_pages_west", "neighbours")
    Reported("0623 audit: map layers with the place held out", HERE / "maps.json").run(Attack(), sys.argv[1:] or STEPS)
